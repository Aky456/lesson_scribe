# LessonScribe

**English** · [中文](README.md)

Turn a QGIS workflow into a lesson handout someone else can actually follow.

A student just works in QGIS as usual; the plugin records in the background. When the work is
done, one click exports a **single-file HTML** handout: every step carries its full parameter
table, a one-sentence plain-language explanation, the usual pitfall, the canvas screenshot taken
at that moment, and a Python snippet that reproduces the step. The handout prints cleanly on A4
and needs no network and no image folder.

A Chinese handout also carries the English interface wording: headings read 「缓冲区（Buffer）」, layer steps read 「矢量图层（Vector）」/「栅格图层（Raster）」, and every parameter label gets the English field name underneath, so a reader whose QGIS speaks English can still find the same control.

## Install

1. Run `python build.py` to produce `lesson_scribe-<version>.zip`
2. In QGIS: **Plugins → Manage and Install Plugins → Install from ZIP** → pick that zip
3. **LessonScribe** then appears in the **Plugins** menu and on the toolbar; click it to open the
   dock panel on the right

For development you can copy the whole `lesson_scribe/` folder into the profile path below and
restart QGIS (with **Plugin Reloader** installed, no restart is needed):

```
Windows: C:\Users\<you>\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\
macOS:   ~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/
Linux:   ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/
```

## Use

1. Click **Start recording**
2. Work in QGIS as usual: load data, run algorithms from the Processing Toolbox
3. Where an explanation is needed, click **Insert note** and type one sentence
4. Click **Export handout** and save as HTML

The save dialog's file type decides the format: pick `*.html` for the handout, `*.json` for the raw
session data (useful for post-processing or statistics).

### I clicked Stop by accident

The button turns into **Resume recording**. Clicking it offers three paths: `Resume` (keep the
steps already recorded and continue), `Start over` (clear and begin again), `Cancel`. A session
that has already been exported is the only one that will not ask again. Cancelling the save dialog
during export does not stop the recording either.

## Bilingual interface and handouts

There is a small button in the top-right corner of the panel: it reads `EN` in the Chinese
interface and `中` in the English one. One click re-renders the whole panel.

- Titles, buttons, column names, status line, tooltips and every dialog follow the switch
- **Steps already recorded are rebuilt in place**, so the panel never ends up half Chinese and
  half English
- Text you typed yourself with **Insert note** is never translated — those are your words
- The choice is remembered (`QgsSettings`, key `LessonScribe/language`), so the next QGIS session
  opens in the same language

The handout language is independent of the interface language: if you export while the interface
is English, the handout is the English edition — `<html lang="en">`, English column headings,
English algorithm names, English parameter explanations, and even the pitfall notes in English.

| What | Coverage |
|---|---|
| Panel strings | complete (about 90 keys) |
| Fixed handout strings | complete (cover / overview / table headers / footer) |
| Teaching notes for 25 common algorithms | every entry in `glossary.py` has `zh` and `en` |
| Parameter notes for 28 parameters | same |
| Algorithm names | English mode uses `ENGLISH_NAMES`; otherwise a Chinese QGIS yields 「缓冲区」 |
| Parameter labels | `raw` recorded under a Chinese QGIS holds Chinese labels, English mode falls back to the official key name `INPUT` |
| Layer names / note text | not translated — that is your own data |

One deliberate trade-off: the switch only affects **display** language. `Step.kind`
(`处理` / `数据` / `标记`) and `Step.state` (`OK` / `错误`) always stay in Chinese in memory and in
the JSON — they are internal identifiers, and translating them would break the `KIND_CLASS`,
`STATE_COLORS` and `Session.summary()` lookups. Only printed text is translated.

## What the handout contains

| Part | Content |
|---|---|
| Cover | title, recording date, duration, project, CRS, QGIS version, step count |
| Overview | step / algorithm / layer / error counts, plus the algorithms used |
| Timeline | one card per step, in order |
| Processing card | what the algorithm does, full parameter table (with the meaning of each parameter), when to use it, usual pitfall, canvas screenshot, reproduction script |
| Failed steps | marked in red, with the first error line from the algorithm log |
| Print | A4 pagination, code blocks and cards never split across pages |

The teaching notes live in `glossary.py`: 25 common tools today (buffer, clip, overlay,
dissolve, slope, zonal statistics, raster clip and others). Adding an entry is a dictionary item.

## What is recorded — read this before the defense

QGIS writes processing history **only from the Processing Toolbox algorithm dialog** (in 3.44,
`processing/gui/AlgorithmDialog.py` calls `QgsGui.historyProviderRegistry().addEntry()`). The
coverage is therefore well defined:

| Action | Recorded | Why |
|---|---|---|
| Algorithms run from the Processing Toolbox | yes | the dialog writes a history entry |
| Layers loaded | yes | `QgsProject.layersAdded` is observed directly |
| Manual notes | yes | written by the plugin itself |
| `processing.run()` in the Python console | **no** | that path writes no history (measured) |
| Batch dialog, Model Designer runs | no | neither goes through the algorithm dialog |

This is a design boundary, not a bug: the normal path for a student lab is the toolbox. Covering
the console would need an extra Python-level interceptor.

## Two implementation trade-offs

**Why polling instead of a signal.** Connecting `QgsHistoryProviderRegistry.entryAdded` crashes
QGIS on several 3.x versions (there are issues in the tracker). The collector therefore uses a
1-second timer with an `entry.id` watermark for incremental reads, and keeps a 15-second query
window — it would rather query again than miss an entry.

**Why screenshots are delayed by 400 ms.** At the instant a processing step is written to history,
the canvas still shows "algorithm running". Grabbing a little later gives the picture drawn by the
result layer. Screenshots are capped at 30, 560 px wide, JPEG quality 72, so a 30-step handout is
about 1 MB and can be sent over a messenger app.

## Security and privacy

The plugin has to pass Bandit and detect-secrets on plugins.qgis.org, so the boundaries are
written down here:

- **No network.** No `requests` / `urllib` / `socket`; no code sends data out.
- **No external processes.** No `subprocess` / `os.system` / `popen`.
- **No dynamic code execution.** No `eval` / `exec` / `compile` / `__import__`.
- **Writes exactly one file.** The `.html` or `.json` path you picked in the export dialog. Nothing
  else is touched and nothing is deleted.
- **Reads only QGIS's own data.** Processing history, layer list, canvas screenshots — all through
  the QGIS API.

The "reproduction code" in the handout is **text for you to read**; the plugin never runs it.

Current status: `bandit` 0 findings (including low severity), `detect-secrets` 0, `flake8`
(`--max-line-length=120`) 0.

## Layout

```
lesson_scribe/
├── metadata.txt    plugin identity: name, version, author, supported range
├── __init__.py     classFactory(iface), the QGIS entry point
├── plugin.py       action registration, dock panel, button state machine, export flow
├── recorder.py     recorder: session, layer watching, event dispatch, canvas snapshots
├── collector.py    collector: 1-second polling of processing history, dedup by entry.id
├── humanize.py     translation layer: algorithm names, parameter names, UUIDs/enums -> plain words + script
├── glossary.py     teaching dictionary: what each algorithm does, when to use it, pitfalls
├── exporter.py     handout rendering: single-file HTML, inline CSS and images
├── session.py      data model: Step / Session, JSON persistence
├── icon.png        64x64, generated by build.py, replaceable
├── README.md       Chinese README
├── README.en.md    this file
└── LICENSE         GPL-2.0
```

## Self-test

Double-click `selftest.bat` in the parent folder: it runs syntax and metadata checks, **95
regression tests** (27 of them bilingual cases) and 22 edge-case tests, and the last line must read
`RESULT: ALL PASS`. Run it after every code change, then click through a few steps by hand.

## Before submitting to plugins.qgis.org

- [x] `LICENSE` holds the full GPL-2.0 text
- [x] `repository` / `tracker` / `homepage` in `metadata.txt` point at the public repo `Aky456/lesson_scribe`
- [x] `email` is a real address and has been verified on the plugin site
- [x] `experimental=False` (with True, users must tick "Show experimental plugins" to find it)
- [ ] Raise `version`; every upload must be a version that has never been published (1.0.3 is
      published, so the next one must be 1.0.5)
- [x] The zip has exactly one top-level folder `lesson_scribe/` (`build.py` verifies this)
- [x] The package is under 25 MB and contains no `__pycache__`, `.git` or binary files

Upload entry: <https://plugins.qgis.org/plugins/add/> supports **Sign in with GitHub**, no OSGeo
account needed. New versions go through
<https://plugins.qgis.org/plugins/lesson_scribe/version/add/>.

⚠️ Run all three scans before uploading — the site's blocking layer is exactly these, and it does
**not** filter low severity, so one hit blocks the whole version:

```bat
bandit -r lesson_scribe -f json --quiet
detect-secrets scan --all-files --exclude-files "metadata\.txt" lesson_scribe
flake8 --max-line-length=120 lesson_scribe
```

## Known limits

- Only algorithms run from the Processing Toolbox are recorded; the console and batch runs are not
- Handout text follows the language at export time, but **layer names and your own note text** stay
  as written and are never translated
- In English mode, algorithm titles and parameter names recorded under a Chinese QGIS fall back to
  key names such as `INPUT`
- An exported handout cannot be edited again (the HTML is the final artifact)

## License

GPL-2.0-or-later, see LICENSE.
