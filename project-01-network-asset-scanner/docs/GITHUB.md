# SentinelK9 Project 1 — Network Asset Scanner

Stdlib-only educational defensive scanner.

## Run

```bash
cd src
python -m discovery scan 127.0.0.1 --ports 135,445 --skip-ping -o ../reports
```

## Test

```bash
python -m unittest discover -s tests -v
```
