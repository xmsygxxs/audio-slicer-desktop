# Audio Slicer 学习与改造项目交接文档

> 本文写给一个完全没有历史上下文的新会话。请先完整阅读，再继续操作。不要从头重复环境搭建或前三阶段讲解。

## 1. 我们正在做什么

用户是数据科学背景、Python 入门水平的编程新手，正在通过阅读和改造开源项目 [flutydeer/audio-slicer](https://github.com/flutydeer/audio-slicer) 学习：

- 阅读陌生 Python 项目的结构；
- 理解 RMS 静音检测算法；
- 追踪 PySide6 GUI 的完整调用链；
- 修改真实功能；
- 使用 Git 分支和提交管理修改；
- 学习测试和 Debug；
- 最终整理成简历和面试素材。

用户希望保持高效节奏：每个阶段一次讲透，只在阶段末尾暂停，不要每讲两句就要求复述。术语仍需先用大白话解释。架构、数据流和算法应使用 ASCII 图。阶段 1～3 只读代码；阶段 4 以后允许修改。用户后期多次明确要求“你直接修改然后给我看 diff”，因此新会话应尊重当次明确授权，但每次修改前仍要说明改什么、为什么、涉及哪些文件，并且不能跳过测试。

总体学习阶段：

```text
阶段 1：环境与运行                 已完成
阶段 2：RMS 算法                  已完成
阶段 3：三层架构与调用链           已完成
阶段 4：小功能改动与 Git           已完成
阶段 5：求职向功能开发             进行中（A 已完成，B/C 待做）
阶段 6：Debug 训练                 未开始
阶段 7：总结、简历和面试输出        未开始
```

## 2. 本地环境与项目位置

项目绝对路径：

```text
E:\codex-project\findjob\audio-slicer
```

用户环境：

```text
操作系统：Windows
Python：3.12.8
Git：2.53.0.windows.2
uv：0.12.1
PowerShell：Windows PowerShell
```

虚拟环境：

```text
E:\codex-project\findjob\audio-slicer\.venv
```

安装和运行命令：

```powershell
cd E:\codex-project\findjob\audio-slicer
uv pip install -r requirements.txt
uv run python slicer-gui.py
```

全量测试命令必须使用：

```powershell
uv run --with pytest python -m pytest -q
```

不要改成直接调用 `pytest`，原因见“踩坑清单”。

测试音频位置：

```text
D:\Users\17533\Downloads\Tonsil.wav
D:\Users\17533\Downloads\Tonsil_0.wav
D:\Users\17533\Downloads\Tonsil_1.wav
D:\Users\17533\Downloads\Tonsil_2.wav
```

原音频来自 Wikimedia Commons 的 CC0 文件 `Tonsil.wav`。默认参数下，原文件成功生成 3 个切片。

## 3. 当前 Git 状态

当前分支：

```text
release/v1.5-usability-diagnostics
```

当前功能提交：

```text
36b1c72 feat: export privacy-safe diagnostic reports
```

创建本文之前，工作区是干净的。本文创建后应作为单独文档提交。

本地分支：

```text
main
feature/usability-improvements
release/v1.5-usability-diagnostics   ← 当前
```

最近提交：

```text
36b1c72 feat: export privacy-safe diagnostic reports
0843507 docs: add stage 4 learning notes
4eafc8a feat: add bilingual interface and usability polish
76d89fb feat: support dropping audio folders
9810399 feat: improve about dialog
f758175 docs: add learning notes for stages 1-3
1bcef5b Update readme
```

当前版本分支是 A 方案完成后的稳定基线。尚未推送到用户 GitHub，也没有创建 tag 或 Pull Request。未经用户明确授权，不要擅自推送、开 PR 或发布版本。

## 4. 项目原始架构

```text
slicer-gui.py
    程序入口
        ↓
gui/mainwindow.py
    UI、事件、工作线程、进度与弹窗
        ↓
gui/slicing_tasks.py
    参数解析、文件读取、任务编排、流式写出
        ↓
slicer2.py
    RMS、静音识别、切片范围算法
```

用户已经学过并理解以下调用链：

```text
点击 Start
→ MainWindow._q_start()
→ WorkThread.run()
→ run_slicing_task()
→ analyze_slicing_task()
→ build_rms_list_from_file()
→ Slicer.slice_ranges_from_rms()
→ write_slice_range()
→ oneFinished / finished 信号
→ GUI 更新进度和完成弹窗
```

重要事实：

- `slice_ranges()` 接收已经读入内存的数组，本身不读取硬盘文件；
- GUI 实际使用流式路线；
- `build_rms_list_from_file()` 位于 `gui/slicing_tasks.py`，不在 `slicer2.py`；
- `soundfile` 读取二维数组的形状是 `(采样帧, 声道)`；`slicer2.py` 直接数组路线通常按 `(声道, 采样点)` 处理；
- 当前进度条按“完成文件数”更新，不表示单个文件内部字节进度。

## 5. 已完成的学习文档

项目根目录已有：

```text
阶段1-环境与运行.md
阶段2-RMS静音检测算法.md
阶段3-三层架构与调用链.md
阶段4-小功能改动与Git工作流.md
```

前三份在提交 `f758175` 中；阶段 4 文档在提交 `0843507` 中。

阶段 5 完成 B 和 C 后，需要新增一份完整的阶段 5 文档，不要现在只为 A 单独生成最终版。最终文档应包含 A/B/C 的需求、架构、实现、测试、隐私/性能权衡和简历价值。

## 6. 阶段 4 已完成的功能

### 6.1 About 信息优化

文件：`gui/mainwindow.py`

About 现在显示版本、功能简介、技术栈和版权。曾经加入一个孤立的 GitHub 纯文本 URL，用户认为“意义不明”，已删除。以后如果重新加入项目链接，应做成用途清晰且真正可点击的“查看源代码”入口，不要再次放一个无法操作的裸 URL。

### 6.2 拖拽文件夹

文件：

```text
gui/mainwindow.py
tests/test_mainwindow.py
```

新增辅助方法：

```python
_add_audio_path()
_is_supported_audio_file()
_iter_audio_paths()
```

行为：

- 支持拖入单个音频；
- 支持拖入文件夹；
- 使用 `os.walk()` 递归查找嵌套目录；
- 扩展名大小写不敏感；
- 非音频文件被忽略；
- 目录和文件排序后添加，结果稳定；
- 使用 `yield` 逐个产生音频路径。

相关测试使用临时目录验证 WAV、FLAC、TXT 和嵌套目录。

### 6.3 双语界面与易用性优化

文件：

```text
gui/ui_mainwindow.ui
gui/Ui_MainWindow.py
gui/mainwindow.py
tests/test_mainwindow.py
```

功能：

- 顶部加入 `English / 中文` 下拉框；
- `UI_TEXT` 保存中英文文本；
- 静态标签和主要运行时弹窗跟随语言；
- 参数输入框有通俗工具提示；
- 输出目录有占位提示；
- Start 按钮更突出；
- 窗口尺寸、边距和布局间距得到优化；
- 保留原有 qdarktheme 自动深浅主题。

注意：生成文件 `gui/Ui_MainWindow.py` 不能手工作为界面结构的唯一来源。正确流程是：

```text
修改 gui/ui_mainwindow.ui
→ 运行 .\.venv\Scripts\pyside6-uic.exe
→ 生成 gui/Ui_MainWindow.py
```

命令：

```powershell
.\.venv\Scripts\pyside6-uic.exe .\gui\ui_mainwindow.ui -o .\gui\Ui_MainWindow.py
```

## 7. 阶段 5 已完成：A 方案——导出诊断报告

目标岗位方向是海外技术支持 / Support Engineer，因此 A 方案实现了隐私安全的诊断报告导出。

新增或修改文件：

```text
gui/diagnostics.py
gui/mainwindow.py
gui/ui_mainwindow.ui
gui/Ui_MainWindow.py
tests/test_diagnostics.py
tests/test_mainwindow.py
```

界面底部加入双语按钮：

```text
Export Diagnostics
导出诊断报告
```

报告包含：

```text
[Environment]
应用版本
Windows 版本
Python 版本
PySide6 / NumPy / SoundFile 版本

[Capabilities]
支持的音频格式

[Current Settings]
五个切片参数
输出格式

[Latest Results]
处理数、成功数、失败数
文件短名称、输出数量、错误信息
```

核心函数：

```python
gui.diagnostics.build_diagnostic_report()
```

架构：

```text
mainwindow.py
    收集界面状态并处理文件保存
          ↓
diagnostics.py
    生成与 GUI 无关的纯文本报告
```

隐私策略：

- 报告只显示音频短文件名；
- 输入路径、输出路径和用户主目录会替换为 `<redacted-path>`；
- 不读取或附加音频内容；
- 不收集用户名、IP 或硬件序列号；
- 不自动上传，保存位置由用户选择。

测试：

- 报告包含环境、参数和结果；
- 支持格式去重排序；
- 成功/失败统计；
- 无任务状态；
- 错误消息中的输入/输出路径脱敏；
- GUI 保存流程确实写出 UTF-8 文本；
- GUI 保存测试确认完整路径未泄露。

最后一次全量测试：

```text
18 passed in 1.07s
```

当前尚未由用户完成真实 GUI 的“点击按钮 → 保存文本 → 人眼查看报告”烟雾测试。自动化 GUI 测试已经覆盖写出流程，但新会话开始 B 前，建议先做一次 2 分钟手动验证：

```powershell
uv run python slicer-gui.py
```

然后点击“导出诊断报告”，保存并检查文本中没有 `D:\Users\17533\...` 等绝对音频路径。

## 8. 当前是否卡住

当前没有技术阻塞，工作区和测试均正常。

唯一未做的是：

1. A 方案的最终真实 GUI 烟雾测试；
2. B 方案开发；
3. C 方案开发；
4. 阶段 5 总文档；
5. Debug 训练和最终面试输出。

## 9. 明天计划：B 方案——游戏音频参数预设

不要直接在当前 release 分支上开发。先从稳定版本创建功能分支：

```powershell
cd E:\codex-project\findjob\audio-slicer
git switch release/v1.5-usability-diagnostics
git status --short
git switch -c feature/game-audio-presets
```

如果 `git status --short` 有意外输出，先检查，不要覆盖或丢弃用户修改。

预期功能：在 Settings 区域增加 Preset 下拉框，例如：

```text
Default
Game Dialogue
Voice Dataset
Short Sound Effects
```

建议先与用户确认每个预设的参数和用途，再写代码。不要凭空声称某组参数适合所有游戏音频；需要将它们标记为“起点”，用户仍可手动调整。

推荐实现思路：

```text
ui_mainwindow.ui
    增加 Preset 标签与 QComboBox
        ↓
mainwindow.py
    PRESET_VALUES 保存预设参数
    下拉框变化时填入五个参数框
    用户仍可手动修改
        ↓
UI_TEXT
    增加中英文预设标签与工具提示
        ↓
tests/test_mainwindow.py
    验证预设切换、参数填入、语言切换和手动可编辑
```

建议测试：

- 默认预设保持现有默认值；
- 切换 Game Dialogue 后五个参数正确；
- 切换回 Default 能恢复；
- 中英文切换不改变数值；
- 用户手动编辑参数不会立刻被无故覆盖；
- 全量测试继续通过。

B 完成后单独提交，例如：

```text
feat: add game audio slicing presets
```

完成后创建新的稳定版本分支（名称可与用户确认，例如 `release/v1.6-game-audio-presets`），不要移动或覆盖 `release/v1.5-usability-diagnostics`。

## 10. 后天计划：C 方案——波形与切点预览

C 是明显更大的功能。不要承诺 40 分钟完成，也不要直接把整个音频加载进内存。

开始前先确认技术方案：

### 方案 1：PySide6 原生绘制

- 不增加第三方依赖；
- 使用自定义 QWidget / QPainter 绘制降采样后的波形；
- 与现有 Qt 集成自然；
- 代码量较多。

### 方案 2：使用绘图库

- 例如 pyqtgraph；
- 交互和缩放更快实现；
- 会增加项目依赖和打包复杂度。

对当前学习项目，优先考虑 PySide6 原生简化预览，但必须先讨论范围。最小可行版本建议：

```text
选择单个音频
→ 分块读取并做峰值降采样
→ 显示简化波形
→ 使用现有算法得到切片范围
→ 在波形上画竖线表示切点
```

性能底线：

- 不将超长音频完整载入内存；
- 波形显示使用固定数量的显示点；
- 分析不能阻塞 GUI 主线程；
- 复用现有流式读取和算法结果；
- 先做只读预览，不一开始就做拖动切点编辑。

C 应从完成 B 后的稳定版本创建独立分支，例如：

```text
feature/waveform-preview
```

## 11. B/C 完成后的文档计划

完成 B 和 C 后新增：

```text
阶段5-求职向功能开发.md
```

应包含：

- A/B/C 的需求和用户价值；
- 为什么这些功能分别匹配技术支持和游戏方向；
- 涉及的文件与层次职责；
- 诊断报告隐私设计；
- 预设参数的设计依据和限制；
- 波形降采样、流式读取和线程设计；
- 自动化测试与手动测试；
- 每个功能的 Git 提交；
- 可用于简历的 STAR 描述草稿；
- 面试可能追问的问题。

然后继续：

```text
阶段 6：独立练习或专用 Debug 分支中制造 Bug
阶段 7：200～300 字技术总结、3 分钟面试讲法、portfolio 定位
```

## 12. 绝对不要再踩的坑

### 12.1 不要从头重新搭环境

项目已经克隆、依赖已经安装、GUI 已经运行成功。新会话直接从当前分支和下一步计划继续。

### 12.2 不要在 `C:\WINDOWS\system32` 工作

用户最开始从 System32 打开 PowerShell。项目命令必须先进入：

```powershell
cd E:\codex-project\findjob\audio-slicer
```

### 12.3 GUI 运行时 PowerShell 看似“卡死”并不是真的卡死

执行：

```powershell
uv run python slicer-gui.py
```

后，PowerShell 会等待 GUI 退出。关闭 Audio Slicer 窗口后提示符会恢复；必要时按一次 `Ctrl+C`。不要误判为系统崩溃，也不要强制杀掉无关进程。

### 12.4 测试必须使用 `python -m pytest`

下面这条曾失败：

```powershell
uv run --with pytest pytest tests/test_mainwindow.py -q
```

报错：

```text
ModuleNotFoundError: No module named 'gui'
```

正确写法：

```powershell
uv run --with pytest python -m pytest -q
```

以模块方式启动后，项目根目录能够正确加入模块搜索路径。

### 12.5 Codex 后台终端可能找不到刚安装的 uv

用户新开的 PowerShell 能识别 `uv`，但某些后台终端继承了旧 PATH，出现过：

```text
uv : The term 'uv' is not recognized
```

这不代表 uv 未安装。可以让用户在新 PowerShell 中执行，或从以下候选位置寻找 uv：

```text
C:\Users\17533\AppData\Local\Microsoft\WinGet\Links\uv.exe
C:\Users\17533\.local\bin\uv.exe
```

### 12.6 不要手工只改 `Ui_MainWindow.py`

该文件是生成文件。修改界面结构时，必须改 `gui/ui_mainwindow.ui`，然后运行 `pyside6-uic` 重新生成。否则下次生成会覆盖修改。

### 12.7 先初始化对象状态，再调用使用状态的方法

双语功能开发时，曾一度在 `self.processing` 初始化前调用 `_apply_language()`，而 `_apply_language()` 会读取 `self.processing`。已经修正为：先初始化状态变量，再应用语言。以后新增初始化逻辑要注意调用顺序。

### 12.8 不要跳过 `git add`

用户曾直接执行 `git commit`，得到：

```text
no changes added to commit
```

正确流程：

```powershell
git add -- 文件
git diff --cached --stat
git commit -m "..."
```

如果 `git diff --cached --stat` 没有输出，说明暂存区是空的。

### 12.9 中文文件名显示成数字转义不是文件损坏

`git status --short` 曾将中文 Markdown 文件名显示为 `\351\230...`。这是 Git 的 `quotePath` 转义，不是乱码或损坏。不要重命名或重新创建文件。

### 12.10 `LF will be replaced by CRLF` 是提示，不是失败

Windows 上 Git 多次显示换行转换警告。现有提交和测试均正常。不要因为这条 warning 重写整个文件或进行大规模换行格式修改。

### 12.11 uv 的 hardlink warning 不是安装失败

安装依赖时出现：

```text
Failed to hardlink files; falling back to full copy
```

最终已经 `Installed 10 packages`，只是从硬链接退回普通复制，不需要重新安装。

### 12.12 不要泄露诊断报告中的绝对路径

任何新增诊断字段、错误信息或输出路径都要经过隐私检查。特别注意异常文本可能包含完整路径。新增字段后必须扩展 `tests/test_diagnostics.py`，验证 `C:\Users\...` 等路径不进入报告。

### 12.13 不要破坏流式处理

项目已针对大文件做流式 RMS 和流式写出。B 不应影响这一点；C 更不能为了画波形而一次加载完整文件。波形必须降采样或分块聚合。

### 12.14 不要重复加入任务列表代码

添加音频的统一入口已经是 `_add_audio_path()`。后续任何新入口都应复用它，不要再次复制 `QListWidgetItem` 创建逻辑。

### 12.15 不要把用户没要求的外部操作当作默认动作

当前没有推送、PR、发布或远程写入授权。可以本地建分支、改代码、测试和提交；推送 GitHub、开 PR、打远程 release 前必须明确询问。

### 12.16 不要每两句话就停下来确认

用户已修改导师节奏，要求每个阶段一次讲透，只在阶段末尾暂停。只有真正会改变功能方向或涉及重要取舍时再提问。

## 13. 新会话建议的第一条回复

可以直接这样开始：

```text
我已读取 HANDOFF.md。当前基线是 release/v1.5-usability-diagnostics，
A 方案诊断报告已完成并通过 18 项测试。今天继续 B：游戏音频参数预设。
我会先做一次 A 的 GUI 烟雾测试，然后从稳定基线创建
feature/game-audio-presets，确认预设参数后开始实现。
```

不要再次询问用户操作系统、Python 版本、Git、uv、项目路径或前三阶段是否完成，这些都已经确认。

