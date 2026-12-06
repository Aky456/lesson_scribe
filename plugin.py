# -*- coding: utf-8 -*-
"""LessonScribe - record what you do in QGIS, then explain it back.

Release 1.0.0 completes the loop: record processing steps and added layers,
then export a single-file HTML handout that carries, for every step, the full
parameter table, a plain-language explanation, the usual pitfall, a canvas
screenshot and a Python snippet that reproduces it.
"""

import os

from qgis.core import Qgis, QgsProject
from qgis.gui import QgsDockWidget
from qgis.PyQt.QtCore import Qt, QUrl
from qgis.PyQt.QtGui import QColor, QDesktopServices, QIcon
from qgis.PyQt.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import PLUGIN_VERSION, exporter
from . import recorder as rec
from .recorder import Recorder

try:  # Qt6 moved QAction from QtWidgets to QtGui
    from qgis.PyQt.QtGui import QAction
except ImportError:  # pragma: no cover - Qt5 fallback
    from qgis.PyQt.QtWidgets import QAction

PLUGIN_DIR = os.path.dirname(__file__)

try:
    DOCK_RIGHT = Qt.DockWidgetArea.RightDockWidgetArea
except AttributeError:  # pragma: no cover - Qt5 fallback
    DOCK_RIGHT = Qt.RightDockWidgetArea


def _role(name):
    """QMessageBox.ButtonRole.AcceptRole on Qt6, QMessageBox.AcceptRole on Qt5."""
    try:
        return getattr(QMessageBox.ButtonRole, name)
    except AttributeError:  # pragma: no cover - Qt5 fallback
        return getattr(QMessageBox, name)


try:
    HEADER_STRETCH = QHeaderView.ResizeMode.Stretch
except AttributeError:  # pragma: no cover - Qt5 fallback
    HEADER_STRETCH = QHeaderView.Stretch

try:
    SELECT_ROWS = QAbstractItemView.SelectionBehavior.SelectRows
    NO_EDIT = QAbstractItemView.EditTrigger.NoEditTriggers
except AttributeError:  # pragma: no cover - Qt5 fallback
    SELECT_ROWS = QAbstractItemView.SelectRows
    NO_EDIT = QAbstractItemView.NoEditTriggers

try:
    MESSAGE_INFO = Qgis.MessageLevel.Info
except AttributeError:  # pragma: no cover - older QGIS
    MESSAGE_INFO = Qgis.Info

STATE_COLORS = {"OK": "#1f7a5c", "提示": "#b4762a", "错误": "#a32d2d"}


def _attempt(func, *args):
    """Call a best-effort Qt cleanup routine. True when it went through.

    Used for signal disconnects and Qt5/Qt6 API probes: those raise when the
    target was never connected or the method is missing, which is not an
    error worth reporting. Returning a flag keeps the call site honest
    instead of swallowing the exception into a bare `pass`.
    """
    try:
        func(*args)
        return True
    except (AttributeError, TypeError, RuntimeError):
        return False


class LessonScribeDock(QgsDockWidget):
    """The side panel. One row per recorded step."""

    COLUMNS = ("时间", "类型", "步骤", "状态")

    def __init__(self, iface, recorder, parent=None):
        super().__init__(parent or iface.mainWindow())
        self.iface = iface
        self.recorder = recorder
        self.setObjectName("LessonScribeDock")
        self.setWindowTitle("LessonScribe - 讲义笔")
        self.setMinimumWidth(400)
        self._saved_count = 0  # steps already written out, so a fresh recording may clear them
        self._build_ui()
        self._wire()
        self._refresh_buttons()

    # ------------------------------------------------------------------ ui
    def _build_ui(self):
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(8)

        title = QLabel(
            "<b>LessonScribe</b> &nbsp;<span style='color:#7a8494'>v{}</span>".format(
                PLUGIN_VERSION
            )
        )
        outer.addWidget(title)

        self.hint = QLabel("点「开始录制」，之后的操作会自动出现在下面。")
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet("color:#5a6880;")
        outer.addWidget(self.hint)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine if hasattr(QFrame, "Shape") else QFrame.HLine)
        line.setStyleSheet("color:#dde4ef;")
        outer.addWidget(line)

        buttons = QHBoxLayout()
        buttons.setSpacing(5)
        self.btn_start = QPushButton("开始录制")
        self.btn_mark = QPushButton("插入标记")
        self.btn_pause = QPushButton("暂停")
        self.btn_export = QPushButton("导出讲义")
        for btn in (self.btn_start, self.btn_mark, self.btn_pause, self.btn_export):
            btn.setMinimumHeight(28)
            btn.setMinimumWidth(78)
            buttons.addWidget(btn)
        outer.addLayout(buttons)

        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(SELECT_ROWS)
        self.table.setEditTriggers(NO_EDIT)
        self.table.horizontalHeader().setSectionResizeMode(2, HEADER_STRETCH)
        self.table.setColumnWidth(0, 54)
        self.table.setColumnWidth(1, 44)
        self.table.setColumnWidth(3, 40)
        self.table.setWordWrap(False)
        outer.addWidget(self.table, 1)

        self.status = QLabel("就绪 · 未开始录制")
        self.status.setStyleSheet("color:#7a8494; font-size:11px;")
        outer.addWidget(self.status)

        self.setWidget(root)

    def _wire(self):
        self.recorder.step_added.connect(self._on_step)
        self.recorder.state_changed.connect(self._on_state)
        self.btn_start.clicked.connect(self._toggle_record)
        self.btn_mark.clicked.connect(self._insert_mark)
        self.btn_pause.clicked.connect(self._toggle_pause)
        self.btn_export.clicked.connect(self._export)

    # --------------------------------------------------------------- slots
    def _on_step(self, step):
        self.add_step(step.time, step.kind, step.text, step.state)

    def add_step(self, time_text, kind, text, state="OK"):
        """Append one row: the single output API of the panel."""
        row = self.table.rowCount()
        self.table.insertRow(row)
        for col, value in enumerate((time_text, kind, text, state)):
            item = QTableWidgetItem(str(value))
            if col == 3:
                item.setForeground(QColor(STATE_COLORS.get(state, "#41506b")))
            self.table.setItem(row, col, item)
        self.table.scrollToBottom()

    def _on_state(self, state, count):
        self._refresh_buttons()
        if state == rec.RECORDING:
            self.status.setText("录制中 · 已记录 {} 步".format(count))
            self.status.setStyleSheet("color:#1f7a5c; font-size:11px;")
        elif state == rec.PAUSED:
            self.status.setText("已暂停 · 已记录 {} 步".format(count))
            self.status.setStyleSheet("color:#b4762a; font-size:11px;")
        else:
            self.status.setText("就绪 · 已记录 {} 步".format(count))
            self.status.setStyleSheet("color:#7a8494; font-size:11px;")

    def _refresh_buttons(self):
        state = self.recorder.state
        recording = state == rec.RECORDING
        paused = state == rec.PAUSED
        if state == rec.IDLE:
            pending = (0 < len(self.recorder.session) != self._saved_count)
            self.btn_start.setText("继续录制" if pending else "开始录制")
        else:
            self.btn_start.setText("停止录制")
        self.btn_pause.setText("继续" if paused else "暂停")
        self.btn_pause.setEnabled(recording or paused)
        self.btn_mark.setEnabled(recording or paused)
        self.btn_export.setEnabled(len(self.recorder.session) > 0)

    # -------------------------------------------------------------- actions
    def _toggle_record(self):
        if self.recorder.state == rec.IDLE:
            intent = self._start_intent()
            if intent == "cancel":
                self._message("已取消，当前 {} 步记录仍保留".format(
                    len(self.recorder.session)))
                return
            if intent == "continue":
                self.recorder.resume_session()
                self.hint.setText(
                    "继续录制：前面 {} 步都保留，接着往下做就行。".format(
                        len(self.recorder.session)))
                self._message("已继续录制")
            else:
                self.recorder.start()
                self.hint.setText("正在录制：在 QGIS 里正常做你的操作就行，不用回来点任何东西。")
                self._message("已开始录制")
        else:
            self.recorder.stop()
            self.hint.setText("已停止。点「导出讲义」生成网页版讲义；点「继续录制」可以接着记。")
            self._message("已停止录制，共 {} 步".format(len(self.recorder.session)))
        self._refresh_buttons()

    def _start_intent(self):
        """Decide what the start button means: 'new', 'continue' or 'cancel'.

        An empty session, or one already exported, may simply start over.
        Anything unexported must be protected: pressing 停止 by accident during
        a lecture used to leave no way back except wiping the recording.
        """
        count = len(self.recorder.session)
        if count == 0 or count == self._saved_count:
            return "new"
        return self._ask_continue(count)

    def _ask_continue(self, count):
        """Three-way question. Separate method so tests can bypass the dialog."""
        box = QMessageBox(self)
        box.setWindowTitle("接着录，还是重新开始？")
        box.setText("当前有 {} 步记录还没有导出。".format(count))
        box.setInformativeText(
            "「继续录制」：保留这 {0} 步，接着往后记\n"
            "「重新开始」：清空这 {0} 步，从第 1 步重新录".format(count))
        b_continue = box.addButton("继续录制", _role("AcceptRole"))
        b_new = box.addButton("重新开始", _role("DestructiveRole"))
        b_cancel = box.addButton("取消", _role("RejectRole"))
        box.setDefaultButton(b_continue)
        # Qt5 has setEscapeButton; if the binding lacks it the default button
        # already handles Esc, so leaving the escape button unset is fine.
        _attempt(box.setEscapeButton, b_cancel)
        box.exec_()
        clicked = box.clickedButton()
        if clicked is b_continue:
            return "continue"
        if clicked is b_new:
            return "new"
        return "cancel"

    def _toggle_pause(self):
        if self.recorder.state == rec.RECORDING:
            self.recorder.pause()
        elif self.recorder.state == rec.PAUSED:
            self.recorder.resume()
        self._refresh_buttons()

    def _insert_mark(self):
        text, ok = QInputDialog.getText(self, "插入标记", "这一步要注意什么？")
        if ok:
            self.recorder.mark(text)
            self._message("已插入标记")

    def _export(self):
        session = self.recorder.session
        if len(session) == 0:
            self._message("还没有记录到任何步骤")
            return

        # Ask for the destination *before* touching the recording state. The
        # 1.0.1 order stopped first and then opened the dialog, so cancelling
        # the dialog left a silently stopped recorder that still looked live.
        base = QgsProject.instance().homePath() or os.path.expanduser("~")
        default = os.path.join(base, exporter.default_filename(session))
        path, selected = QFileDialog.getSaveFileName(
            self, "导出讲义", default,
            "讲义网页 (*.html);;会话数据 (*.json)")
        if not path:
            return

        want_json = "json" in (selected or "").lower() or path.lower().endswith(".json")
        if want_json:
            if not path.lower().endswith(".json"):
                stem, ext = os.path.splitext(path)
                path = (stem if ext.lower() in (".html", ".htm") else path) + ".json"
            ext_label = "json"
        else:
            if not path.lower().endswith((".html", ".htm")):
                path += ".html"
            ext_label = "html"

        # Exporting a still-running session would freeze its duration at a
        # half-finished value, so stop first and say so.
        stopped = self.recorder.state != rec.IDLE
        if stopped:
            self.recorder.stop()
            self._refresh_buttons()

        try:
            if want_json:
                session.save(path)
            else:
                exporter.export(session, path)
        except Exception as exc:
            self._message("导出失败：{}".format(exc), error=True)
            if stopped:
                self.hint.setText("导出失败，但已停止录制。记录还在面板里，可以再导出一次。")
            return

        # The steps are safely on disk now, so a new recording may clear them
        # without asking (see _start_intent).
        self._saved_count = len(session)

        prefix = "已停止录制并导出" if stopped else "已导出"
        if ext_label == "json":
            self.hint.setText("{}。下次可以把它载入回来继续整理。".format(prefix))
        else:
            self.hint.setText("{}。讲义的每一页都有参数、说明和可复现代码。".format(prefix))
        self._message_with_open("{} {}".format(prefix, os.path.basename(path)), path)

    # ------------------------------------------------------------- feedback
    def _message(self, text, error=False):
        level = Qgis.MessageLevel.Warning if error else MESSAGE_INFO
        self.iface.messageBar().pushMessage("LessonScribe", text,
                                            level=level, duration=3)

    def _message_with_open(self, text, path):
        """Message bar entry with an 「打开」 button, so the result is one click away."""
        try:
            bar = self.iface.messageBar()
            widget = bar.createMessage("LessonScribe", text)
            button = QPushButton("打开")
            button.setFlat(True)
            button.clicked.connect(
                lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
            widget.layout().addWidget(button)
            bar.pushWidget(widget, MESSAGE_INFO, 12)
        except Exception:
            self._message(text)


class LessonScribePlugin:
    """Wires the action, the menu, the recorder and the dock panel."""

    MENU_TITLE = "LessonScribe"

    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dock = None
        self.recorder = None
        self._menu = None

    def initGui(self):  # noqa: N802  (QGIS requires this exact name)
        icon = QIcon(os.path.join(PLUGIN_DIR, "icon.png"))
        self.action = QAction(icon, self.MENU_TITLE, self.iface.mainWindow())
        self.action.setCheckable(True)
        self.action.setChecked(False)
        self.action.setStatusTip("打开讲义笔面板")
        self.action.triggered.connect(self.run)

        self.iface.addToolBarIcon(self.action)
        self._add_to_menu()

    def _add_to_menu(self):
        try:
            menu = self.iface.pluginMenu()
            if menu is not None:
                menu.addAction(self.action)
                self._menu = menu
                return
        except (AttributeError, RuntimeError):
            self._menu = None
        if hasattr(self.iface, "addPluginToMenu"):
            self.iface.addPluginToMenu(self.MENU_TITLE, self.action)

    def _remove_from_menu(self):
        if self._menu is not None:
            _attempt(self._menu.removeAction, self.action)
            self._menu = None
        elif hasattr(self.iface, "removePluginMenu"):
            self.iface.removePluginMenu(self.MENU_TITLE, self.action)

    def unload(self):
        if self.recorder is not None:
            self.recorder.stop()
        if self.action is not None:
            self.iface.removeToolBarIcon(self.action)
            self._remove_from_menu()
            _attempt(self.action.triggered.disconnect)
            self.action = None
        if self.dock is not None:
            _attempt(self.dock.visibilityChanged.disconnect)
            self.iface.removeDockWidget(self.dock)
            self.dock.deleteLater()
            self.dock = None
        self.recorder = None

    def run(self, checked=False):
        if self.recorder is None:
            self.recorder = Recorder(self.iface)
        if self.dock is None:
            self.dock = LessonScribeDock(self.iface, self.recorder)
            self.iface.addDockWidget(DOCK_RIGHT, self.dock)
            self.dock.visibilityChanged.connect(self._on_dock_visibility)

        self.dock.show()
        self.dock.raise_()
        if self.action is not None:
            self.action.setChecked(True)

    def _on_dock_visibility(self, visible):
        if self.action is not None:
            self.action.setChecked(visible)
