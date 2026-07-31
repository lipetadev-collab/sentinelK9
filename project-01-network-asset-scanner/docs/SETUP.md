# Setup

## 1. Python

Install Python 3.10+ from [python.org](https://www.python.org/downloads/).

Verify:

```powershell
python --version
```

## 2. Get the project

```powershell
cd C:\Users\filli\Desktop\SentinelK9\project-01-network-asset-scanner
```

No `pip install` is required for core functionality (stdlib only).

## 3. Run from `src`

The package name is `discovery`. Run modules with `src` as the working directory:

```powershell
cd src
python -m discovery -h
```

## 4. Optional: persistent logs

```powershell
python -m discovery --log-file ..\logs\scan.log scan 127.0.0.1 --ports 135,445 --skip-ping -o ..\reports
```

## 5. Verify tests

```powershell
cd ..
python -m unittest discover -s tests -v
```

All tests should report `OK`.

## Lab recommendations

- Use a host-only / lab virtual network (VirtualBox Host-Only, VMware host-only, Hyper-V lab switch, etc.)
- Start with `/30` or `/32` targets before `/24`
- Keep a written allow-list of IPs you are permitted to scan
