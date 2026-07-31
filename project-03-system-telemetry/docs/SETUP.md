# Setup

```powershell
cd C:\Users\filli\Desktop\SentinelK9\project-03-system-telemetry
pip install -r requirements.txt
python -m unittest discover -s tests -v
cd src
python -m telemetry -h
```

Bind the dashboard to `127.0.0.1` for lab use. Only change host/port if you understand the exposure risk.
