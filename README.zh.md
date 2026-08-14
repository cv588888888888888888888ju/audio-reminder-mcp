# audio-reminder-mcp

> 🤖 AI-assisted · 大学生学习项目

**audio-reminder-mcp — MCP server that lets AI agents alert you through your Windows speakers（让 AI agent 通过你的 Windows 扬声器提醒你）。**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

一个 [MCP](https://modelcontextprotocol.io) 服务器（stdio 传输），让 AI agent 直接控制你的 Windows 扬声器来**提醒你**——系统提示音、任意 `.wav` 文件、或通过 TTS 语音喊话。纯 Python 标准库实现，**零第三方依赖**。

## 为什么做这个

市面上的 TTS 类 MCP 服务器几乎都只做"生成音频文件"，没有人把 **Windows 本机系统音响 + wav 播放 + 提醒场景** 组合起来。本服务器填补了这个空位：agent 需要你注意时，直接让你的扬声器响起来。

## 功能特性

- 🔊 **5 种 Windows 系统提示音**（`winsound.MessageBeep`）——零依赖，离线可用。
- 🎵 **播放任意 `.wav` 文件**。
- 🗣️ **TTS 语音喊话** —— 中文/英文，SiliconFlow CosyVoice2（OpenAI 兼容 API），下载为临时 wav 后立即播放。
- ⏹️ **停止**当前正在播放的声音。
- 🔑 TTS API key **只**从环境变量 `SILICONFLOW_API_KEY` 读取——源码零硬编码。
- 📡 JSON-RPC 2.0 over stdio，LSP 风格 `Content-Length` 帧——兼容任意 MCP 客户端。

## 工具清单

| 工具 | 参数 | 说明 |
|---|---|---|
| `play_system_sound` | `kind`: `exclamation` / `asterisk` / `hand` / `question` / `beep` | 播放 Windows 内置系统提示音（`winsound.MessageBeep`）。 |
| `play_wav` | `file_path` | 播放磁盘上的任意 `.wav` 文件（`winsound.SND_FILENAME`）。 |
| `tts_speak` | `text`, `voice?`, `speed?` | SiliconFlow `/v1/audio/speech` 合成语音 → 临时 wav → 立即播放。 |
| `stop_sound` | — | 停止当前播放的声音。 |

### TTS 细节

- 接口：`https://api.siliconflow.cn/v1/audio/speech`（OpenAI 兼容）
- 模型：`FunAudioLLM/CosyVoice2-0.5B`
- 默认音色：`FunAudioLLM/CosyVoice2-0.5B:alex`
- `speed` 取值范围 `0.5` – `2.0`（默认 `1.0`）

## 环境要求

- Windows（使用 `winsound`，标准库自带）
- Python 3.8+（仅用标准库）
- TTS API key（SiliconFlow）——**仅** `tts_speak` 工具需要；其余工具无需 key 即可使用

## 安装

```bash
git clone https://github.com/cv588888888888888888888ju/audio-reminder-mcp.git
cd audio-reminder-mcp
```

无需 `pip install`。服务器就是单文件：`audio_mcp_server.py`。

快速自检：

```bash
python test_audio_mcp.py
```

未设置 `SILICONFLOW_API_KEY` 时 TTS 用例自动 SKIP；其余检查必须全部通过。

## 配置

TTS API key 在服务器启动时从环境变量 `SILICONFLOW_API_KEY` 读取，**绝不**写入源码或配置文件。

```bash
export SILICONFLOW_API_KEY=your_key_here   # Windows PowerShell: $env:SILICONFLOW_API_KEY="your_key_here"
```

在 <https://cloud.siliconflow.cn> 申请 TTS API key。除 `tts_speak` 外的所有工具都无需 key。

## 使用

### Hermes Desktop

```bash
hermes mcp add audio-mcp --command python --args -u <path>/audio_mcp_server.py --env SILICONFLOW_API_KEY=<key>
```

> **注意**：某些 CLI 中 `--env` 会被 `argparse` 拦截而到不了 MCP 服务器。若 `tts_speak` 报缺 key，请把 `SILICONFLOW_API_KEY` 设为普通系统环境变量后再启动客户端（见[配置](#配置)）。

### 通用 MCP 客户端（Claude Desktop / Cursor / 任意 MCP host）

在 MCP 客户端的 `config.json`（Claude Desktop）或等效设置文件中加入：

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

### 通信协议

JSON-RPC 2.0 over stdio，LSP 风格 `Content-Length` 帧。示例帧：

```
Content-Length: 112

{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"play_system_sound","arguments":{"kind":"exclamation"}}}
```

也可以手动测试：

```bash
printf 'Content-Length: 112\r\n\r\n{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"play_system_sound","arguments":{"kind":"exclamation"}}}' | python -u audio_mcp_server.py
```

## 已接入客户端

服务器已在以下客户端实测验证：

1. **Hermes Desktop**（`hermes mcp add` —— stdio 拉起 + 环境变量注入）
2. **通用 MCP host**（任何支持 stdio 服务器 + config 中 `env` 的客户端，如 Claude Desktop、Cursor）

## 项目状态

大学生学习项目，持续维护中。已在 Windows 上验收通过（6/6）。欢迎提 issue 和 PR。

## 许可证

[MIT](LICENSE) © `your-github-username`
