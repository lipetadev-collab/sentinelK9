"""
baseline.py
-----------
Build and verify a cryptographic baseline of a watched directory.

Purpose:
    Before real-time monitoring, record "known good" hashes.
    Later changes are compared against this trusted snapshot.
"""

from __future__ import annotations

import logging
from pathlib import Path

from .alerts import build_alert, emit_alert
from .database import FIMDatabase, utc_now
from .hasher import sha256_file

logger = logging.getLogger("fim.baseline")

# Skip noisy / unsafe-to-hash entries by default.
DEFAULT_EXCLUDE_NAMES = {
    ".git",
    "__pycache__",
    ".fim.db",
    "fim.db",
}


def iter_files(root: Path, exclude_names: set[str] | None = None) -> list[Path]:
    """Recursively list files under root, applying simple name excludes."""
    exclude_names = exclude_names or DEFAULT_EXCLUDE_NAMES
    root = root.resolve()
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in exclude_names for part in path.parts):
            continue
        if path.name in exclude_names:
            continue
        files.append(path)
    return sorted(files)


def build_baseline(
    root: str | Path,
    db: FIMDatabase,
    replace: bool = True,
    exclude_names: set[str] | None = None,
) -> dict[str, object]:
    """
    Hash all files under root and store them in the baseline table.

    If replace=True, clear previous baseline first.
    """
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        raise ValueError(f"Watch root is not a directory: {root_path}")

    if replace:
        db.clear_baseline()

    files = iter_files(root_path, exclude_names=exclude_names)
    hashed = 0
    errors: list[str] = []

    for path in files:
        try:
            digest = sha256_file(path)
            stat = path.stat()
            rel = str(path.relative_to(root_path)).replace("\\", "/")
            db.upsert_baseline(
                path=rel,
                sha256=digest,
                size_bytes=stat.st_size,
                mtime_ns=getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1e9)),
            )
            db.add_event(
                event_type="baseline",
                path=rel,
                new_hash=digest,
                detail="added_to_baseline",
            )
            hashed += 1
            logger.info("Baselined %s (%s)", rel, digest[:12])
        except OSError as exc:
            errors.append(f"{path}: {exc}")
            logger.error("Failed to hash %s: %s", path, exc)

    return {
        "root": str(root_path),
        "files_hashed": hashed,
        "errors": errors,
        "built_at": utc_now(),
    }


def verify_baseline(
    root: str | Path,
    db: FIMDatabase,
    exclude_names: set[str] | None = None,
    raise_alerts: bool = True,
) -> dict[str, object]:
    """
    Compare the live directory to the stored baseline (one-shot check).

    Useful even without watchdog: cron-style integrity verification.
    When raise_alerts=True, create/modify/delete findings become alerts.
    """
    root_path = Path(root).resolve()
    current_files = {
        str(p.relative_to(root_path)).replace("\\", "/"): p
        for p in iter_files(root_path, exclude_names=exclude_names)
    }
    baseline = {entry.path: entry for entry in db.list_baseline()}

    created = sorted(set(current_files) - set(baseline))
    deleted = sorted(set(baseline) - set(current_files))
    modified: list[str] = []

    for rel, path in current_files.items():
        if rel not in baseline:
            continue
        try:
            digest = sha256_file(path)
        except OSError:
            continue
        if digest != baseline[rel].sha256:
            modified.append(rel)
            if raise_alerts:
                detail = f"old={baseline[rel].sha256[:12]}... new={digest[:12]}..."
                db.add_event(
                    event_type="modified",
                    path=rel,
                    old_hash=baseline[rel].sha256,
                    new_hash=digest,
                    detail=detail,
                )
                emit_alert(db, build_alert("modified", rel, detail))

    if raise_alerts:
        for rel in created:
            path = current_files[rel]
            try:
                digest = sha256_file(path)
            except OSError:
                digest = ""
            db.add_event(
                event_type="created",
                path=rel,
                new_hash=digest,
                detail="present_on_disk_not_in_baseline",
            )
            emit_alert(db, build_alert("created", rel, "not in baseline"))
        for rel in deleted:
            old = baseline[rel].sha256
            db.add_event(
                event_type="deleted",
                path=rel,
                old_hash=old,
                detail="missing_on_disk",
            )
            emit_alert(db, build_alert("deleted", rel, "missing on disk"))

    return {
        "root": str(root_path),
        "checked_at": utc_now(),
        "created": created,
        "deleted": deleted,
        "modified": modified,
        "ok": not (created or deleted or modified),
    }
