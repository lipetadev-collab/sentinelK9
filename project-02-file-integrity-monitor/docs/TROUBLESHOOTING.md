# Troubleshooting

## `No module named fim`

Run from `src/`:

```powershell
cd project-02-file-integrity-monitor\src
python -m fim -h
```

## `No module named watchdog`

```powershell
pip install -r requirements.txt
```

## Alerts for every save / duplicate events

Editors may write temp files or fire multiple OS events. The handler includes short debounce and ignores unchanged hashes (metadata-only touches).

## `verify` says modified but you didn't edit content

Some tools rewrite files on open/save. Re-baseline after intentional changes:

```powershell
python -m fim init ..\lab_watch --db ..\data\fim.db
```

## Watchdog misses events on network drives

Prefer local disks for lab FIM. Network filesystem event delivery varies by OS/provider.

## Permission errors hashing files

Run against a lab folder you own; skip locked system directories.
