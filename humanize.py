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

from . import glossary, i18n

_ALG_CACHE = {}
_MAX_ROW_CHARS = 90
_MAX_REPRO_ITEMS = 40

# QGIS stores parameters alphabetically, which puts "Dissolve result: no" ahead
# of the layer name. The panel line and the handout table both read better when
# the inputs come first and the output path comes last.
_PRIORITY = ("INPUT", "OVERLAY", "EXPRESSION", "FORMULA", "FIELD_NAME",
             "DISTANCE", "SEGMENTS", "TARGET_CRS")

# QGIS 3.44 stores the run-time context beside the algorithm inputs and nests
# the inputs themselves one level down:
#
#     {"area_units": "m2", "distance_units": "meters",
#      "ellipsoid": "EPSG:1024", "inputs": {"INPUT": ..., "DISTANCE": 500}}
#
# Feeding that map straight back to ``processing.run`` fails with "Unknown
# parameter: area_units", so every consumer (panel row, handout table, snippet)
# works on the flattened inputs instead. The three context values are kept, but
# labelled as context rather than as algorithm parameters.
_CONTEXT_KEYS = ("distance_units", "area_units", "ellipsoid")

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
    return i18n.tr("alg.failed")


def split_context(params):
    """Return (inputs, context) for a history entry's parameter map.

    Older QGIS builds store the inputs flat, so the context is empty and the
    map is returned untouched; 3.40+ wraps them as described above.
    """
    if not isinstance(params, dict):
        return {}, {}
    inner = params.get("inputs")
    if not isinstance(inner, dict) or not inner:
        return params, {}
    context = {k: params[k] for k in _CONTEXT_KEYS if k in params}
    return inner, context


def _param_rank(item):
    key = item.get("key")
    if key == "OUTPUT":
        return 999
    if key in _CONTEXT_KEYS:
        return 900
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
        return i18n.tr("bool.yes") if raw else i18n.tr("bool.no")

    # Enum: the history stores the index, the UI shows the option text.
    if isinstance(param_def, QgsProcessingParameterEnum) and isinstance(raw, int):
        try:
            options = param_def.options()
        except (AttributeError, RuntimeError):
            options = []
        if 0 <= raw < len(options):
            return options[raw]

    if isinstance(raw, QgsCoordinateReferenceSystem):
        return raw.authid() or raw.description() or i18n.tr("layer.unknown_crs")

    if isinstance(raw, str):
        # The single most important translation: layer uuid -> layer name.
        name = _layer_name(raw)
        if name:
            return name
        # A data source string carries its sub-dataset: "file.gpkg|layername=x".
        # Printing the raw string in the table pushes the actual layer name off
        # the page, so keep the file name plus the layer inside it. Done without
        # touching the disk: the handout is rendered on the machine that made
        # the recording, but the path may already be gone by then.
        base = raw.split("|")[0]
        inside = ""
        for part in raw.split("|")[1:]:
            if part.startswith("layername="):
                inside = part[len("layername="):]
        leaf = os.path.basename(base.replace("\\", "/"))
        if inside and leaf:
            return "{} · {}".format(leaf, inside)
        if os.path.exists(base):
            return leaf
        if os.path.exists(raw):
            return os.path.basename(raw)
        return raw

    if isinstance(raw, (list, tuple)):
        parts = [format_value(None, v) for v in raw[:3]]
        text = i18n.tr("list.sep").join(p for p in parts if p)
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
        return "'{}'".format(i18n.tr("value.unserializable"))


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
            setup.append(i18n.tr("repro.comment_layer", key, name))
            setup.append(
                "{} = QgsProject.instance().mapLayersByName({})[0]".format(
                    var, _py_literal(name))
            )
            call.append('"{}": {}'.format(key, var))
        else:
            call.append('"{}": {}'.format(key, _py_literal(value)))

    lines = ["import processing", "from qgis.core import QgsProject", ""]
    if setup:
        lines.append(i18n.tr("repro.setup_note"))
        lines.extend(setup)
        lines.append("")
    lines.append(
        'processing.run("{}", {{{}}})'.format(alg_id, ", ".join(call))
    )
    return "\n".join(lines)


def _clip(text):
    """Cut an over-long panel sentence, keeping the ellipsis inside the budget."""
    if len(text) > _MAX_ROW_CHARS:
        return text[:_MAX_ROW_CHARS - 1] + "…"
    return text


def _has_cjk(text):
    """True when the string contains Chinese characters."""
    return any("\u4e00" <= ch <= "\u9fff" for ch in text or "")


def display_label(item):
    """Parameter label to print, in the active language.

    QGIS reports ``description()`` in *its own* interface language, so a step
    recorded on an English QGIS stores "Input layer" and a Chinese handout
    built straight from it ends up with an English table. Our own label table
    therefore wins; the recorded wording is only a fallback for keys we have
    never seen.
    """
    key = item.get("key")
    recorded = (item.get("label") or "").strip()
    ours = glossary.label(key)
    if ours:
        return ours
    if i18n.is_english() and _has_cjk(recorded):
        return key or recorded
    return recorded or key or ""


def alternate_label(item):
    """English UI wording printed under a Chinese label; '' when not needed.

    A reader whose QGIS speaks English sees "Input layer" on screen but
    "输入图层" in the handout, and has no way to tell they are the same field.
    The second line closes that gap; it stays empty in an English handout and
    when the stored label is already English.
    """
    if i18n.is_english():
        return ""
    shown = display_label(item)
    if not _has_cjk(shown):
        return ""
    alt = glossary.english_label(item.get("key"))
    if alt and alt != shown:
        return alt
    # Keys we have never seen have no table entry; the recorded wording is
    # still the English the reader's own screen shows.
    recorded = (item.get("label") or "").strip()
    if recorded and not _has_cjk(recorded) and recorded != shown and len(recorded) <= 40:
        return recorded
    return ""


def display_value(item):
    """Parameter value to print, in the active language.

    Only booleans need work: ``format_value`` turned True into "是" while the
    step was recorded, and ``item["raw"]`` kept the original flag, so a step
    captured in Chinese can still read "Yes" in an English handout.
    """
    value = item.get("value")
    if value is None or value == "":
        return ""
    flag = item.get("raw")
    if isinstance(flag, bool):
        return i18n.tr("bool.yes" if flag else "bool.no")
    if value == "是":
        return i18n.tr("bool.yes")
    if value == "否":
        return i18n.tr("bool.no")
    # "TEMPORARY_OUTPUT" says where the result went, not what it is; the layer
    # name is what the reader recognises in the legend afterwards.
    if item.get("key") == "OUTPUT" and value == "TEMPORARY_OUTPUT":
        name = (item.get("label") or "").strip()
        return (i18n.tr("output.temporary", name) if name
                else i18n.tr("output.temporary_anon"))
    # An enum was stored as its option text in the recording language; in an
    # English handout that would read "圆角". QGIS offers no second language, so
    # only the enums we can name for certain are re-spelled.
    if i18n.is_english() and isinstance(flag, int):
        alt = glossary.enum_text(item.get("key"), flag)
        if alt:
            return alt
    return value


def _row_text(title, detailed, error, max_params=3):
    """One panel sentence: title, a few parameters, a total, a failure mark."""
    shown = detailed[:max_params]
    text = title
    if shown:
        text += " · " + " · ".join(
            "{} {}".format(display_label(p), display_value(p)) for p in shown)
    if len(detailed) > len(shown):
        text += " · " + i18n.tr("param.more", len(detailed))
    if error:
        text += " · " + i18n.tr("step.failed")
    return _clip(text)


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
        title = alg_id.split(":")[-1] if alg_id else i18n.tr("alg.unknown")
    # An English handout must not be titled "缓冲区" just because QGIS itself
    # runs in Chinese, so our own short name wins over the recorded one. The
    # stored title stays plain; the bracketed English name is added at display
    # time so a language switch cannot leave "缓冲区（Buffer）（Buffer）" behind.
    title = glossary.algorithm_name(alg_id, title)
    display_title = glossary.bilingual_name(alg_id, title)

    defs = {}
    if alg is not None:
        try:
            defs = {d.name(): d for d in alg.parameterDefinitions()}
        except Exception:
            defs = {}

    params = data.get("parameters") or {}
    if not isinstance(params, dict):
        params = {}
    params, context = split_context(params)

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

    # The context rows go after the real parameters and before the output file,
    # so "distance: 500" still reads as 500 metres.
    for key in _CONTEXT_KEYS:
        if key not in context:
            continue
        detailed.append({
            "key": key,
            "label": i18n.tr("context." + key),
            "value": format_value(None, context[key]),
            "raw": context[key],
        })

    detailed.sort(key=_param_rank)
    error = _error_summary(data.get("log"))
    text = _row_text(display_title, detailed, error, max_params)

    raw = {
        "algorithm_id": alg_id,
        "algorithm_title": title,
        "entry_id": getattr(entry, "id", None),
        "timestamp": str(getattr(entry, "timestamp", "")),
        "params": detailed,
        "parameters": {p["label"]: p["value"] for p in detailed},
        "params_raw": _plain_params(params),
        "python_command": data.get("python_command", ""),
        "repro": build_repro(alg_id, params),
        "error": error,
    }
    return "处理", text, ("错误" if error else "OK"), raw


# ------------------------------------------------ rebuilding after a switch
_MARK_PLACEHOLDERS = ("（未填写说明）", "(no note)")
_UNKNOWN_CRS = ("", "未知坐标系", "unknown CRS")


def _plain_params(params):
    """Only the values that survive a round trip and can rebuild a snippet."""
    out = {}
    for key, value in (params or {}).items():
        if value is None or isinstance(value, (str, int, float, bool)):
            out[key] = value
    return out


def rebuild_text(step):
    """Re-express an already recorded step in the active language.

    Switching the panel to English must not leave Chinese sentences sitting
    above the English ones, so each sentence is rebuilt from ``Step.raw``: the
    parameter list, the layer name and the error text are all still in there.
    Returns ``None`` when there is nothing to rebuild - a note the user typed is
    their own words and must survive the switch untouched.
    """
    raw = getattr(step, "raw", None) or {}
    if not isinstance(raw, dict):
        raw = {}

    if raw.get("algorithm_id") or raw.get("algorithm_title"):
        alg_id = raw.get("algorithm_id") or ""
        plain = raw.get("params_raw")
        if plain:
            # The snippet carries comments in the recording language
            # ("# 输入图层按当时的名字取回"); regenerate it so an English handout
            # does not ship Chinese code comments.
            raw["repro"] = build_repro(alg_id, plain)
        title = raw.get("algorithm_title") or i18n.tr("alg.unknown")
        return _row_text(title_for(title, alg_id), raw.get("params") or [],
                         raw.get("error"))

    if raw.get("layer"):
        crs = raw.get("crs") or ""
        if crs in _UNKNOWN_CRS:
            crs = i18n.tr("layer.unknown_crs")
        kind = raw.get("layer_type") or "other"
        return _clip(i18n.tr("layer.loaded", raw.get("layer"), crs,
                             i18n.tr("layer.type." + kind)))

    if getattr(step, "kind", "") == "标记":
        if getattr(step, "text", "") in _MARK_PLACEHOLDERS:
            return i18n.tr("mark.empty")
    return None


def title_for(recorded, alg_id):
    """The algorithm name to show: ours wins, with the English name attached."""
    return glossary.bilingual_name(alg_id, recorded)
