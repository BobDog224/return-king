"""Quick Frida probe: attach to pid, list lua modules and loader exports."""
from __future__ import annotations

import sys
import time

import frida

JS = r"""
var mods = Process.enumerateModules();
send({t:'count', n: mods.length});
var lua = mods.filter(function(m){ return m.name.toLowerCase().indexOf('lua') >= 0; });
send({t:'lua', mods: lua.map(function(m){ return m.name + '@' + m.base; })});
lua.forEach(function(m){
  try {
    var exps = m.enumerateExports().filter(function(e){ return /load|LuaL|xlua/i.test(e.name); }).map(function(e){ return e.name; });
    send({t:'exports', m: m.name, exps: exps});
  } catch (e) { send({t:'err', m: m.name, msg: '' + e}); }
});
"""


def main() -> int:
    pid = int(sys.argv[1])
    mgr = frida.get_device_manager()
    dev = mgr.add_remote_device("127.0.0.1:27042")
    sess = dev.attach(pid)
    sc = sess.create_script(JS)
    sc.on("message", lambda m, d: print("MSG", m.get("payload") if m.get("type") == "send" else m, flush=True))
    sc.load()
    time.sleep(2)
    try:
        sc.unload()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
