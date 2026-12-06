# -*- coding: utf-8 -*-
"""Turn a raw QgsHistoryEntry into something readable, and something runnable.

Two jobs live here, and they are different:

1. **Readable** - a one-line sentence for the dock panel::

       algorithm_id = "native:buffer"
       parameters   = {"INPUT": "a3f2-...-uuid", "DISTANCE": 500.0, "END_CAP_STYLE": 0}

   becomes ``缓冲区 · 输入图层 主干道_2024 · 距离 500``.

2. **Runnable** - the same entry rebuilt as a Python snippet the reader can
   paste into the QGIS console to get the identical result.

Everything is defensive on purpose: a single unexpected value must never break
the polling timer.
"""

import os

from qgis.core import (
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsProcessingParameterEnum,
    QgsProject,
)

_ALG_CACHE = {}
_MAX_ROW_CHARS = 90
_MAX_REPRO_ITEMS = 40

# QGIS stores parameters alphabetically, which puts "Dissolve result: no" ahead
# of the layer name. The panel line and the handout table both read better when
# the inputs come first and the output path comes last.
_PRIORITY = ("INPUT", "OVERLAY", "EXPRESSION", "FORMULA", "FIELD_NAME",
             "DISTANCE", "SEGMENTS", "TARGET_CRS")

# A QgsHistoryEntry carries no success flag, only the algorithm's own log. That
# log is the only place a failure shows up, so the handout's "报错标红" claim
# was silently dead until release 1.0.2: every step came out as OK.
# The markers are deliberately narrow - QgsProcessingFeedback only writes
# "Error:" for a real failure, so "0 errors" in a summary cannot trip it.
_ERROR_MARKERS = (
    "error:",
    "执行时出现错误",
    "错误:",
    "traceback (most recent call last)",
    "exception:",
)


def _error_summary(log_text):
    """Return the first error line of an algorithm log, or '' when it went fine."""
    if not log_text:
        return ""
    text = str(log_text)
    low = text.lower()
    if not any(m in low for m in _ERROR_MARKERS):
        return ""
    for line in text.splitlines():
        flat = line.strip()
        if flat and any(m in flat.lower() for m in _ERROR_MARKERS):
            return flat[:200]
    return "算法执行失败"


def _param_rank(item):
    key = item.get("key")
    if key == "OUTPUT":
        return 999
    if key in _PRIORITY:
        return _PRIORITY.index(key)
    return 100


def algorithm(alg_id):
    """Look up an algorithm definition, cached; returns None when unknown."""
    if not alg_id:
        return None
    if alg_id in _ALG_CACHE:
        return _ALG_CACHE[alg_id]
    alg = None
    try:
        alg = QgsApplication.processingRegistry().algorithmById(alg_id)
    except Exception:
        alg = None
    _ALG_CACHE[alg_id] = alg
    return alg


def format_value(param_def, raw):
    """Translate one parameter value into readable text."""
    if raw is None:
        return ""
    if isinstance(raw, bool):
        return "是" if raw else "否"

    # Enum: the history stores the index, the UI shows the option text.
    if isinstance(param_def, QgsProcessingParameterEnum) and isinstance(raw, int):
        try:
            options = param_def.options()
        except (AttributeError, RuntimeError):
            options = []
        if 0 <= raw < len(options):
            return options[raw]

    if isinstance(raw, QgsCoordinateReferenceSystem):
        return raw.authid() or raw.description() or "未知坐标系"

    if isinstance(raw, str):
        # The single most important translation: layer uuid -> layer name.
        name = _layer_name(raw)
        if name:
            return name
        if os.path.exists(raw):
            return os.path.basename(raw)
        return raw

    if isinstance(raw, (list, tuple)):
        parts = [format_value(None, v) for v in raw[:3]]
        text = "、".join(p for p in parts if p)
        if len(raw) > 3:
            text += "…"
        return text

    if isinstance(raw, float):
        return "{:g}".format(raw)

    return str(raw)


# --------------------------------------------------------------------- helpers
def _layer_name(value):
    """Return the layer name when *value* is a layer uuid present in project."""
    if not isinstance(value, str):
        return None
    try:
        layer = QgsProject.instance().mapLayer(value)
    except (AttributeError, RuntimeError):
        return None
    if layer is not None:
        return layer.name()
    return None


def _py_literal(value):
    """Best-effort Python literal for a parameter value."""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"
    if isinstance(value, QgsCoordinateReferenceSystem):
        return repr(value.authid())
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_py_literal(v) for v in value) + "]"
    if value is None:
        return "None"
    try:
        return repr(str(value))
    except Exception:
        return "'(无法序列化)'"


def build_repro(alg_id, params):
    """Rebuild the algorithm call as a paste-and-run Python snippet."""
    if not alg_id or not isinstance(params, dict):
        return ""

    setup = []
    call = []
    counter = 0
    ordered = list(params.items())
    ordered.sort(key=lambda kv: _param_rank({"key": kv[0]}))
    for key, value in ordered[:_MAX_REPRO_ITEMS]:
        name = _layer_name(value)
        if name:
            counter += 1
            var = "layer_{}".format(counter)
            setup.append("# {}：{}".format(key, name))
            setup.append(
                "{} = QgsProject.instance().mapLayersByName({})[0]".format(
                    var, _py_literal(name))
            )
            call.append('"{}": {}'.format(key, var))
        else:
            call.append('"{}": {}'.format(key, _py_literal(value)))

    lines = ["import processing", "from qgis.core import QgsProject", ""]
    if setup:
        lines.append("# 输入图层按当时的名字取回；若工程里已没有，请改成实际路径")
        lines.extend(setup)
        lines.append("")
    lines.append(
        'processing.run("{}", {{{}}})'.format(alg_id, ", ".join(call))
    )
    return "\n".join(lines)


# ------------------------------------------------------------------- main entry
def describe_entry(entry, max_params=3):
    """Return (kind, text, state, raw_dict) for one history entry."""
    data = getattr(entry, "entry", None) or {}
    if not isinstance(data, dict):
        data = {}

    alg_id = data.get("algorithm_id") or ""
    alg = algorithm(alg_id)
    if alg is not None:
        try:
            title = alg.displayName()
        except Exception:
            title = alg_id
    else:
        # Unknown algorithm (third-party provider not loaded): keep it honest.
        title = alg_id.split(":")[-1] if alg_id else "未知处理"

    defs = {}
    if alg is not None:
        try:
            defs = {d.name(): d for d in alg.parameterDefinitions()}
        except Exception:
            defs = {}

    params = data.get("parameters") or {}
    if not isinstance(params, dict):
        params = {}

    # Ordered, fully described parameter list for the handout.
    detailed = []
    for key, raw in params.items():
        param_def = defs.get(key)
        try:
            label = param_def.description() if param_def is not None else key
        except Exception:
            label = key
        value = format_value(param_def, raw)
        if value == "":
            continue
        detailed.append({
            "key": key,
            "label": label,
            "value": value,
            "raw": raw if isinstance(raw, (str, int, float, bool)) or raw is None
            else format_value(None, raw),
        })

    detailed.sort(key=_param_rank)
    shown = detailed[:max_params]
    text = title
    if shown:
        text += " · " + " · ".join(
            "{} {}".format(p["label"], p["value"]) for p in shown)
    if len(detailed) > len(shown):
        text += " · 共 {} 项参数".format(len(detailed))
    if len(text) > _MAX_ROW_CHARS:
        text = text[:_MAX_ROW_CHARS - 1] + "…"

    error = _error_summary(data.get("log"))
    if error:
        text += " · 执行失败"
        if len(text) > _MAX_ROW_CHARS:
            text = text[:_MAX_ROW_CHARS - 1] + "…"

    raw = {
        "algorithm_id": alg_id,
        "algorithm_title": title,
        "entry_id": getattr(entry, "id", None),
        "timestamp": str(getattr(entry, "timestamp", "")),
        "params": detailed,
        "parameters": {p["label"]: p["value"] for p in detailed},
        "python_command": data.get("python_command", ""),
        "repro": build_repro(alg_id, params),
        "error": error,
    }
    return "处理", text, ("错误" if error else "OK"), raw
