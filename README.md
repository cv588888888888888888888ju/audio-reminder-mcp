# audio-reminder-mcp

> 🔊 Let AI agents ping your Windows speakers — system sounds, `.wav` files, or spoken TTS reminders.

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE) [![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/) ![Platform](https://img.shields.io/badge/Platform-Windows-0078D6)

An [MCP](https://modelcontextprotocol.io) server (stdio transport) that gives AI agents direct control over your Windows speakers. When an agent needs your attention, it can play a system alert sound, play any `.wav` file, or **speak a message out loud** via TTS.

Pure Python standard library — **zero third-party dependencies**, no `pip install`.

## ✨ Features

| | Feature | Description |
|---|---|---|
| 🔊 | **System sounds** | 5 built-in Windows alert sounds via `winsound.MessageBeep` — works offline, zero dependencies |
| 🎵 | **`.wav` playback** | Play any `.wav` file from disk with automatic fallback (MCI → PowerShell → winsound) |
| 🗣️ | **TTS speak-out** | Speak Chinese / English text aloud via SiliconFlow CosyVoice2 (OpenAI-compatible API) |
| ⏹️ | **Stop playback** | Immediately stop any currently playing sound |
| 🔌 | **Any MCP client** | JSON-RPC 2.0 over stdio with LSP-style `Content-Length` framing |

## 🛠️ Tools

| Tool | Parameters | Description |
|---|---|---|
| `play_system_sound` | `kind`: `exclamation` / `asterisk` / `hand` / `question` / `beep` | Play a Windows built-in system sound |
| `play_wav` | `file_path` | Play any `.wav` file from disk |
| `tts_speak` | `text`, `voice?`, `speed?` | Synthesize speech → temp `.wav` → play immediately |
| `stop_sound` | — | Stop the currently playing sound |

> 💡 **Reminder scenario**: have your agent call `tts_speak` with something like *"The build finished, come check it out"* — the speaker speaks it to you.

## 📦 Requirements

- **Windows** (uses `winsound`, part of the standard library)
- **Python 3.8+** (standard library only)
- **TTS API key** (SiliconFlow) — *only* needed for `tts_speak`; all other tools work without it

## 🚀 Installation

```bash
git clone https://github.com/cv588888888888888888888ju/audio-reminder-mcp.git
cd audio-reminder-mcp
```

No `pip install` needed — the server is a single file: `audio_mcp_server.py`.

Quick sanity check:

```bash
python test_audio_mcp.py
```

The TTS test case is auto-skipped when no API key is set; all other checks must pass.

## 🔑 Configuration (TTS only)

Set a SiliconFlow API key as an environment variable. **Never** hardcode keys in source code.

```bash
# Windows PowerShell
$env:SILICONFLOW_API_KEY="sk-xxxxxxxxxxxxxxxx"
```

```bash
# Linux / macOS (if you run the server elsewhere)
export SILICONFLOW_API_KEY=sk-xxxxxxxxxxxxxxxx
```

Get a free API key at <https://cloud.siliconflow.cn>. All tools except `tts_speak` work without a key.

## 🖥️ Usage

### Hermes Desktop

```bash
hermes mcp add audio-mcp --command python --args -u C:/path/to/audio-reminder-mcp/audio_mcp_server.py
```

### Any MCP client (Claude Desktop / Cursor / etc.)

Add to your MCP client's `config.json` (or equivalent settings file):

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

`${SILICONFLOW_API_KEY}` is resolved from your environment at client launch.

### Manual wire-protocol test

JSON-RPC 2.0 over stdio, LSP-style `Content-Length` framing:

```bash
printf 'Content-Length: 112\r\n\r\n{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"play_system_sound","arguments":{"kind":"exclamation"}}}' | python -u audio_mcp_server.py
```

## ✅ Verified clients

1. **Hermes Desktop** (`hermes mcp add` — stdio spawn with environment variables)
2. **Generic MCP hosts** (any client supporting stdio servers + `env` in config)

## 📄 License

[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) © [cv588888888888888888888ju](https://github.com/cv588888888888888888888ju)
