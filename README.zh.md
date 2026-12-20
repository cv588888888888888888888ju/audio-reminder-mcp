# audio-reminder-mcp

> 🔊 让 AI agent 通过你的 Windows 扬声器提醒你 —— 系统提示音、`.wav` 播放、TTS 语音喊话。

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE) [![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/) ![Platform](https://img.shields.io/badge/Platform-Windows-0078D6)

一个 [MCP](https://modelcontextprotocol.io) 服务器（stdio 传输），让 AI agent 直接控制你的 Windows 扬声器。当 agent 需要你注意时，它可以播放系统提示音、播放任意 `.wav` 文件，或者通过 TTS **直接语音喊话**。

纯 Python 标准库实现 —— **零第三方依赖**，无需 `pip install`。

## ✨ 功能特性

| | 功能 | 说明 |
|---|---|---|
| 🔊 | **系统提示音** | 5 种 Windows 内置提示音（`winsound.MessageBeep`）——离线可用，零依赖 |
| 🎵 | **`.wav` 播放** | 播放磁盘上任意 `.wav` 文件，带自动降级（MCI → PowerShell → winsound） |
| 🗣️ | **TTS 语音喊话** | 中文/英文文本转语音，通过 SiliconFlow CosyVoice2（OpenAI 兼容 API）合成并立即播放 |
| ⏹️ | **停止播放** | 立即停止当前正在播放的声音 |
| 🔌 | **兼容任意 MCP 客户端** | JSON-RPC 2.0 over stdio，LSP 风格 `Content-Length` 帧 |

## 🛠️ 工具清单

| 工具 | 参数 | 说明 |
|---|---|---|
| `play_system_sound` | `kind`: `exclamation` / `asterisk` / `hand` / `question` / `beep` | 播放 Windows 内置系统提示音 |
| `play_wav` | `file_path` | 播放磁盘上的任意 `.wav` 文件 |
| `tts_speak` | `text`, `voice?`, `speed?` | 合成语音 → 临时 wav → 立即播放 |
| `stop_sound` | — | 停止当前播放的声音 |

> 💡 **典型场景**：让 agent 在任务完成时调用 `tts_speak`，比如 *"构建完成了，快来看一下"* —— 扬声器直接念给你听。

## 📦 环境要求

- **Windows**（使用 `winsound`，标准库自带）
- **Python 3.8+**（仅用标准库）
- **TTS API key**（SiliconFlow）——**仅** `tts_speak` 工具需要；其余工具无需 key

## 🚀 安装

```bash
git clone https://github.com/cv588888888888888888888ju/audio-reminder-mcp.git
cd audio-reminder-mcp
```

无需 `pip install` —— 服务器就是单文件：`audio_mcp_server.py`。

快速自检：

```bash
python test_audio_mcp.py
```

未设置 API key 时 TTS 用例自动 SKIP；其余检查必须全部通过。

## 🔑 配置（仅 TTS 需要）

将 SiliconFlow API key 设置为环境变量。**绝不**在源码中硬编码密钥。

```powershell
# Windows PowerShell
$env:SILICONFLOW_API_KEY="sk-xxxxxxxxxxxxxxxx"
```

```bash
# Linux / macOS（如果你在其它平台运行）
export SILICONFLOW_API_KEY=sk-xxxxxxxxxxxxxxxx
```

在 <https://cloud.siliconflow.cn> 免费申请 API key。除 `tts_speak` 外的所有工具都无需 key。

## 🖥️ 使用方法

### Hermes Desktop

```bash
hermes mcp add audio-mcp --command python --args -u C:/path/to/audio-reminder-mcp/audio_mcp_server.py
```

### 任意 MCP 客户端（Claude Desktop / Cursor / 等）

在 MCP 客户端的 `config.json`（或等效设置文件）中加入：

```json
{
  "mcpServers": {
    "audio-mcp": {
      "command": "python",
      "args": ["-u", "C:/path/to/audio-reminder-mcp/audio_mcp_server.py"],
      "env": {
        "SILICONFLOW_API_KEY": "${SILICONFLOW_API_KEY}"
      }
    }
  }
}
```

`${SILICONFLOW_API_KEY}` 会在客户端启动时从你的环境变量解析。

### 手动协议测试

JSON-RPC 2.0 over stdio，LSP 风格 `Content-Length` 帧：

```bash
printf 'Content-Length: 112\r\n\r\n{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"play_system_sound","arguments":{"kind":"exclamation"}}}' | python -u audio_mcp_server.py
```

## ✅ 已实测客户端

1. **Hermes Desktop**（`hermes mcp add` —— stdio 拉起 + 环境变量注入）
2. **通用 MCP host**（任何支持 stdio 服务器 + config 中 `env` 的客户端，如 Claude Desktop、Cursor）

## 📄 许可证

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) © [cv588888888888888888888ju](https://github.com/cv588888888888888888888ju)
