"""Attach a Frida script to the test emulator's game process and dump xLua loads."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time

import frida


ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "lua_dumps")
os.makedirs(OUT, exist_ok=True)


def main() -> int:
    attach_mode = "--attach" in sys.argv[1:]
    positional = [a for a in sys.argv[1:] if not a.startswith("--")]
    duration = int(positional[0]) if positional else 50
    manager = frida.get_device_manager()
    device = manager.add_remote_device("127.0.0.1:27042")
    if attach_mode:
        targets = [p for p in device.enumerate_processes() if p.name == "com.chongfn.tmaoe"]
        if not targets:
            print("no running com.chongfn.tmaoe process to attach", flush=True)
            return 2
        pid = targets[0].pid
        print("attaching to existing pid", pid, flush=True)
    else:
        print("spawning com.chongfn.tmaoe on", device, flush=True)
        pid = device.spawn(["com.chongfn.tmaoe"])
    session = device.attach(pid)
    seen: dict[str, str] = {}
    log_path = os.path.join(OUT, "index.jsonl")
    counter = {"messages": 0, "stored": 0, "bytes": 0}

    def on_message(message, data):
        counter["messages"] += 1
        if message.get("type") == "send":
            payload = message.get("payload", {})
            kind = payload.get("type")
            if kind == "lua-buffer":
                raw = bytes(data) if data is not None else b""
                digest = hashlib.sha256(raw).hexdigest()[:16]
                if digest in seen:
                    return
                name = re.sub(r"[^A-Za-z0-9_.-]+", "_", payload.get("name", "") or "noname")[:80]
                fn = f"{payload['id']:04d}_{payload['kind']}_{name}_{digest}.bin"
                with open(os.path.join(OUT, fn), "wb") as fh:
                    fh.write(raw)
                seen[digest] = fn
                counter["stored"] += 1
                counter["bytes"] += len(raw)
                record = {
                    "file": fn,
                    "id": payload["id"],
                    "kind": payload["kind"],
                    "name": payload.get("name", ""),
                    "size": len(raw),
                    "preview": payload.get("preview", ""),
                    "sha256": digest,
                }
                with open(log_path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                if len(raw) > 200 or any(k in record["name"].lower() for k in ("login", "mgr", "net", "cfdg", "fix")):
                    print("DUMP", len(raw), payload["kind"], record["name"], repr(payload.get("preview", "")[:70]), flush=True)
            elif kind == "hooks-installed":
                print("HOOKS", payload, flush=True)
            elif kind in ("lua-loadfile", "dump-error", "hook-error"):
                print(kind.upper(), payload, flush=True)
        elif message.get("type") == "error":
            print("FRIDA-ERROR", message.get("description"), flush=True)

    with open(os.path.join(ROOT, "frida_dump_lua.js"), encoding="utf-8") as fh:
        js = fh.read()
    script = session.create_script(js)
    script.on("message", on_message)
    script.load()
    if not attach_mode:
        device.resume(pid)
        print("resumed pid", pid, "waiting", duration, "seconds", flush=True)
    else:
        print("attached pid", pid, "waiting", duration, "seconds", flush=True)
    try:
        time.sleep(duration)
    finally:
        print("summary", counter, "unique", len(seen), flush=True)
        try:
            script.unload()
        except Exception:
            pass
        if not attach_mode:
            try:
                device.kill(pid)
            except Exception:
                pass
        print("done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
