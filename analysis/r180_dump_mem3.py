# -*- coding: utf-8 -*-
"""Round 180: dump the running client's 1GB anonymous Lua-heap arena via Frida USB device
to analysis/r180mem2/arena.bin for offline Lua proto/const scanning (mem_lua).

Needed because PopupBox_HeroLotteryContinuous / PopupBox_HeroLotteryNew were loaded only
after R169 opened the continuous-recruit popup (not present in r162mem).

Usage: python analysis/r169_dump_mem.py [base_hex] [size_mb]
"""
from __future__ import annotations

import os
import sys
import time

import frida

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r180mem2")
os.makedirs(OUT_DIR, exist_ok=True)

JS = r"""
var base = ptr(__BASE__);
var size = __SIZE__;
var chunk = 16 * 1024 * 1024;
var off = 0;
var timer = setInterval(function () {
  if (off >= size) { clearInterval(timer); send({done: true}); return; }
  var n = Math.min(chunk, size - off);
  try {
    var buf = base.add(off).readByteArray(n);
    send({off: off, n: n}, buf);
  } catch (e) {
    send({off: off, n: 0, err: '' + e});
  }
  off += n;
}, 50);
"""


def main() -> int:
    base = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x31362000000
    size_mb = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
    size = size_mb * 1024 * 1024
    dev = frida.get_usb_device()
    target = None
    for p in dev.enumerate_processes():
        if p.name == "重返帝国" or p.pid == 50251:
            target = p.pid
    if target is None:
        print("game process not found")
        return 2
    print("attach", target, hex(base), size_mb, "MB", flush=True)
    import sys as _s; _s.stdout.flush()
    sess = dev.attach(target)
    js = JS.replace("__BASE__", str(base)).replace("__SIZE__", str(size))
    sc = sess.create_script(js)
    out = os.path.join(OUT_DIR, "arena.bin")
    fh = open(out, "wb")
    got = {"bytes": 0, "chunks": 0}

    def on_message(msg, data):
        if msg.get("type") == "send":
            p = msg.get("payload") or {}
            if p.get("done"):
                return
            if data and p.get("n"):
                fh.seek(int(p["off"]))
                fh.write(data)
                got["bytes"] += len(data)
                got["chunks"] += 1
                if got["chunks"] % 4 == 0:
                    print("chunk", p["off"] // 1048576, "MB total", got["bytes"] // 1048576, flush=True)
            elif p.get("err"):
                print("read error at", p.get("off"), p.get("err"), flush=True)
        else:
            print("msg", str(msg)[:200], flush=True)

    sc.on("message", on_message)
    sc.load()
    t0 = time.time()
    while time.time() - t0 < 900:
        time.sleep(0.5)
        if got["bytes"] >= size:
            break
    time.sleep(0.5)
    fh.close()
    try:
        sc.unload()
    except Exception:
        pass
    print("dumped", got["bytes"], "bytes to", out, "in", round(time.time() - t0, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

