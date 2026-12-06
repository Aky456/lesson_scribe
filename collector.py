# -*- coding: utf-8 -*-
"""Collectors: where the raw events come from.

Processing history is polled instead of connected: the ``entryAdded`` signal on
QgsHistoryProviderRegistry crashes QGIS on several 3.x builds, so a 1 s timer
plus an ``entry.id`` watermark is the safe route. The polling window is wider
than the interval so a slow paint cannot lose an entry.
"""

from qgis.PyQt.QtCore import QDateTime, QObject, QTimer, pyqtSignal

WINDOW_SECONDS = 15


def default_query(start, end):
    """Query the QGIS processing history registry."""
    from qgis.gui import QgsGui

    return QgsGui.historyProviderRegistry().queryEntries(start, end)


class HistoryCollector(QObject):
    """Emits batches of new QgsHistoryEntry objects."""

    entries_captured = pyqtSignal(list)

    def __init__(self, query=None, interval_ms=1000, parent=None):
        super().__init__(parent)
        self._query = query or default_query
        self._interval = interval_ms
        self._timer = None
        self._last_id = 0
        self._running = False

    @property
    def running(self):
        return self._running

    def start(self):
        """Start polling from *now*; earlier history is ignored."""
        self._last_id = self._max_id()
        self._ensure_timer()
        self._timer.start()
        self._running = True

    def resume(self):
        """Continue after a pause, dropping whatever happened while paused.

        暂停的语义是"这一段别记"，所以恢复时把水位线重新对齐到当下，
        暂停期间产生的历史条目会被直接跳过。
        """
        self._last_id = self._max_id()
        self._ensure_timer()
        self._timer.start()
        self._running = True

    def pause(self):
        if self._timer is not None:
            self._timer.stop()
        self._running = False

    def stop(self):
        self.pause()
        self._last_id = 0

    def _ensure_timer(self):
        if self._timer is None:
            self._timer = QTimer(self)
            self._timer.setInterval(self._interval)
            self._timer.timeout.connect(self._poll)

    def _max_id(self):
        now = QDateTime.currentDateTime()
        try:
            entries = self._query(now.addSecs(-3600), now)
        except Exception:
            return 0
        return max([getattr(e, "id", 0) or 0 for e in entries], default=0)

    def _poll(self):
        now = QDateTime.currentDateTime()
        try:
            entries = self._query(now.addSecs(-WINDOW_SECONDS), now)
        except Exception:
            return  # the registry is not ready yet; try again next tick

        fresh = []
        newest = self._last_id
        for entry in entries or []:
            entry_id = getattr(entry, "id", 0) or 0
            if getattr(entry, "providerId", "") != "processing":
                continue
            if entry_id <= self._last_id:
                continue
            fresh.append(entry)
            newest = max(newest, entry_id)

        if not fresh:
            return
        self._last_id = newest
        fresh.sort(key=lambda e: getattr(e, "id", 0) or 0)
        self.entries_captured.emit(fresh)
