# -*- coding: utf-8 -*-
"""End-to-end smoke test for audio_mcp_server.py.

Spawns the stdio MCP server as a subprocess, exercises every tool over a real
JSON-RPC channel, and prints a pass/fail line per check. Exits 0 on all pass.

The TTS test only runs when SILICONFLOW_API_KEY is set in the parent env
(it is forwarded to the server subprocess). All other tests run unconditionally.

Run:
    python test_audio_mcp.py
"""


import json
import os
import subprocess
import sys


SERVER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio_mcp_server.py")


def _frame(msg):
    body = json.dumps(msg).encode("utf-8")
    return ("Content-Length: " + str(len(body)) + "\r\n\r\n").encode("ascii") + body


class Client:
    def __init__(self):
        env = os.environ.copy()
        self.proc = subprocess.Popen(
            [sys.executable, "-u", SERVER],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        self.buf = b""

    def request(self, msg):
        self.proc.stdin.write(_frame(msg))
        self.proc.stdin.flush()
        return self._read_response()

    def _read_response(self):
        while b"\r\n\r\n" not in self.buf:
            c = self.proc.stdout.read(1)
            if not c:
                raise EOFError("server stdout closed")
            self.buf += c
        sep = self.buf.find(b"\r\n\r\n")
        header_text = self.buf[:sep].decode("ascii")
        cl = 0
        for h in header_text.split("\r\n"):
            if h.lower().startswith("content-length:"):
                cl = int(h.split(":", 1)[1].strip())
        body = self.buf[sep + 4:sep + 4 + cl]
        self.buf = self.buf[sep + 4 + cl:]
        while len(body) < cl:
            body += self.proc.stdout.read(cl - len(body))
        return json.loads(body.decode("utf-8"))

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()


_failures = []


def check(name, cond, detail=""):
    if cond:
        print("[PASS] " + name)
    else:
        print("[FAIL] " + name + ("  -- " + detail if detail else ""))
        _failures.append(name)


def main():
    c = Client()
    try:
        r = c.request({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                        "clientInfo": {"name": "test_audio_mcp", "version": "0.1"}},
        })
        check("initialize returns protocolVersion",
              r.get("result", {}).get("protocolVersion") == "2024-11-05",
              repr(r))
        check("initialize advertises tools capability",
              "tools" in r.get("result", {}).get("capabilities", {}),
              repr(r))
        check("initialize serverInfo.name = audio-mcp",
              r.get("result", {}).get("serverInfo", {}).get("name") == "audio-mcp",
              repr(r))

        r = c.request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tools = r.get("result", {}).get("tools", [])
        names = sorted(t["name"] for t in tools)
        check("tools/list has 4 entries", len(tools) == 4, repr(names))
        check("tools/list contains all 4 required names",
              names == ["play_system_sound", "play_wav", "stop_sound", "tts_speak"],
              repr(names))

        for kind in ("exclamation", "asterisk", "hand", "question", "beep"):
            r = c.request({"jsonrpc": "2.0", "id": 10, "method": "tools/call",
                            "params": {"name": "play_system_sound",
                                        "arguments": {"kind": kind}}})
            content = r.get("result", {}).get("content")
            is_err = r.get("result", {}).get("isError")
            check("play_system_sound(" + kind + ") -> isError=False",
                  is_err is False and content is not None, repr(r))

        r = c.request({"jsonrpc": "2.0", "id": 11, "method": "tools/call",
                        "params": {"name": "stop_sound", "arguments": {}}})
        check("stop_sound -> isError=False",
              r.get("result", {}).get("isError") is False, repr(r))

        if os.environ.get("SILICONFLOW_API_KEY"):
            r = c.request({"jsonrpc": "2.0", "id": 20, "method": "tools/call",
                            "params": {"name": "tts_speak",
                                        "arguments": {"text": "hello from audio mcp test", "speed": 1.0}}})
            if r.get("result", {}).get("isError") is False:
                payload_text = r["result"]["content"][0]["text"]
                payload = json.loads(payload_text)
                check("tts_speak -> played=True", payload.get("played") is True, repr(payload))
                check("tts_speak -> bytes > 1000", payload.get("bytes", 0) > 1000, repr(payload))
                check("tts_speak -> voice contains CosyVoice2",
                      "CosyVoice2" in payload.get("voice", ""), repr(payload))
            else:
                check("tts_speak -> isError=False", False, repr(r))
        else:
            print("[SKIP] tts_speak (no SILICONFLOW_API_KEY in env)")

        r = c.request({"jsonrpc": "2.0", "id": 30, "method": "tools/call",
                        "params": {"name": "nope", "arguments": {}}})
        check("unknown tool -> error code -32602",
              r.get("error", {}).get("code") == -32602, repr(r))

        r = c.request({"jsonrpc": "2.0", "id": 31, "method": "tools/call",
                        "params": {"name": "play_system_sound",
                                    "arguments": {"kind": "bogus"}}})
        check("invalid kind -> error code -32602",
              r.get("error", {}).get("code") == -32602, repr(r))

        r = c.request({"jsonrpc": "2.0", "id": 32, "method": "tools/call",
                        "params": {"name": "tts_speak", "arguments": {}}})
        check("tts missing text -> -32602",
              r.get("error", {}).get("code") == -32602, repr(r))

        r = c.request({"jsonrpc": "2.0", "id": 33, "method": "bogus/method", "params": {}})
        check("unknown method -> error code -32601",
              r.get("error", {}).get("code") == -32601, repr(r))

    finally:
        c.close()

    print()
    if _failures:
        print("FAILED: " + str(len(_failures)) + " check(s): " + ", ".join(_failures))
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
