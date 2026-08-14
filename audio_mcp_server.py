# -*- coding: utf-8 -*-
"""Audio reminder MCP server (stdio transport).

TTS model probe (2026-08-14):
  CosyVoice2 OK (HTTP 200, ~59k wav), fish-speech-1.5 = 403, IndexTTS-2 = 403.
Selected model: FunAudioLLM/CosyVoice2-0.5B
Default voice : FunAudioLLM/CosyVoice2-0.5B:alex

Tools: play_system_sound / play_wav / tts_speak / stop_sound.
Wire protocol: JSON-RPC 2.0 over stdio with LSP-style Content-Length framing.
TTS endpoint: https://api.siliconflow.cn/v1/audio/speech (OpenAI-compatible).
TTS API key is read from env var SILICONFLOW_API_KEY (set by Hermes Desktop spawn).
"""

import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
import winsound


PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "audio-mcp"
SERVER_VERSION = "0.1.0"

TTS_ENDPOINT = "https://api.siliconflow.cn/v1/audio/speech"
TTS_MODEL = "FunAudioLLM/CosyVoice2-0.5B"
TTS_DEFAULT_VOICE = "FunAudioLLM/CosyVoice2-0.5B:alex"

SYSTEM_SOUND_KINDS = {
    "exclamation": 0x00000030,
    "asterisk":     0x00000040,
    "hand":         0x00000010,
    "question":     0x00000020,
    "beep":         0x00000000,
}

WAV_HEADER = b"RIFF"


def _has_api_key() -> bool:
    return bool(os.environ.get("SILICONFLOW_API_KEY"))


def tool_play_system_sound(args):
    kind = args.get("kind")
    if not isinstance(kind, str) or kind not in SYSTEM_SOUND_KINDS:
        raise ValueError("kind must be one of: " + ", ".join(SYSTEM_SOUND_KINDS.keys()))
    winsound.MessageBeep(SYSTEM_SOUND_KINDS[kind])
    return {"played": kind}


def tool_play_wav(args):
    path = args.get("file_path")
    if not isinstance(path, str) or not path:
        raise ValueError("file_path must be a non-empty string")
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    winsound.PlaySound(path, winsound.SND_FILENAME)
    return {"played": True, "file": path}


def tool_stop_sound(args):
    winsound.PlaySound(None, 0x00000040)
    return {"stopped": True}


def tool_tts_speak(args):
    text = args.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")
    voice = args.get("voice") or TTS_DEFAULT_VOICE
    speed = args.get("speed", 1.0)
    try:
        speed = float(speed)
    except (TypeError, ValueError):
        raise ValueError("speed must be a number")
    if not (0.5 <= speed <= 2.0):
        raise ValueError("speed must be between 0.5 and 2.0")
    if not _has_api_key():
        raise RuntimeError("SILICONFLOW_API_KEY env var not set in MCP server process")

    payload = {
        "model": TTS_MODEL,
        "input": text,
        "voice": voice,
        "response_format": "wav",
        "speed": speed,
    }
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        TTS_ENDPOINT,
        data=body,
        headers={
            "Authorization": "Bearer " + os.environ["SILICONFLOW_API_KEY"],
            "Content-Type": "application/json",
        },
        method="POST",
    )

    tmp_path = None
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            wav_bytes = resp.read()
        if len(wav_bytes) < 4 or wav_bytes[:4] != WAV_HEADER:
            raise RuntimeError("TTS response is not a valid WAV (missing RIFF header)")

        fd, tmp_path = tempfile.mkstemp(prefix="audio_mcp_tts_", suffix=".wav")
        with os.fdopen(fd, "wb") as f:
            f.write(wav_bytes)

        winsound.PlaySound(tmp_path, winsound.SND_FILENAME)
        time.sleep(0.05)
        return {
            "played": True,
            "voice": voice,
            "speed": speed,
            "bytes": len(wav_bytes),
            "file": tmp_path,
        }
    except urllib.error.HTTPError as e:
        raw = ""
        try:
            raw = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        raise RuntimeError("TTS API HTTP " + str(e.code) + ": " + raw) from e
    finally:
        if tmp_path:
            try:
                time.sleep(0.1)
                os.remove(tmp_path)
            except OSError:
                pass


TOOLS = [
    {
        "name": "play_system_sound",
        "description": "Play a Windows built-in system sound using winsound.MessageBeep.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {
                    "type": "string",
                    "enum": list(SYSTEM_SOUND_KINDS.keys()),
                    "description": "Which system sound to play.",
                }
            },
            "required": ["kind"],
            "additionalProperties": False,
        },
    },
    {
        "name": "play_wav",
        "description": "Play a .wav file from disk using winsound.PlaySound.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Absolute path to a .wav file on the local filesystem.",
                }
            },
            "required": ["file_path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "tts_speak",
        "description": "Synthesize speech via SiliconFlow TTS and play it on the local machine.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to speak."},
                "voice": {"type": "string", "description": "Voice id (default: " + TTS_DEFAULT_VOICE + ")."},
                "speed": {"type": "number", "description": "Playback speed multiplier (0.5-2.0, default 1.0)."},
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "stop_sound",
        "description": "Stop any currently playing sound.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
]


def _read_message():
    """Read one MCP message (LSP-style Content-Length framing).

    Uses sys.stdin.buffer.readline for headers AND body to avoid TextIOWrapper
    buffering issues when reading the body with .buffer.read(length) afterwards.
    """
    headers = {}
    while True:
        line_bytes = sys.stdin.buffer.readline()
        if not line_bytes:
            return None
        line = line_bytes.rstrip(b"\r\n").decode("utf-8", errors="replace")
        if line == "":
            break
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    length = int(headers.get("content-length", 0))
    if length <= 0:
        return {}
    raw = sys.stdin.buffer.read(length)
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError("invalid JSON: " + str(e)) from e


def _send_message(msg):
    body = json.dumps(msg, ensure_ascii=False).encode("utf-8")
    header = ("Content-Length: " + str(len(body)) + "\r\n\r\n").encode("ascii")
    sys.stdout.buffer.write(header + body)
    sys.stdout.buffer.flush()


def _make_response(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _make_error(req_id, code, message, data=None):
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def _handle(req):
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if method == "initialize":
        return _make_response(req_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })

    if method == "notifications/initialized":
        return None

    if method == "tools/list":
        return _make_response(req_id, {"tools": TOOLS})

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        handler = {
            "play_system_sound": tool_play_system_sound,
            "play_wav": tool_play_wav,
            "tts_speak": tool_tts_speak,
            "stop_sound": tool_stop_sound,
        }.get(name)
        if handler is None:
            return _make_error(req_id, -32602, "Unknown tool: " + str(name))
        try:
            data = handler(args)
        except (ValueError, FileNotFoundError) as e:
            return _make_error(req_id, -32602, "Invalid params: " + str(e))
        except RuntimeError as e:
            return _make_error(req_id, -32603, "Internal error: " + str(e))
        except Exception as e:
            return _make_error(req_id, -32603, "Internal error: " + repr(e))
        return _make_response(req_id, {
            "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
            "isError": False,
        })

    if method == "ping":
        return _make_response(req_id, {})

    return _make_error(req_id, -32601, "Method not found: " + str(method))


def main():
    try:
        while True:
            try:
                req = _read_message()
            except (ValueError, EOFError):
                continue
            if req is None:
                break
            if not isinstance(req, dict):
                continue
            resp = _handle(req)
            if resp is not None:
                _send_message(resp)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
