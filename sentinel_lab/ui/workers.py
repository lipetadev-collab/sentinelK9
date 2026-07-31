"""Reusable QThread worker for blocking backend calls."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QObject, QThread, Qt, Signal


class Worker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        super().__init__()
        self._fn = fn
        self._args = args
        self._kwargs = kwargs

    def run(self) -> None:
        try:
            result = self._fn(*self._args, **self._kwargs)
            self.finished.emit(result)
        except Exception as exc:  # noqa: BLE001 - surface to UI
            self.failed.emit(str(exc))


def _pending(parent: QObject) -> list[tuple[QThread, Worker]]:
    """Strong refs so Python GC cannot kill in-flight workers (PySide common bug)."""
    bag = getattr(parent, "_sentinel_workers", None)
    if bag is None:
        bag = []
        setattr(parent, "_sentinel_workers", bag)
    return bag


def run_in_thread(
    parent: QObject,
    fn: Callable[..., Any],
    on_success: Callable[[Any], None],
    on_error: Callable[[str], None],
    *args: Any,
    **kwargs: Any,
) -> tuple[QThread, Worker]:
    thread = QThread(parent)
    worker = Worker(fn, *args, **kwargs)
    worker.moveToThread(thread)

    pending = _pending(parent)
    pending.append((thread, worker))

    def _cleanup() -> None:
        try:
            pending.remove((thread, worker))
        except ValueError:
            pass

    thread.started.connect(worker.run)
    # QueuedConnection: GUI slots must run on the GUI thread.
    worker.finished.connect(on_success, Qt.ConnectionType.QueuedConnection)
    worker.failed.connect(on_error, Qt.ConnectionType.QueuedConnection)
    worker.finished.connect(thread.quit)
    worker.failed.connect(thread.quit)
    worker.finished.connect(worker.deleteLater)
    worker.failed.connect(worker.deleteLater)
    thread.finished.connect(thread.deleteLater)
    thread.finished.connect(_cleanup)
    thread.start()
    return thread, worker
