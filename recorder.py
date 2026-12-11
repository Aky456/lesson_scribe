# -*- coding: utf-8 -*-
"""Recorder: owns the session, listens to the collectors, emits readable steps."""

from qgis.core import (
    Qgis,
    QgsAnnotationLayer,
    QgsMeshLayer,
    QgsPointCloudLayer,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
    QgsVectorTileLayer,
)
from qgis.PyQt.QtCore import QBuffer, QIODevice, QObject, Qt, QTimer, pyqtSignal

from . import humanize, i18n
from .collector import HistoryCollector
from .session import Session, Step

# Qt6 moved these enums out of the class namespace into their own types. PyQt5
# 5.15 exposes the scoped names too, so one spelling serves both generations —
# and a short-form fallback would only be reported by the Qt6 checker.
OPEN_WRITE_ONLY = QIODevice.OpenModeFlag.WriteOnly
SMOOTH = Qt.TransformationMode.SmoothTransformation

IDLE, RECORDING, PAUSED = "idle", "recording", "paused"

# Screenshots are capped: a 40-step session at 560px/JPEG72 stays around 1 MB,
# which keeps the single-file handout openable on any machine.
MAX_SNAPSHOTS = 30
SNAPSHOT_DELAY_MS = 400
SNAPSHOT_WIDTH = 560
SNAPSHOT_QUALITY = 72


def _now():
    from datetime import datetime

    return datetime.now().strftime("%H:%M")


def layer_kind(layer):
    """Which QGIS menu the layer came from, as a short identifier.

    "Add Vector Layer" vs "Add Raster Layer" is exactly the distinction a
    beginner cannot guess from a Chinese handout, so the type is recorded with
    the step and printed in both languages.
    """
    if isinstance(layer, QgsVectorLayer):
        return "vector"
    if isinstance(layer, QgsRasterLayer):
        return "raster"
    if isinstance(layer, QgsPointCloudLayer):
        return "pointcloud"
    if isinstance(layer, QgsMeshLayer):
        return "mesh"
    if isinstance(layer, QgsVectorTileLayer):
        return "vectortile"
    if isinstance(layer, QgsAnnotationLayer):
        return "annotation"
    return "other"


def _attempt(func, *args):
    """Call a best-effort Qt routine. True when it went through.

    Signal disconnects raise when the slot was never connected; that is not an
    error worth reporting, but returning a flag keeps the call site explicit
    instead of hiding the exception behind a bare `pass`.
    """
    try:
        func(*args)
        return True
    except (AttributeError, TypeError, RuntimeError):
        return False


class Recorder(QObject):
    """One recording session. The UI only ever sees ``step_added``."""

    step_added = pyqtSignal(object)      # Step
    state_changed = pyqtSignal(str, int)  # state, step count

    def __init__(self, iface, collector=None, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.session = Session()
        self.state = IDLE
        self.history = collector or HistoryCollector(parent=self)
        self.history.entries_captured.connect(self._on_entries)
        self._layers_hooked = False
        self._snapshots = 0

    # ---------------------------------------------------------------- state
    def start(self):
        self.session.start()
        # Empty strings, not Chinese placeholders: the exporter decides how to
        # label a missing project or CRS, and that label changes with language.
        self.session.meta = {
            "qgis_version": Qgis.QGIS_VERSION,
            "project": QgsProject.instance().fileName() or "",
            "crs": QgsProject.instance().crs().authid() or "",
        }
        self._snapshots = 0
        self.history.start()
        self._hook_layers(True)
        self.state = RECORDING
        self.state_changed.emit(self.state, len(self.session))

    def resume_session(self):
        """Continue the existing steps instead of throwing them away.

        ``stop()`` is easy to hit by accident during a lecture, and before
        1.0.2 the only way back was ``start()``, which wiped the session. This
        reopens the same session and re-aligns the history watermark to now, so
        what happened while stopped is not back-filled.
        """
        if self.state != IDLE or len(self.session) == 0:
            return False
        self.session.resume()
        self._snapshots = sum(1 for s in self.session.steps if s.snapshot)
        self.history.start()
        self._hook_layers(True)
        self.state = RECORDING
        self.state_changed.emit(self.state, len(self.session))
        return True

    def pause(self):
        if self.state != RECORDING:
            return
        self.history.pause()
        self.state = PAUSED
        self.state_changed.emit(self.state, len(self.session))

    def resume(self):
        if self.state != PAUSED:
            return
        self.history.resume()
        self.state = RECORDING
        self.state_changed.emit(self.state, len(self.session))

    def stop(self):
        self.history.stop()
        self._hook_layers(False)
        self.state = IDLE
        self.session.finish()
        self.state_changed.emit(self.state, len(self.session))

    # --------------------------------------------------------------- events
    def _hook_layers(self, on):
        project = QgsProject.instance()
        if on and not self._layers_hooked:
            project.layersAdded.connect(self._on_layers_added)
            self._layers_hooked = True
        elif not on and self._layers_hooked:
            _attempt(project.layersAdded.disconnect, self._on_layers_added)
            self._layers_hooked = False

    def _on_layers_added(self, layers):
        if self.state != RECORDING:
            return
        for layer in layers:
            step = self._describe_layer(layer)
            if step is not None:
                self._emit(step, snapshot=True)

    def _describe_layer(self, layer):
        """Turn a freshly added layer into a Step; None when it cannot be read.

        A layer with a broken data source must not abort the whole batch, so
        the unreadable one is skipped and the rest still get recorded.
        """
        try:
            name = layer.name()
            crs = layer.crs().authid() or i18n.tr("layer.unknown_crs")
            source = layer.source().split("|")[0]
            kind = layer_kind(layer)
        except (AttributeError, RuntimeError):
            return None
        text = i18n.tr("layer.loaded", name, crs, i18n.tr("layer.type." + kind))
        return Step(_now(), "数据", text, "OK",
                    {"layer": name, "crs": crs, "source": source,
                     "layer_type": kind})

    def _on_entries(self, entries):
        if self.state != RECORDING:
            return
        for entry in entries:
            try:
                kind, text, state, raw = humanize.describe_entry(entry)
            except Exception as exc:  # never let one bad entry kill the timer
                self._emit(Step(_now(), "处理", i18n.tr("parse.failed", exc),
                                "错误", {}))
                continue
            self._emit(Step(_now(), kind, text, state, raw), snapshot=True)

    def mark(self, text):
        # The typed note is kept verbatim in ``raw`` so a language switch can
        # still find it, and only the placeholder is ever translated.
        note = (text or "").strip()
        shown = note or i18n.tr("mark.empty")
        self._emit(Step(_now(), "标记", shown, "OK", {"note": note}),
                   snapshot=False)

    # ------------------------------------------------------------ snapshots
    def _emit(self, step, snapshot=False):
        self.session.add(step)
        self.step_added.emit(step)
        self.state_changed.emit(self.state, len(self.session))
        if snapshot and self._snapshots < MAX_SNAPSHOTS:
            # Delayed on purpose: at the instant a processing step is recorded
            # the canvas still shows the "algorithm running" state.
            QTimer.singleShot(SNAPSHOT_DELAY_MS, lambda s=step: self._fill_snapshot(s))

    def _fill_snapshot(self, step):
        if step.snapshot or self._snapshots >= MAX_SNAPSHOTS:
            return
        data = capture_canvas(self.iface, SNAPSHOT_WIDTH, SNAPSHOT_QUALITY)
        if data:
            step.snapshot = data
            self._snapshots += 1


def capture_canvas(iface, max_width=SNAPSHOT_WIDTH, quality=SNAPSHOT_QUALITY):
    """Grab the map canvas as base64 JPEG; '' when unavailable (headless)."""
    try:
        canvas = iface.mapCanvas()
        if canvas is None:
            return ""
        pixmap = canvas.grab()
        if pixmap is None or pixmap.isNull():
            return ""
        if pixmap.width() > max_width:
            pixmap = pixmap.scaledToWidth(max_width, SMOOTH)
        buffer = QBuffer()
        buffer.open(OPEN_WRITE_ONLY)
        if not pixmap.save(buffer, "JPEG", quality):
            return ""
        return bytes(buffer.data().toBase64()).decode("ascii")
    except Exception:
        # A missing screenshot must never break recording.
        return ""
