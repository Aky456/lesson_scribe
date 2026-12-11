# -*- coding: utf-8 -*-
"""Bilingual text layer for LessonScribe.

Two rules keep this simple and safe:

1. **Only display strings pass through here.** Internal values such as
   ``Step.kind`` ("处理" / "数据" / "标记") and ``Step.state`` ("OK" / "错误")
   are identifiers, not text. They stay Chinese in memory, in the JSON export
   and in every ``dict`` lookup, and only get translated at paint time. If they
   followed the language switch, ``KIND_CLASS`` and ``summary()`` would break
   on every English machine.

2. **Chinese is the fallback.** A missing key, an unreadable QGIS setting or a
   locale we do not recognise all resolve to Chinese, which is the language the
   bundled algorithm notes are written in.

The language is persisted in ``QgsSettings`` so a teacher switches once and the
panel stays in that language across QGIS restarts.
"""

DEFAULT_LANG = "zh"
LANGS = ("zh", "en")

_SETTINGS_KEY = "LessonScribe/language"
_LOCALE_KEY = "locale/userLocale"

_LANG = DEFAULT_LANG

# Every key is (Chinese, English). Keep both sides short: the dock is 400 px
# wide and the handout is read on A4.
_UI = {
    # ---------------------------------------------------------------- window
    "app.title": ("LessonScribe - 讲义笔", "LessonScribe"),
    "action.tip": ("打开讲义笔面板", "Open the LessonScribe panel"),
    "lang.switch": ("EN", "中"),
    "lang.tip": ("切换为英文界面", "Switch to Chinese"),

    # ------------------------------------------------------------------ hint
    "hint.init": ("点「开始录制」，之后的操作会自动出现在下面。",
                  "Click Start, then just work in QGIS - every step shows up below."),
    "hint.recording": ("正在录制：在 QGIS 里正常做你的操作就行，不用回来点任何东西。",
                       "Recording. Work normally in QGIS; you do not need to come back here."),
    "hint.stopped": ("已停止。点「导出讲义」生成网页版讲义；点「继续录制」可以接着记。",
                     "Stopped. Export a handout when ready, or click Resume to keep recording."),
    "hint.continued": ("继续录制：前面 {} 步都保留，接着往下做就行。",
                       "Recording resumed: the first {} steps are kept, carry on."),
    "hint.exported_html": ("{}。讲义的每一页都有参数、说明和可复现代码。",
                           "{}. Every step in the handout has its parameters, a note and runnable code."),
    "hint.exported_json": ("{}。下次可以把它载入回来继续整理。",
                           "{}. You can load it back later to keep working on it."),
    "hint.export_failed": ("导出失败，但已停止录制。记录还在面板里，可以再导出一次。",
                           "Export failed and recording stopped. The steps are still here; try exporting again."),

    # --------------------------------------------------------------- buttons
    "btn.start": ("开始录制", "Start"),
    "btn.stop": ("停止录制", "Stop"),
    "btn.resume": ("继续录制", "Resume"),
    "btn.mark": ("插入标记", "Add note"),
    "btn.pause": ("暂停", "Pause"),
    "btn.unpause": ("继续", "Continue"),
    "btn.export": ("导出讲义", "Export"),
    "btn.open": ("打开", "Open"),

    # --------------------------------------------------------------- columns
    "col.time": ("时间", "Time"),
    "col.kind": ("类型", "Kind"),
    "col.text": ("步骤", "Step"),
    "col.state": ("状态", "State"),

    # -------------------------------------------------------------- statuses
    "status.idle": ("就绪 · 未开始录制", "Ready · not recording"),
    "status.recording": ("录制中 · 已记录 {} 步", "Recording · {} steps"),
    "status.paused": ("已暂停 · 已记录 {} 步", "Paused · {} steps"),
    "status.ready": ("就绪 · 已记录 {} 步", "Ready · {} steps"),

    # -------------------------------------------------------------- messages
    "msg.cancelled": ("已取消，当前 {} 步记录仍保留", "Cancelled; the {} recorded steps are kept"),
    "msg.continued": ("已继续录制", "Recording resumed"),
    "msg.started": ("已开始录制", "Recording started"),
    "msg.stopped": ("已停止录制，共 {} 步", "Recording stopped, {} steps captured"),
    "msg.marked": ("已插入标记", "Note added"),
    "msg.nothing": ("还没有记录到任何步骤", "Nothing recorded yet"),
    "msg.export_failed": ("导出失败：{}", "Export failed: {}"),
    "msg.prefix_stopped": ("已停止录制并导出", "Stopped recording and exported"),
    "msg.prefix_done": ("已导出", "Exported"),

    # ------------------------------------------------------------ ask dialog
    "ask.title": ("接着录，还是重新开始？", "Continue this recording, or start over?"),
    "ask.text": ("当前有 {} 步记录还没有导出。",
                 "You have {} recorded steps that have not been exported."),
    "ask.info": ("「继续录制」：保留这 {0} 步，接着往后记\n"
                 "「重新开始」：清空这 {0} 步，从第 1 步重新录",
                 "Resume: keep these {0} steps and carry on\n"
                 "Start over: discard them and record from step 1"),
    "ask.continue": ("继续录制", "Resume"),
    "ask.new": ("重新开始", "Start over"),
    "ask.cancel": ("取消", "Cancel"),

    # -------------------------------------------------------------- mark box
    "mark.title": ("插入标记", "Add a note"),
    "mark.label": ("这一步要注意什么？", "What should students notice at this point?"),
    "mark.empty": ("（未填写说明）", "(no note)"),

    # ----------------------------------------------------------- file dialog
    "export.title": ("导出讲义", "Export handout"),
    "export.filter": ("讲义网页 (*.html);;会话数据 (*.json)",
                      "Handout (*.html);;Session data (*.json)"),
    "file.prefix": ("QGIS讲义", "QGIS-handout"),

    # ------------------------------------------------------------ step kinds
    "kind.process": ("处理", "Process"),
    "kind.data": ("数据", "Data"),
    "kind.view": ("视图", "View"),
    "kind.mark": ("标记", "Note"),

    # ----------------------------------------------------------- step states
    "state.ok": ("OK", "OK"),
    "state.warn": ("提示", "Warning"),
    "state.error": ("错误", "Error"),

    # ------------------------------------------------------------- recording
    "layer.loaded": ("加载图层 {}（{}） · {}", "Loaded layer {} ({}) - {}"),
    # The bracketed English term is the point: a reader working in an English
    # QGIS has to know that "vector" is 矢量 and "raster" is 栅格.
    "layer.type.vector": ("矢量图层（Vector）", "Vector layer"),
    "layer.type.raster": ("栅格图层（Raster）", "Raster layer"),
    "layer.type.pointcloud": ("点云图层（Point cloud）", "Point cloud layer"),
    "layer.type.mesh": ("网格图层（Mesh）", "Mesh layer"),
    "layer.type.vectortile": ("矢量瓦片（Vector tile）", "Vector tile layer"),
    "layer.type.annotation": ("注记图层（Annotation）", "Annotation layer"),
    "layer.type.other": ("图层（Layer）", "Layer"),
    "layer.unknown_crs": ("未知坐标系", "unknown CRS"),
    "parse.failed": ("无法解析的一步（{}）", "Unreadable step ({})"),
    "project.unsaved": ("(未保存工程)", "(unsaved project)"),

    # --------------------------------------------------------------- handout
    "cover.kicker": ("LessonScribe · 实验讲义", "LessonScribe · lab handout"),
    "cover.sub": ("这份讲义由记录自动整理：每一步都有参数、说明和可复现的代码。",
                  "Generated from the recording: every step carries its parameters, "
                  "an explanation and runnable code."),
    "sec.overview": ("本次实验概况", "Session overview"),
    "sec.steps": ("操作记录", "Steps"),
    "sec.steps_sub": ("按时间顺序", "in order"),
    "meta.date": ("录制日期", "Recorded"),
    "meta.duration": ("用时", "Duration"),
    "meta.project": ("工程", "Project"),
    "meta.crs": ("坐标参考系", "CRS"),
    "meta.qgis": ("QGIS 版本", "QGIS version"),
    "meta.steps": ("步骤数", "Steps"),
    "meta.steps_value": ("{} 步", "{} steps"),
    "title.suffix": ("{}　操作讲义", "{} - lab handout"),
    "title.default": ("QGIS 操作讲义", "QGIS lab handout"),
    "summary.steps": ("本次共记录 {} 个操作步骤", "{} steps recorded"),
    "summary.with_algos": ("，用到 {} 个处理工具（{}）", ", using {} tools ({})"),
    "summary.errors": ("；其中 {} 步报错，已在文中标红",
                       "; {} of them failed and are marked in red"),
    "summary.no_errors": ("；整个过程没有报错", "; nothing failed along the way"),
    "summary.empty": ("这次录制没有采集到步骤", "This recording captured no steps"),
    "punct.end": ("。", "."),
    "stat.steps": ("操作步骤", "steps"),
    "stat.algs": ("处理工具", "tools"),
    "stat.layers": ("加载图层", "layers"),
    "stat.errors": ("报错步骤", "failed"),
    "empty.steps": ("没有记录到步骤。开始录制后在 QGIS 里做操作，步骤会自动出现在这里。",
                    "No steps yet. Start recording and work in QGIS; each step lands here."),
    "footer.generated": ("LessonScribe v{} 自动生成 · {}", "Generated by LessonScribe v{} · {}"),
    "footer.coverage": ("收录 {} 个常用算法的讲解", "Built-in notes for {} common algorithms"),

    # -------------------------------------------------- handout step details
    "table.param": ("参数", "Parameter"),
    "table.value": ("取值", "Value"),
    "table.note": ("说明", "Note"),
    "note.failed": ("这一步执行失败了：", "This step failed:"),
    "note.failed_default": ("算法没有跑完，下面的参数只记录了当时的输入",
                            "The algorithm did not finish; the parameters below are what was sent in"),
    "note.why": ("什么时候用：", "When to use it: "),
    "note.pitfall": ("常见坑：", "Common trap: "),
    "note.repro": ("复现这一步的 Python 代码", "Python that reproduces this step"),
    "note.figure": ("这一步执行后的地图视图", "Map canvas after this step"),

    # ------------------------------------------------------------ durations
    "dur.hour": ("{} 小时 {} 分", "{} h {} min"),
    "dur.min": ("{} 分 {} 秒", "{} min {} s"),
    "dur.sec": ("{} 秒", "{} s"),

    # -------------------------------------------------------- human readable
    "bool.yes": ("是", "Yes"),
    "bool.no": ("否", "No"),
    "output.temporary": ("{}（临时图层，未存盘）", "{} (temporary layer, not saved)"),
    "output.temporary_anon": ("临时图层（未存盘）", "Temporary layer (not saved)"),
    "list.sep": ("、", ", "),
    "param.more": ("共 {} 项参数", "{} parameters"),
    "step.failed": ("执行失败", "failed"),
    "alg.unknown": ("未知处理", "Unknown algorithm"),
    "alg.failed": ("算法执行失败", "The algorithm failed"),
    "value.unserializable": ("(无法序列化)", "(cannot be serialized)"),
    "repro.comment_layer": ("# {}：{}", "# {}: {}"),
    "repro.setup_note": ("# 输入图层按当时的名字取回；若工程里已没有，请改成实际路径",
                         "# layers are looked up by the name they had at the time; "
                         "edit this if the layer is gone"),
    # Not algorithm parameters: QGIS records the run-time context next to them.
    "context.distance_units": ("距离单位", "Distance units"),
    "context.area_units": ("面积单位", "Area units"),
    "context.ellipsoid": ("参考椭球", "Ellipsoid"),
}


def _setting(key, default=""):
    """Read a QgsSettings value, returning *default* when QGIS is unavailable."""
    try:
        from qgis.core import QgsSettings

        value = QgsSettings().value(key, default)
    except (ImportError, AttributeError, RuntimeError, TypeError):
        return default
    return default if value in (None, "") else value


def detect_language():
    """Stored choice first, then the QGIS locale, then Chinese."""
    stored = str(_setting(_SETTINGS_KEY, ""))
    if stored in LANGS:
        return stored
    locale = str(_setting(_LOCALE_KEY, ""))[:2].lower()
    if locale == "zh":
        return "zh"
    if locale:
        return "en"
    return DEFAULT_LANG


def current_language():
    return _LANG


def set_language(code, persist=True):
    """Switch language. Returns the language actually in effect."""
    global _LANG
    _LANG = code if code in LANGS else DEFAULT_LANG
    if persist:
        _save_language(_LANG)
    return _LANG


def _save_language(code):
    try:
        from qgis.core import QgsSettings

        QgsSettings().setValue(_SETTINGS_KEY, code)
    except (ImportError, AttributeError, RuntimeError, TypeError):
        return False
    return True


def toggle_language():
    """Flip between the two languages; used by the panel button."""
    return set_language("en" if _LANG == "zh" else "zh")


def tr(key, *args, **kwargs):
    """Translate *key* into the active language, formatting when asked."""
    entry = _UI.get(key)
    if entry is None:
        return key
    text = entry[1] if _LANG == "en" else entry[0]
    if not text:
        text = entry[0]
    if args or kwargs:
        try:
            return text.format(*args, **kwargs)
        except (IndexError, KeyError, ValueError):
            return text
    return text


def is_english():
    return _LANG == "en"


# Step.kind and Step.state stay Chinese in memory because KIND_CLASS,
# STATE_COLORS and Session.summary() look them up. These two helpers are the
# only sanctioned way to turn them into something a reader should see.
_KIND_KEYS = {
    "处理": "kind.process",
    "数据": "kind.data",
    "视图": "kind.view",
    "标记": "kind.mark",
}
_STATE_KEYS = {"OK": "state.ok", "提示": "state.warn", "错误": "state.error"}


def kind_label(kind):
    """Display name for an internal kind value; unknown values pass through."""
    key = _KIND_KEYS.get(kind)
    return tr(key) if key else kind


def state_label(state):
    """Display name for an internal state value; unknown values pass through."""
    key = _STATE_KEYS.get(state)
    return tr(key) if key else state
