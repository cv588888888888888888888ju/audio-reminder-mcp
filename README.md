# audio-reminder-mcp

> 🤖 AI-assisted · A college student's learning project

**audio-reminder-mcp — MCP server that lets AI agents alert you through your Windows speakers.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An [MCP](https://modelcontextprotocol.io) server (stdio transport) that gives AI agents direct control over your Windows speakers so they can *remind you* — system alert sounds, any `.wav` file, or spoken messages via TTS. Pure Python standard library, **zero third-party dependencies**.

## Why this exists

Most TTS-related MCP servers only *generate audio files*. None of them combine **Windows local system sounds + `.wav` playback + reminder scenarios** out of the box. This server fills that gap: an agent can ping your speakers whenever it needs your attention.

## Features

- 🔊 **5 Windows system sounds** via `winsound.MessageBeep` — zero dependencies, works offline.
- 🎵 **Play any `.wav` file** from disk.
- 🗣️ **TTS speak-out** — Chinese/English speech via SiliconFlow CosyVoice2 (OpenAI-compatible API), downloaded to a temp `.wav` and played immediately.
- ⏹️ **Stop** any currently playing sound.
- 🔑 TTS API key read **only** from the `SILICONFLOW_API_KEY` environment variable — no hardcoded secrets in source.
- 📡 JSON-RPC 2.0 over stdio with LSP-style `Content-Length` framing — compatible with any MCP client.

## Tools

| Tool | Parameters | Description |
|---|---|---|
| `play_system_sound` | `kind`: `exclamation` / `asterisk` / `hand` / `question` / `beep` | Play a Windows built-in system sound (`winsound.MessageBeep`). |
| `play_wav` | `file_path` | Play any `.wav` file from disk (`winsound.SND_FILENAME`). |
| `tts_speak` | `text`, `voice?`, `speed?` | Synthesize speech via SiliconFlow `/v1/audio/speech` → temp `.wav` → play immediately. |
| `stop_sound` | — | Stop the currently playing sound. |

### TTS details

- Endpoint: `https://api.siliconflow.cn/v1/audio/speech` (OpenAI-compatible)
- Model: `FunAudioLLM/CosyVoice2-0.5B`
- Default voice: `FunAudioLLM/CosyVoice2-0.5B:alex`
- `speed` accepts `0.5` – `2.0` (default `1.0`)

## Requirements

- Windows (uses `winsound`, part of the standard library)
- Python 3.8+ (only standard library modules are used)
- A TTS API key (SiliconFlow) — **only** needed for the `tts_speak` tool; all other tools work without it

## Installation

```bash
git clone https://github.com/cv588888888888888888888ju/audio-reminder-mcp.git
cd audio-reminder-mcp
```

No `pip install` needed. The server is a single file: `audio_mcp_server.py`.

Quick sanity check:

```bash
python test_audio_mcp.py
```

The TTS test case is auto-skipped when `SILICONFLOW_API_KEY` is not set; all other checks must pass.

## Configuration

The TTS API key is read from the environment variable `SILICONFLOW_API_KEY` at server start. It is **never** stored in source code or config files.

```bash
export SILICONFLOW_API_KEY=your_key_here   # Windows PowerShell: $env:SILICONFLOW_API_KEY="your_key_here"
```

Get a TTS API key at <https://cloud.siliconflow.cn>. All tools except `tts_speak` work without it.

## Usage

### Hermes Desktop

```bash
hermes mcp add audio-mcp --command python --args -u <path>/audio_mcp_server.py --env SILICONFLOW_API_KEY=<key>
```

> **Note:** on some CLIs, `--env` is intercepted by `argparse` and never reaches the MCP server. If the `tts_speak` tool reports a missing key, just set `SILICONFLOW_API_KEY` as a normal system environment variable before starting the client (see [Configuration](#configuration)).

### Generic MCP clients (Claude Desktop / Cursor / any MCP host)

Add an entry to your MCP client's `config.json` (Claude Desktop) or equivalent settings file:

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

### Wire protocol

JSON-RPC 2.0 over stdio with LSP-style `Content-Length` framing. Example frame:

```
Content-Length: 112

{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"play_system_sound","arguments":{"kind":"exclamation"}}}
```

You can test it manually:

```bash
printf 'Content-Length: 112\r\n\r\n{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"play_system_sound","arguments":{"kind":"exclamation"}}}' | python -u audio_mcp_server.py
```

## Clients

The server was developed and verified against:

1. **Hermes Desktop** (`hermes mcp add` — stdio spawn with environment variables)
2. **Generic MCP hosts** (any client that supports stdio servers + `env` in config, e.g. Claude Desktop, Cursor)

## Project status

Learning project, actively maintained by a college student. Verified working (6/6 acceptance checks) on Windows. Issues and PRs welcome.

## License

[MIT](LICENSE) © `your-github-username`
