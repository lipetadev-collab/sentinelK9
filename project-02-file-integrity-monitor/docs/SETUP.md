# Setup

```powershell
cd C:\Users\filli\Desktop\SentinelK9\project-02-file-integrity-monitor
pip install -r requirements.txt
python -m unittest discover -s tests -v
cd src
python -m fim -h
```

Recommended layout:

```text
project-02-file-integrity-monitor/
  lab_watch/     # directory you monitor
  data/fim.db    # SQLite DB outside the watch root if possible
  reports/       # exported reports
  logs/          # optional log files
```

Keeping `fim.db` outside the watched folder avoids self-noise (the monitor also ignores the DB path).
