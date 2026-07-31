"""
collectors.py
-------------
Gather local system telemetry using psutil + platform.

Purpose (defensive / observability):
    Collect host metrics defenders and operators use for health checks,
    capacity planning, and spotting abnormal resource use.
"""

from __future__ import annotations

import platform
import socket
import time
from datetime import datetime, timezone
from typing import Any

import psutil


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def collect_os_info() -> dict[str, Any]:
    """Operating system / host identity."""
    uname = platform.uname()
    boot = datetime.fromtimestamp(psutil.boot_time(), tz=timezone.utc).isoformat()
    return {
        "hostname": socket.gethostname(),
        "fqdn": socket.getfqdn(),
        "system": uname.system,
        "node": uname.node,
        "release": uname.release,
        "version": uname.version,
        "machine": uname.machine,
        "processor": uname.processor,
        "python_version": platform.python_version(),
        "boot_time_utc": boot,
    }


def collect_cpu(interval: float = 0.1) -> dict[str, Any]:
    """
    CPU utilization and topology.

    interval>0 makes psutil compare two samples (more accurate than 0.0 instant).
    """
    per_cpu = psutil.cpu_percent(interval=interval, percpu=True)
    return {
        "percent_total": psutil.cpu_percent(interval=0.0),
        "percent_per_cpu": per_cpu,
        "logical_count": psutil.cpu_count(logical=True),
        "physical_count": psutil.cpu_count(logical=False),
        "freq_mhz": _cpu_freq(),
        "load_avg": _load_avg(),
    }


def _cpu_freq() -> dict[str, float] | None:
    freq = psutil.cpu_freq()
    if freq is None:
        return None
    return {
        "current": float(freq.current),
        "min": float(freq.min) if freq.min is not None else 0.0,
        "max": float(freq.max) if freq.max is not None else 0.0,
    }


def _load_avg() -> list[float] | None:
    # Not available on some Windows setups
    try:
        return list(psutil.getloadavg())
    except (AttributeError, OSError):
        return None


def collect_memory() -> dict[str, Any]:
    """Virtual memory and swap."""
    vm = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "virtual": {
            "total": vm.total,
            "available": vm.available,
            "used": vm.used,
            "percent": vm.percent,
        },
        "swap": {
            "total": swap.total,
            "used": swap.used,
            "free": swap.free,
            "percent": swap.percent,
        },
    }


def collect_disk() -> dict[str, Any]:
    """Mounted disk usage + IO counters when available."""
    partitions = []
    for part in psutil.disk_partitions(all=False):
        entry: dict[str, Any] = {
            "device": part.device,
            "mountpoint": part.mountpoint,
            "fstype": part.fstype,
            "opts": part.opts,
        }
        try:
            usage = psutil.disk_usage(part.mountpoint)
            entry["usage"] = {
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": usage.percent,
            }
        except OSError as exc:
            entry["usage_error"] = str(exc)
        partitions.append(entry)

    io = None
    try:
        counters = psutil.disk_io_counters()
        if counters is not None:
            io = {
                "read_bytes": counters.read_bytes,
                "write_bytes": counters.write_bytes,
                "read_count": counters.read_count,
                "write_count": counters.write_count,
            }
    except RuntimeError:
        io = None

    return {"partitions": partitions, "io": io}


def collect_network_interfaces() -> dict[str, Any]:
    """NIC addresses and link stats."""
    addrs = {}
    for name, addr_list in psutil.net_if_addrs().items():
        addrs[name] = [
            {
                "family": str(addr.family),
                "address": addr.address,
                "netmask": addr.netmask,
                "broadcast": addr.broadcast,
            }
            for addr in addr_list
        ]

    stats = {}
    for name, st in psutil.net_if_stats().items():
        stats[name] = {
            "isup": st.isup,
            "duplex": str(st.duplex),
            "speed_mbps": st.speed,
            "mtu": st.mtu,
        }

    return {"addresses": addrs, "stats": stats}


def collect_network_io() -> dict[str, Any]:
    """Cumulative network byte/packet counters (since boot)."""
    total = psutil.net_io_counters()
    pernic = {}
    for name, counters in psutil.net_io_counters(pernic=True).items():
        pernic[name] = {
            "bytes_sent": counters.bytes_sent,
            "bytes_recv": counters.bytes_recv,
            "packets_sent": counters.packets_sent,
            "packets_recv": counters.packets_recv,
            "errin": counters.errin,
            "errout": counters.errout,
            "dropin": counters.dropin,
            "dropout": counters.dropout,
        }
    return {
        "total": {
            "bytes_sent": total.bytes_sent,
            "bytes_recv": total.bytes_recv,
            "packets_sent": total.packets_sent,
            "packets_recv": total.packets_recv,
        },
        "per_nic": pernic,
    }


def collect_processes(limit: int = 25) -> list[dict[str, Any]]:
    """
    Top processes by memory percent (bounded for dashboard readability).
    """
    procs: list[dict[str, Any]] = []
    for proc in psutil.process_iter(
        ["pid", "name", "username", "status", "cpu_percent", "memory_percent", "create_time"]
    ):
        try:
            info = proc.info
            procs.append(
                {
                    "pid": info.get("pid"),
                    "name": info.get("name") or "",
                    "username": info.get("username") or "",
                    "status": info.get("status") or "",
                    "cpu_percent": info.get("cpu_percent") or 0.0,
                    "memory_percent": round(float(info.get("memory_percent") or 0.0), 2),
                    "create_time": info.get("create_time"),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    procs.sort(key=lambda p: p["memory_percent"], reverse=True)
    return procs[: max(1, limit)]


def collect_snapshot(
    cpu_interval: float = 0.1,
    process_limit: int = 25,
) -> dict[str, Any]:
    """Full telemetry snapshot for storage / API / dashboard."""
    # Prime cpu_percent so process cpu values are less often zero
    for proc in psutil.process_iter(["cpu_percent"]):
        try:
            proc.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    time.sleep(max(cpu_interval, 0.05))

    return {
        "collected_at": utc_now(),
        "os": collect_os_info(),
        "cpu": collect_cpu(interval=0.1),
        "memory": collect_memory(),
        "disk": collect_disk(),
        "network_interfaces": collect_network_interfaces(),
        "network_io": collect_network_io(),
        "processes": collect_processes(limit=process_limit),
    }
