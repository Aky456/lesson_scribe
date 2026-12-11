# LessonScribe（讲义笔）

**中文** · [English](README.en.md)

> **EN —** Turn what you do in QGIS into a lesson handout someone else can follow. The plugin
> records processing algorithms, layers and your own notes in the background, then exports a
> single-file HTML handout where every step carries its full parameter table, a plain-language
> explanation, the usual pitfall, a canvas screenshot and a runnable Python snippet. Interface
> and handout are bilingual (Chinese / English), switched by one button in the panel.
> Full English README: [README.en.md](README.en.md)

把 QGIS 里的操作过程，自动整理成一份别人能照着做的实验讲义。

学生在 QGIS 里正常做实验，插件在后台静默记录；做完点「导出讲义」，得到一个
**单文件 HTML**：每一步都有参数表、一句人话解释、常见坑提示、当时的地图截图，
以及一段能直接粘贴运行、复现这一步的 Python 代码。讲义可直接打印成 A4，不需要网络和图片文件夹。

中文讲义里会在中文名后面夹注 QGIS 英文界面的原文——标题写「缓冲区（Buffer）」，
图层写「矢量图层（Vector）」「栅格图层（Raster）」，参数名下面用小字给出 `Input layer`。
这样对着英文界面做实验的同学也能一一对上，不必先猜 raster 和 vector 哪个是矢量。

## 装它

1. `python build.py` 打包，得到 `lesson_scribe-<版本号>.zip`
2. QGIS 菜单 → **插件 → 管理并安装插件 → 从 ZIP 安装** → 选这个 zip
3. 装完在 **插件** 菜单和工具栏出现 **LessonScribe**，点一下弹出右侧面板

开发时可以直接把 `lesson_scribe/` 整个目录复制到下面这个路径，重启 QGIS 即可（装了
**Plugin Reloader** 的话不用重启）：

```
Windows: C:\Users\<你>\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\
macOS:   ~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/
Linux:   ~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/
```

## 用它

1. 点 **开始录制**
2. 在 QGIS 里正常操作：加载数据、从处理工具箱跑算法
3. 需要解释的地方点 **插入标记**，写一句说明
4. 点 **导出讲义**，保存为 HTML

导出格式由保存对话框的「文件类型」决定：选 `*.html` 得讲义，选 `*.json` 得原始会话数据
（便于二次处理或做统计）。

### 手滑点了「停止」怎么办

按钮会变成 **继续录制**，点它有三条路：`继续录制`（保留已记的步骤接着记）、
`重新开始`（清空重来）、`取消`。只有已经导出过的那一段才不会再来问。
导出时在保存对话框点「取消」也不会停掉录制。

## 中英双语

面板右上角有个小按钮：中文界面下写着 `EN`，英文界面下写着 `中`。点一下整块面板立刻换语言。

- 标题、按钮、列名、状态行、提示语、各类对话框全部跟着变
- **已经录好的步骤也会原地重建**，不会留下半中半英的面板
- 你用「插入标记」自己写的文字不会被翻译，那是你的原话
- 选择会记住（`QgsSettings` 的 `LessonScribe/language`），下次开 QGIS 还是这个语言

讲义语言独立于界面语言：导出那一刻是英文，讲义就是英文版 —— `<html lang="en">`、
英文栏目名、英文算法名、英文参数说明，连「常见坑」也是英文。

| 内容 | 覆盖 |
|---|---|
| 面板界面文案 | 全量（约 90 条 key） |
| 讲义固定文案 | 全量（封面 / 概况 / 表头 / 页脚） |
| 25 个常用算法讲解 | `glossary.py` 每条都有 `zh` / `en` |
| 28 个参数说明 | 同上 |
| 算法名 | 英文模式走 `ENGLISH_NAMES`；否则中文 QGIS 下会输出「缓冲区」 |
| 参数标签 | 中文 QGIS 录制的 `raw` 里存的是中文标签，英文模式回退成官方键名 `INPUT` |
| 图层名 / 标记内容 | 不翻译，那是用户自己的数据 |

一个刻意的取舍：界面上切换的只是**显示**语言。`Step.kind`（`处理`/`数据`/`标记`）和
`Step.state`（`OK`/`错误`）永远以中文存在内存和 JSON 里 —— 它们是程序内部标识，
跟着翻译会让 `KIND_CLASS`、`STATE_COLORS`、`Session.summary()` 这些查表全部失效。
只有打印出来的字才翻译。

## 讲义里有什么

| 部分 | 内容 |
|---|---|
| 封面 | 标题、录制日期、用时、工程、坐标系、QGIS 版本、步骤数 |
| 实验概况 | 步骤数 / 处理工具数 / 加载图层数 / 报错数，以及用到的算法标签 |
| 操作记录 | 时间线形式，每步一个卡片 |
| 处理步骤卡片 | 算法作用、完整参数表（含每个参数的含义）、什么时候用、常见坑、画布截图、复现脚本 |
| 失败的步骤 | 红色标出，并写明算法日志里的第一行错误原因 |
| 打印 | A4 分页，代码块与卡片不被切断 |

算法讲解收录在 `glossary.py`，目前 25 个常用工具（缓冲区、裁剪、叠加、融合、坡度、
分区统计、栅格裁剪等），加新条目只需往字典里加一项。

## 采集范围（重要，答辩会被问）

QGIS 的处理历史**只由「处理工具箱」的算法对话框写入**（3.44 里是 `processing/gui/AlgorithmDialog.py`
调用 `QgsGui.historyProviderRegistry().addEntry()`）。所以覆盖范围是明确的：

| 操作 | 是否记录 | 原因 |
|---|---|---|
| 从处理工具箱跑的算法 | 会 | 对话框写历史条目 |
| 新加载图层 | 会 | 直接监听 `QgsProject.layersAdded` |
| 手动标记 | 会 | 插件自己写入 |
| Python 控制台里的 `processing.run()` | **不会** | 该路径不写历史（已实测） |
| 批处理对话框、建模器运行 | 不会 | 未走算法对话框 |

这是设计边界，不是 bug：学生做实验的正常路径就是工具箱。要覆盖控制台，需要另加一层
Python 级别的拦截。

## 两个实现上的取舍

**为什么轮询而不是监听信号。** `QgsHistoryProviderRegistry.entryAdded` 在多个 3.x 版本上
连接后会让 QGIS 崩溃（社区有 issue）。所以采集器用 1 秒定时器 + `entry.id` 水位线增量取，
查询窗口开 15 秒，宁可重复查询也不漏条目。

**截图为什么延迟 400 毫秒。** 处理步骤被写入历史的瞬间，画布上还是「算法正在运行」的状态；
延迟一点再抓，得到的才是结果图层画出来的样子。截图上限 30 张、宽 560px、JPEG 质量 72，
一份 30 步的讲义大约 1 MB，能直接发微信。

## 安全与隐私

插件在 plugins.qgis.org 上要过 Bandit 与 detect-secrets 两道自动扫描，这里把边界写清楚：

- **不联网。** 没有 `requests` / `urllib` / `socket`，任何代码都不向外发数据。
- **不起外部进程。** 没有 `subprocess` / `os.system` / `popen`。
- **不动态执行代码。** 没有 `eval` / `exec` / `compile` / `__import__`。
- **只写一个文件。** 就是你在「导出讲义」对话框里亲手选的那个 `.html` 或 `.json` 路径，
  不碰别的位置，也不删任何东西。
- **读的是 QGIS 自己的数据。** 处理历史、图层列表、画布截图，全部通过 QGIS API 取。

讲义里的“复现代码”是**给你看的文本**，插件不会去执行它。

当前状态：`bandit` 0 条发现（含低危），`detect-secrets` 0 条，`flake8`（`--max-line-length=120`）0 条。

## 目录结构

```
lesson_scribe/
├── metadata.txt    插件身份证：名称、版本、作者、兼容范围（QGIS 靠它识别插件）
├── __init__.py     classFactory(iface)，QGIS 加载入口
├── plugin.py       动作注册、停靠面板、按钮状态机、导出流程
├── recorder.py     录制器：会话、图层监听、事件分发、画布截图
├── collector.py    采集器：1 秒轮询处理历史，entry.id 增量去重
├── humanize.py     翻译层：算法名、参数名、UUID/枚举值 -> 人话 + 复现脚本
├── glossary.py     教学词典：每个算法做什么、何时用、常见坑
├── exporter.py     讲义渲染：单文件 HTML，内联 CSS 与图片
├── session.py      数据模型：Step / Session，落盘 JSON
├── icon.png        64×64，由 build.py 生成，可自行替换
├── README.md
└── LICENSE         GPL-2.0
```

## 自检

双击上一级目录里的 `selftest.bat`：依次跑语法与元数据检查、**95 项回归测试**（其中 27 项是
双语用例）、22 项边界测试，最后一行打印 `RESULT: ALL PASS` 才算过。改完代码先跑它，再手工点几步。

## 投稿到 plugins.qgis.org 之前

- [x] `LICENSE` 已是完整 GPL-2.0 文本
- [x] `metadata.txt` 里 `repository` / `tracker` / `homepage` 指向公开仓库 `Aky456/lesson_scribe`
- [x] `email` 已填真实邮箱并在插件站完成验证
- [x] `experimental=False`（设为 True 时用户必须在插件管理器里勾「显示实验性插件」才能搜到，容易漏）
- [ ] 提升 `version`，每次上传必须是没发布过的新版本号（**已发布 1.0.4，下一个必须是 1.0.5**）
- [x] 确认 zip 里只有一个顶层目录 `lesson_scribe/`（`build.py` 已自动校验）
- [x] 包体小于 25 MB，且不含 `__pycache__`、`.git`、二进制文件

投稿入口：<https://plugins.qgis.org/plugins/add/>，已支持 **Sign in with GitHub** 登录，不需要 OSGeo 账号。
发新版本走 <https://plugins.qgis.org/plugins/lesson_scribe/version/add/>。

⚠️ 上传前先跑一遍三项扫描，官网的阻断层就是它们，而且**不过滤低危**，命中一条就整版 Blocked：

```bat
bandit -r lesson_scribe -f json --quiet
detect-secrets scan --all-files --exclude-files "metadata\.txt" lesson_scribe
flake8 --max-line-length=120 lesson_scribe
```

## 已知边界

- 只记录处理工具箱跑的算法，控制台与批处理不记录（见上表）
- 讲义文案跟随导出时的语言；但**图层名、你自己写的标记文字**保持原样，不会被翻译
- 英文模式下，QGIS 内置的算法标题与参数名若在中文 QGIS 中录制，会回退成键名（如 `INPUT`）
- 不支持再次编辑已导出的讲义（HTML 是最终产物）

## 许可

GPL-2.0-or-later，见 LICENSE。
