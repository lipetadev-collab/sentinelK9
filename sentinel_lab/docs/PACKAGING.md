# Packaging SentinelK9 (PyInstaller)

This guide explains how professional desktop apps are shipped as a double-clickable executable — without rewriting your backends.

## 1. Project structure (what matters for packaging)

```text
SentinelK9/                          ← keep this as the build root
  project-01-.../src/discovery/
  project-02-.../src/fim/
  project-03-.../src/telemetry/
  project-04-.../src/detection/
  project-04-.../rules/              ← bundled as data files
  sentinel_lab/
    main.py                          ← entry point
    ui/
    services/
  data/                              ← created at runtime (not required in build)
  reports/
```

**Why:** PyInstaller freezes *imports it can see*. Our GUI imports backends via `sys.path` helpers, so we also tell PyInstaller which packages/data to collect explicitly.

**Common mistake:** packaging only `sentinel_lab/` and forgetting `rules/` or backend packages.

---

## 2. Entry point

Development:

```powershell
cd C:\Users\filli\Desktop\SentinelK9
python -m sentinel_lab.main
```

Frozen app entry is the same module, referenced by PyInstaller:

```text
sentinel_lab/main.py
```

**Why a single entry point:** installers and OS shortcuts need one file to launch.

---

## 3. Dependency management

```powershell
cd C:\Users\filli\Desktop\SentinelK9
python -m venv .venv
.\.venv\Scripts\activate
pip install -r sentinel_lab\requirements-gui.txt
pip install pyinstaller
```

**Best practice:** build from a clean venv so the EXE does not drag random global packages.

**Common mistake:** building with a polluted global Python (huge EXE, weird version conflicts).

---

## 4. Resource files

Include non-Python files PyInstaller will not auto-detect:

| Resource | Why |
|----------|-----|
| `project-04-.../rules/*.json` | Detection rules loaded from disk |
| optional icons (`sentinel_lab/resources/app.ico`) | Window/EXE icon |

At runtime, prefer paths next to the EXE for writable `data/` and `reports/`.

---

## 5. Icons

1. Create `sentinel_lab/resources/app.ico` (Windows) / `.png` (Linux).
2. Pass `--icon sentinel_lab/resources/app.ico` to PyInstaller.
3. Optionally `window.setWindowIcon(QIcon(":/..."))` later.

**Why:** users recognize the app in the taskbar/Start Menu.

**Common mistake:** only setting the window icon but not the EXE icon (they are separate on Windows).

---

## 6. Configuration files

SentinelK9 writes:

```text
<data_dir>/sentinelk9_settings.json
<data_dir>/fim.db
<data_dir>/telemetry.db
<data_dir>/detection.db
```

**Professional pattern:** settings are user-writable beside the app or under `%APPDATA%`. For lab simplicity we use `SentinelK9/data` (or a folder next to the EXE once you adjust `repo_root()` for frozen mode).

When frozen (`getattr(sys, "frozen", False)`), advanced apps resolve roots via `sys._MEIPASS` (read-only bundle) + a writable sibling folder. A follow-up improvement can add that; for learning, build one-folder mode first.

---

## 7–9. PyInstaller commands

### Windows executable (one-folder, recommended for debugging)

```powershell
cd C:\Users\filli\Desktop\SentinelK9
.\.venv\Scripts\activate
pip install pyinstaller

pyinstaller `
  --noconfirm `
  --windowed `
  --name SentinelK9 `
  --paths project-01-network-asset-scanner\src `
  --paths project-02-file-integrity-monitor\src `
  --paths project-03-system-telemetry\src `
  --paths project-04-detection-engineering-lab\src `
  --hidden-import discovery `
  --hidden-import fim `
  --hidden-import telemetry `
  --hidden-import detection `
  --hidden-import PySide6.QtWidgets `
  --collect-all PySide6 `
  --add-data "project-04-detection-engineering-lab\rules;rules" `
  sentinel_lab\main.py
```

Output:

```text
dist\SentinelK9\SentinelK9.exe
```

Double-click `SentinelK9.exe`.

**Why `--windowed`:** no console black box (use without it while debugging).  
**Why `--collect-all PySide6`:** Qt plugins/platforms must ship with the app.  
**Why `--hidden-import`:** dynamic/path-based imports are easy for PyInstaller to miss.

### Windows one-file (slower start, single EXE)

Add `--onefile` instead of default onedir. Good for sharing; worse for antivirus false positives and startup time.

### Linux executable

On Linux:

```bash
cd ~/SentinelK9
source .venv/bin/activate
pip install -r sentinel_lab/requirements-gui.txt pyinstaller

pyinstaller \
  --noconfirm \
  --windowed \
  --name SentinelK9 \
  --paths project-01-network-asset-scanner/src \
  --paths project-02-file-integrity-monitor/src \
  --paths project-03-system-telemetry/src \
  --paths project-04-detection-engineering-lab/src \
  --hidden-import discovery \
  --hidden-import fim \
  --hidden-import telemetry \
  --hidden-import detection \
  --collect-all PySide6 \
  --add-data "project-04-detection-engineering-lab/rules:rules" \
  sentinel_lab/main.py
```

Note: `--add-data` uses `;` on Windows and `:` on Linux/macOS.

---

## 10. Release builds checklist

1. Activate clean venv  
2. `pip install -r sentinel_lab/requirements-gui.txt pyinstaller`  
3. Run GUI from source once (smoke test)  
4. Build with PyInstaller  
5. Copy `dist/SentinelK9/` to a clean PC / VM without Python  
6. Launch EXE; run: Telemetry refresh, Collect Local, tiny localhost scan  
7. Zip the folder as `SentinelK9-1.0-win64.zip`  
8. Tag a git release and attach the zip  

**Common mistakes**

- Testing only on the build machine (missing DLLs show up elsewhere)
- Forgetting rules/data next to the EXE
- Shipping `--onefile` first when debugging path issues
- Not using `--windowed` and thinking the app “failed” because a console flashed

---

## Teaching notes

| Topic | Professional practice |
|-------|------------------------|
| GUI vs backend | GUI is a client; backends stay libraries |
| Threads | Long scans/collections never run on the UI thread |
| Packaging | Freeze imports + data; keep writable state outside the bundle |
| Updates | Replace dist folder / installer; keep user `data/` |

When you are ready, we can add a `SentinelK9.spec` file and frozen-path support so Settings/`rules` resolve correctly beside the EXE.
