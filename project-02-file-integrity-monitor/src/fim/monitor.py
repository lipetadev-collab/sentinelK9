"""
monitor.py
----------
Real-time directory monitoring with watchdog.

Purpose:
    Detect create / modify / delete events as they happen and compare
    against the trusted baseline hash database.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from .alerts import build_alert, emit_alert
from .baseline import DEFAULT_EXCLUDE_NAMES
from .database import FIMDatabase
from .hasher import sha256_file

logger = logging.getLogger("fim.monitor")


class IntegrityEventHandler(FileSystemEventHandler):
    """Translate filesystem events into FIM baseline updates + alerts."""

    def __init__(
        self,
        root: Path,
        db: FIMDatabase,
        exclude_names: set[str] | None = None,
        debounce_s: float = 0.4,
    ) -> None:
        super().__init__()
        self.root = root.resolve()
        self.db = db
        self.exclude_names = exclude_names or set(DEFAULT_EXCLUDE_NAMES)
        self.debounce_s = debounce_s
        # path -> last handled monotonic time (reduce duplicate OS events)
        self._last_seen: dict[str, float] = {}

    def _rel(self, path: str | bytes) -> str | None:
        if isinstance(path, bytes):
            path = path.decode("utf-8", errors="replace")
        try:
            full = Path(path).resolve()
            rel = str(full.relative_to(self.root)).replace("\\", "/")
        except (ValueError, OSError):
            return None

        parts = Path(rel).parts
        if any(part in self.exclude_names for part in parts):
            return None
        if Path(rel).name in self.exclude_names:
            return None
        # Ignore our own database file if stored inside the watch root
        if full.resolve() == Path(self.db.db_path).resolve():
            return None
        return rel

    def _debounced(self, key: str) -> bool:
        now = time.monotonic()
        last = self._last_seen.get(key, 0.0)
        if now - last < self.debounce_s:
            return True
        self._last_seen[key] = now
        return False

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        rel = self._rel(event.src_path)
        if rel is None or self._debounced(f"created:{rel}"):
            return
        self._handle_created(rel, Path(event.src_path))

    def on_modified(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        rel = self._rel(event.src_path)
        if rel is None or self._debounced(f"modified:{rel}"):
            return
        self._handle_modified(rel, Path(event.src_path))

    def on_deleted(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        rel = self._rel(event.src_path)
        if rel is None or self._debounced(f"deleted:{rel}"):
            return
        self._handle_deleted(rel)

    def on_moved(self, event: FileSystemEvent) -> None:
        # Treat move as delete(old) + create(new)
        if event.is_directory:
            return
        old_rel = self._rel(event.src_path)
        new_rel = self._rel(getattr(event, "dest_path", ""))
        if old_rel:
            self._handle_deleted(old_rel)
        if new_rel:
            self._handle_created(new_rel, Path(event.dest_path))

    def _handle_created(self, rel: str, full: Path) -> None:
        try:
            digest = sha256_file(full)
            stat = full.stat()
        except (OSError, ValueError) as exc:
            logger.debug("create hash skipped for %s: %s", rel, exc)
            return

        existing = self.db.get_baseline(rel)
        if existing and existing.sha256 == digest:
            return  # already known

        old_hash = existing.sha256 if existing else ""
        self.db.upsert_baseline(
            path=rel,
            sha256=digest,
            size_bytes=stat.st_size,
            mtime_ns=getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1e9)),
        )
        event_type = "modified" if existing else "created"
        detail = f"sha256={digest}"
        self.db.add_event(
            event_type=event_type,
            path=rel,
            old_hash=old_hash,
            new_hash=digest,
            detail=detail,
        )
        emit_alert(self.db, build_alert(event_type, rel, detail))

    def _handle_modified(self, rel: str, full: Path) -> None:
        if not full.exists():
            return
        try:
            digest = sha256_file(full)
            stat = full.stat()
        except (OSError, ValueError) as exc:
            logger.debug("modify hash skipped for %s: %s", rel, exc)
            return

        existing = self.db.get_baseline(rel)
        if existing is None:
            # First time we see it via modify event — treat as create
            self._handle_created(rel, full)
            return
        if existing.sha256 == digest:
            return  # content unchanged (metadata-only touch)

        self.db.upsert_baseline(
            path=rel,
            sha256=digest,
            size_bytes=stat.st_size,
            mtime_ns=getattr(stat, "st_mtime_ns", int(stat.st_mtime * 1e9)),
        )
        detail = f"old={existing.sha256[:12]}... new={digest[:12]}..."
        self.db.add_event(
            event_type="modified",
            path=rel,
            old_hash=existing.sha256,
            new_hash=digest,
            detail=detail,
        )
        emit_alert(self.db, build_alert("modified", rel, detail))

    def _handle_deleted(self, rel: str) -> None:
        existing = self.db.get_baseline(rel)
        old_hash = existing.sha256 if existing else ""
        if existing:
            self.db.delete_baseline(rel)
        self.db.add_event(
            event_type="deleted",
            path=rel,
            old_hash=old_hash,
            new_hash="",
            detail="removed_from_baseline",
        )
        emit_alert(self.db, build_alert("deleted", rel, "file removed"))


def start_monitor(
    root: str | Path,
    db: FIMDatabase,
    recursive: bool = True,
) -> Observer:
    """
    Start watchdog observer. Caller must keep the process alive
    (e.g. sleep loop) and stop the observer on exit.
    """
    root_path = Path(root).resolve()
    if not root_path.is_dir():
        raise ValueError(f"Watch root is not a directory: {root_path}")

    handler = IntegrityEventHandler(root_path, db)
    observer = Observer()
    observer.schedule(handler, str(root_path), recursive=recursive)
    observer.start()
    logger.info("Monitoring started on %s", root_path)
    print(f"Monitoring: {root_path}")
    print("Press Ctrl+C to stop.")
    return observer
