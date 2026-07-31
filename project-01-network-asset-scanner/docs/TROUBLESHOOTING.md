# Troubleshooting

## `No module named discovery`

You are not in the `src` directory (or `PYTHONPATH` does not include it).

```powershell
cd project-01-network-asset-scanner\src
python -m discovery -h
```

## Ping shows everything down, but hosts are up

- Windows Firewall / host firewall may block **ICMP Echo**
- Use `--skip-ping` to port-scan candidates anyway:

```powershell
python -m discovery scan 192.168.56.10 --skip-ping --ports 22,80,443
```

## Port scan is slow

- Large port lists × many hosts × 1s timeout adds up
- Narrow `--ports`
- Raise `--workers` (threads per host), e.g. `--workers 16`
- Lower `--port-timeout` carefully (more false negatives if too low)

## Banner grab returns nothing

Common and often correct:

- SMB/RPC (445/135) are binary — little/no plaintext banner
- HTTPS (443) needs TLS (out of scope in v1)
- Service may require a client probe we do not send yet

Try a lab SSH/HTTP service for clear banners.

## Windows `connect_ex` weirdness / hangs

Banner grabbing uses `connect()` so timeouts work reliably. If you experiment with `connect_ex` + `settimeout()` on Windows, you may see `10035` (WSAEWOULDBLOCK). Prefer `connect()` when timeouts matter.

## `ping` not found

Install OS networking tools / ensure `ping` is on `PATH`.

## Permission / ethics errors are social, not technical

If you are unsure whether you may scan a range — **do not scan it**.
