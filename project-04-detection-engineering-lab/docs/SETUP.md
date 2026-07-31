# Setup

```powershell
cd C:\Users\filli\Desktop\SentinelK9\project-04-detection-engineering-lab
pip install -r requirements.txt
python -m unittest discover -s tests -v
cd src
python -m detection -h
python -m detection collect-local --db ..\data\detection.db
```

Keep the dashboard on `127.0.0.1` for lab use.
