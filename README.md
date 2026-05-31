# Batch TTS — 批量语音合成工具

基于 [Microsoft Edge TTS](https://github.com/rany2/edge-tts) 与 [Gradio](https://www.gradio.app/) 构建的批量文字转语音 Web 应用，支持单条合成与 Excel 批量导入，提供 400+ 多语言音色选择。

![界面截图](img/screen.png)

---

## 功能特性

- **单条合成**：输入文本、选择音色、指定输出路径，一键生成 MP3 并在页面内即时试听。
- **Excel 批量导入**：导入包含 `Text / Voice / Output Path` 三列的 `.xlsx` 文件，批量提交合成任务。
- **批量生成**：支持"跳过已有文件"与"覆盖已有文件"两种模式，逐行输出合成日志。
- **行内编辑**：点击批量列表中的任意行，可将数据填入上方表单进行修改后回写。
- **Voice 查询**：内置音色浏览页，支持按 ShortName、FriendlyName、Locale、Gender 关键词过滤，方便查找目标音色。

---

## 快速开始

### 环境要求

- Python ≥ 3.12
- [uv](https://github.com/astral-sh/uv)（推荐）或 pip

### 安装依赖

```bash
# 使用 uv（推荐）
uv sync

# 或使用 pip
pip install gradio edge-tts pandas openpyxl
```

### 启动应用

```bash
# 使用 uv（推荐）
uv run main.py

# 或直接使用 Python
python main.py
```

浏览器会自动打开 `http://127.0.0.1:7860`。

---

## Excel 文件格式

批量任务通过 `.xlsx` 文件导入，文件需包含以下三列（列名区分大小写）：

| 列名 | 说明 | 示例 |
|------|------|------|
| `Text` | 需要合成的文本 | `你好，世界！` |
| `Voice` | 音色 ShortName | `zh-CN-XiaoxiaoNeural` |
| `Output Path` | 输出文件路径 | `output/hello.mp3` |

可在 **Voice 查询** 标签页中搜索并复制所需音色的 ShortName。

---

## 项目结构

```
batch_tts/
├── main.py          # 应用入口，Gradio UI 与核心逻辑
├── pyproject.toml   # 项目元数据与依赖
├── output/          # 默认音频输出目录
└── img/
    └── screen.png   # 界面截图
```

---

## 依赖项

| 包 | 用途 |
|----|------|
| [gradio](https://pypi.org/project/gradio/) | Web UI 框架 |
| [edge-tts](https://pypi.org/project/edge-tts/) | Microsoft Edge TTS 接口 |
| [pandas](https://pypi.org/project/pandas/) | Excel 读写与数据处理 |
| [openpyxl](https://pypi.org/project/openpyxl/) | `.xlsx` 文件解析后端 |

---

## License

本项目基于 [MIT License](LICENSE) 开源。
