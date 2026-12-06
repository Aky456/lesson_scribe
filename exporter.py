# -*- coding: utf-8 -*-
"""Render a finished session as a single-file HTML handout.

Design constraints, in order of importance:

1. **One file.** Images are inlined as base64, CSS is inlined, no CDN, no
   external font. A handout that needs a folder of assets is not a handout.
2. **Printable.** A4 page box, no dark backgrounds, nothing that disappears
   when the teacher prints it.
3. **Reads like teaching material, not a log.** Every processing step carries
   what it does, why one would use it, the trap people fall into, the full
   parameter table, and a script that reproduces it.
"""

import html
import os
from datetime import datetime

from . import PLUGIN_VERSION, glossary

KIND_CLASS = {"处理": "k-process", "数据": "k-data", "视图": "k-view", "标记": "k-mark"}

_CSS = """
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body {
  margin: 0; padding: 0 18px 48px;
  font-family: -apple-system, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif;
  color: #23303f; background: #ffffff; line-height: 1.75;
  font-size: 15px; -webkit-font-smoothing: antialiased;
}
.wrap { max-width: 860px; margin: 0 auto; }

/* ---------------------------------------------------------------- cover */
.cover { padding: 46px 0 26px; border-bottom: 3px solid #1e4fa8; }
.kicker {
  font-size: 12px; letter-spacing: 2.4px; text-transform: uppercase;
  color: #1e4fa8; font-weight: 600; margin-bottom: 12px;
}
.cover h1 {
  margin: 0 0 6px; font-size: 31px; line-height: 1.32; font-weight: 700;
  letter-spacing: -0.3px;
}
.cover .sub { color: #6b7789; font-size: 14px; margin-bottom: 22px; }
.meta {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 1px;
  background: #e3e9f3; border: 1px solid #e3e9f3; border-radius: 6px; overflow: hidden;
}
.meta div { background: #f8fafd; padding: 9px 12px; }
.meta dt { font-size: 11px; color: #7b8798; margin: 0 0 2px; letter-spacing: .4px; }
.meta dd { margin: 0; font-size: 13.5px; font-weight: 600; color: #1b2838; word-break: break-all; }

/* ------------------------------------------------------------- overview */
.overview { padding: 28px 0 6px; }
h2.sec {
  font-size: 19px; margin: 0 0 14px; padding-bottom: 8px;
  border-bottom: 1px solid #e6ecf5; font-weight: 700;
}
h2.sec span { color: #9aa6b8; font-weight: 500; font-size: 13px; margin-left: 8px; }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-bottom: 16px; }
.stat { background: #f6f9fe; border: 1px solid #e2eaf6; border-radius: 7px; padding: 12px 14px; }
.stat b { display: block; font-size: 25px; line-height: 1.2; color: #1e4fa8; font-weight: 700; }
.stat span { font-size: 12px; color: #6b7789; }
.stat.warn b { color: #a33; }
.summary-line { font-size: 14px; color: #3d4b5d; margin: 0 0 14px; }
.chips { display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 8px; }
.chip {
  font-size: 12.5px; padding: 3px 10px; border-radius: 20px;
  background: #eaf1fd; color: #1e4fa8; border: 1px solid #d3e2fa;
}

/* ---------------------------------------------------------------- steps */
.steps { padding-top: 26px; }
.step { display: flex; gap: 16px; position: relative; padding-bottom: 4px; }
.rail { flex: 0 0 34px; position: relative; }
.rail::before {
  content: ""; position: absolute; left: 16px; top: 26px; bottom: -6px;
  width: 2px; background: #e6ecf5;
}
.step:last-child .rail::before { display: none; }
.num {
  width: 34px; height: 34px; border-radius: 50%; display: flex;
  align-items: center; justify-content: center; font-size: 13px; font-weight: 700;
  background: #1e4fa8; color: #fff; position: relative; z-index: 1;
}
.k-data .num { background: #2f7d63; }
.k-mark .num { background: #b4762a; }
.k-view .num { background: #7b8798; }
.body { flex: 1; min-width: 0; padding-bottom: 26px; }
.row { display: flex; align-items: center; gap: 9px; margin-bottom: 3px; }
.time { font-size: 12px; color: #8b97a8; font-variant-numeric: tabular-nums; }
.tag {
  font-size: 11px; padding: 1px 7px; border-radius: 3px;
  background: #eef2f8; color: #5a6880; letter-spacing: .3px;
}
.k-process .tag { background: #eaf1fd; color: #1e4fa8; }
.k-data .tag { background: #e9f5ef; color: #2f7d63; }
.k-mark .tag { background: #fdf3e6; color: #96601c; }
.step h3 { margin: 0 0 4px; font-size: 16.5px; font-weight: 650; line-height: 1.5; }
.lead { margin: 0 0 10px; color: #3d4b5d; font-size: 14px; }
.err { color: #a32d2d; font-weight: 600; }

/* --------------------------------------------------------------- params */
table.params {
  width: 100%; border-collapse: collapse; margin: 6px 0 12px;
  font-size: 13px; background: #fbfcfe;
}
table.params th {
  text-align: left; font-weight: 600; color: #5a6880; font-size: 11.5px;
  padding: 6px 10px; border-bottom: 1px solid #e2e9f4; background: #f3f7fd;
  letter-spacing: .4px;
}
table.params td { padding: 6px 10px; border-bottom: 1px solid #edf1f7; vertical-align: top; }
table.params tr:last-child td { border-bottom: none; }
table.params td.k { color: #1b2838; font-weight: 600; width: 27%; }
table.params td.v { width: 38%; word-break: break-word; }
table.params td.n { color: #7b8798; font-size: 12px; }

/* ----------------------------------------------------------------- notes */
.note { margin: 0 0 8px; font-size: 13.5px; padding-left: 11px; border-left: 3px solid #dbe4f2; color: #465468; }
.note b { color: #23303f; font-weight: 650; }
.note.pitfall { border-left-color: #e8c9a0; background: #fdfaf5; padding: 8px 12px; border-radius: 0 5px 5px 0; }
.note.pitfall b { color: #8a5a1c; }

/* ------------------------------------------------------------------ code */
details { margin: 10px 0 12px; border: 1px solid #e2e9f4; border-radius: 6px; background: #fbfcfe; }
details summary {
  cursor: pointer; padding: 8px 12px; font-size: 13px; font-weight: 600;
  color: #1e4fa8; list-style: none;
}
details summary::-webkit-details-marker { display: none; }
details summary::before { content: "▸ "; font-size: 11px; }
details[open] summary::before { content: "▾ "; }
pre {
  margin: 0; padding: 12px 14px; overflow-x: auto; font-size: 12.5px;
  line-height: 1.65; background: #f4f7fc; border-top: 1px solid #e2e9f4;
  font-family: "Cascadia Mono", Consolas, "SF Mono", monospace; color: #24313f;
  white-space: pre-wrap; word-break: break-word;
}

/* ------------------------------------------------------------------- img */
figure { margin: 10px 0 4px; }
figure img {
  width: 100%; height: auto; display: block; border: 1px solid #dfe6f1;
  border-radius: 6px;
}
/* Data-loading steps get a smaller figure: the interesting screenshots are the
   processing ones, and keeps a long handout from turning into a photo album. */
.k-data figure img { width: 64%; }
figure figcaption { font-size: 11.5px; color: #8b97a8; margin-top: 5px; }

/* ---------------------------------------------------------------- footer */
footer {
  margin-top: 34px; padding-top: 16px; border-top: 1px solid #e6ecf5;
  font-size: 12px; color: #8b97a8; display: flex; justify-content: space-between;
  gap: 16px; flex-wrap: wrap;
}
.empty { padding: 40px; text-align: center; color: #8b97a8; background: #f8fafd; border-radius: 8px; }

/* ---------------------------------------------------------------- print */
@media print {
  body { padding: 0; font-size: 10.5pt; }
  .cover { padding-top: 0; }
  .step { break-inside: avoid; }
  details { break-inside: avoid; }
  details > pre { display: block; }
  details:not([open]) > *:not(summary) { display: block; }
  footer { break-inside: avoid; }
}
@page { size: A4; margin: 16mm 14mm; }
"""


def _e(value):
    return html.escape("" if value is None else str(value), quote=True)


def _fmt_duration(started, ended):
    if not started or not ended:
        return "—"
    try:
        a = datetime.strptime(started, "%Y-%m-%d %H:%M:%S")
        b = datetime.strptime(ended, "%Y-%m-%d %H:%M:%S")
    except Exception:
        return "—"
    minutes, seconds = divmod(max(0, int((b - a).total_seconds())), 60)
    if minutes >= 60:
        hours, minutes = divmod(minutes, 60)
        return "{} 小时 {} 分".format(hours, minutes)
    return "{} 分 {} 秒".format(minutes, seconds) if minutes else "{} 秒".format(seconds)


def _date_of(stamp):
    return (stamp or "").split(" ")[0] or datetime.now().strftime("%Y-%m-%d")


def _title_for(session):
    if session.title:
        return session.title
    project = (session.meta or {}).get("project") or ""
    if project and project != "(未保存工程)":
        return "{}　操作讲义".format(os.path.splitext(os.path.basename(project))[0])
    return "QGIS 操作讲义"


def _param_table(detail):
    rows = []
    for item in detail:
        note = glossary.parameter_note(item.get("key"))
        rows.append(
            "<tr><td class=\"k\">{}</td><td class=\"v\">{}</td><td class=\"n\">{}</td></tr>"
            .format(_e(item.get("label") or item.get("key")),
                    _e(item.get("value")), _e(note))
        )
    if not rows:
        return ""
    return (
        "<table class=\"params\"><thead><tr>"
        "<th>参数</th><th>取值</th><th>说明</th></tr></thead><tbody>"
        + "".join(rows) + "</tbody></table>"
    )


def _step_block(index, step, include_snapshots=True):
    kind_class = KIND_CLASS.get(step.kind, "k-process")
    parts = ["<article class=\"step {}\" id=\"step-{}\">".format(kind_class, index)]
    parts.append("<div class=\"rail\"><div class=\"num\">{:02d}</div></div>".format(index))
    parts.append("<div class=\"body\">")
    parts.append(
        "<div class=\"row\"><span class=\"time\">{}</span>"
        "<span class=\"tag\">{}</span></div>".format(_e(step.time), _e(step.kind))
    )

    raw = step.raw or {}
    is_process = step.kind == "处理" and raw.get("algorithm_id")

    if is_process:
        title = raw.get("algorithm_title") or step.text.split(" · ")[0]
        parts.append("<h3>{}</h3>".format(_e(title)))
        if step.state == "错误":
            parts.append(
                "<p class=\"note pitfall\"><b>这一步执行失败了：</b>{}</p>".format(
                    _e(raw.get("error") or "算法没有跑完，下面的参数只记录了当时的输入"))
            )
        note = glossary.algorithm_note(raw.get("algorithm_id"))
        if note.get("what"):
            parts.append("<p class=\"lead\">{}</p>".format(_e(note["what"])))
        else:
            parts.append("<p class=\"lead\">{}</p>".format(_e(step.text)))
        parts.append(_param_table(raw.get("params") or []))
        if note.get("why"):
            parts.append("<p class=\"note\"><b>什么时候用：</b>{}</p>".format(_e(note["why"])))
        if note.get("pitfall"):
            parts.append("<p class=\"note pitfall\"><b>常见坑：</b>{}</p>".format(
                _e(note["pitfall"])))
        repro = raw.get("repro") or raw.get("python_command") or ""
        if repro:
            parts.append(
                "<details open><summary>复现这一步的 Python 代码</summary>"
                "<pre>{}</pre></details>".format(_e(repro))
            )
    else:
        cls = " class=\"err\"" if step.state == "错误" else ""
        parts.append("<h3{}>{}</h3>".format(cls, _e(step.text)))

    if include_snapshots and step.snapshot:
        parts.append(
            "<figure><img alt=\"这一步执行后的地图视图\" "
            "src=\"data:image/jpeg;base64,{}\">"
            "<figcaption>这一步执行后的地图视图</figcaption></figure>".format(step.snapshot)
        )
    parts.append("</div></article>")
    return "".join(parts)


def render(session, title=None, include_snapshots=True):
    """Build the handout HTML as a string."""
    summary = session.summary()
    meta = session.meta or {}
    shown_title = title or _title_for(session)

    project = meta.get("project") or "(未保存工程)"
    if project and project != "(未保存工程)":
        project = os.path.basename(project)

    meta_cells = [
        ("录制日期", _date_of(session.started_at)),
        ("用时", _fmt_duration(session.started_at, session.ended_at)),
        ("工程", project),
        ("坐标参考系", meta.get("crs") or "—"),
        ("QGIS 版本", meta.get("qgis_version") or "—"),
        ("步骤数", "{} 步".format(summary["total"])),
    ]
    meta_html = "".join(
        "<div><dt>{}</dt><dd>{}</dd></div>".format(_e(k), _e(v)) for k, v in meta_cells
    )

    algos = summary["algorithms"]
    chips = "".join("<span class=\"chip\">{}</span>".format(_e(a)) for a in algos)
    chips_html = (
        "<div class=\"chips\">{}</div>".format(chips) if chips else ""
    )

    if summary["total"]:
        sentence = "本次共记录 {} 个操作步骤".format(summary["total"])
        if algos:
            sentence += "，用到 {} 个处理工具（{}）".format(len(algos), "、".join(algos))
        sentence += "。"
        if summary["errors"]:
            sentence += "其中 {} 步报错，已在文中标红。".format(summary["errors"])
        else:
            sentence += "整个过程没有报错。"
    else:
        sentence = "这次录制没有采集到步骤。"

    stats = [
        ("{}".format(summary["total"]), "操作步骤", ""),
        ("{}".format(len(algos)), "处理工具", ""),
        ("{}".format(summary["kinds"].get("数据", 0)), "加载图层", ""),
        ("{}".format(summary["errors"]), "报错步骤", " warn" if summary["errors"] else ""),
    ]
    stats_html = "".join(
        "<div class=\"stat{}\"><b>{}</b><span>{}</span></div>".format(cls, num, label)
        for num, label, cls in stats
    )

    if session.steps:
        steps_html = "".join(
            _step_block(i + 1, s, include_snapshots)
            for i, s in enumerate(session.steps)
        )
    else:
        steps_html = (
            "<div class=\"empty\">没有记录到步骤。开始录制后在 QGIS 里做操作，"
            "步骤会自动出现在这里。</div>"
        )

    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<div class="wrap">

<header class="cover">
  <div class="kicker">LessonScribe · 实验讲义</div>
  <h1>{title}</h1>
  <div class="sub">这份讲义由记录自动整理：每一步都有参数、说明和可复现的代码。</div>
  <dl class="meta">{meta}</dl>
</header>

<section class="overview">
  <h2 class="sec">本次实验概况</h2>
  <div class="stats">{stats}</div>
  <p class="summary-line">{sentence}</p>
  {chips}
</section>

<section class="steps">
  <h2 class="sec">操作记录 <span>按时间顺序</span></h2>
  {steps}
</section>

<footer>
  <span>LessonScribe v{version} 自动生成 · {generated}</span>
  <span>收录 {coverage} 个常用算法的讲解</span>
</footer>

</div>
</body>
</html>
""".format(
        title=_e(shown_title),
        css=_CSS,
        meta=meta_html,
        stats=stats_html,
        sentence=_e(sentence),
        chips=chips_html,
        steps=steps_html,
        version=_e(PLUGIN_VERSION),
        generated=_e(generated),
        coverage=glossary.coverage(),
    )


def default_filename(session):
    """A sensible file name: handout_2026-12-04_1432.html"""
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    return "QGIS讲义_{}.html".format(stamp)


def export(session, path, title=None):
    """Write the handout to *path* and return it."""
    session.finish()
    text = render(session, title=title)
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path
