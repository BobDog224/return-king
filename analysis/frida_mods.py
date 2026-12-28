"""Attach Frida to running local client and list modules + find Lua loader exports."""
from __future__ import annotations
import sys, time, frida

pid = int(sys.argv[1])
dev = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
s = dev.attach(pid)
js = r"""
var mods = Process.enumerateModules();
send({t:'mods', names: mods.map(function(m){return m.name;})});
var found = [];
mods.forEach(function(m){
  try {
    var exps = m.enumerateExports();
    var hit = exps.filter(function(e){ return /luaL_loadbuffer|xluaL_loadbuffer|luaL_loadbuffer|lua_getfield|lua_gettable|lua_pcall|luaL_newstate/i.test(e.name); });
    if (hit.length > 0) found.push({m: m.name, n: hit.length, exps: hit.slice(0,6).map(function(e){return e.name;})});
  } catch (e) {}
});
send({t:'lua', found: found});
"""
sc = s.create_script(js)
msgs = []
sc.on("message", lambda m, d: msgs.append(m))
sc.load()
time.sleep(2)
for m in msgs:
    if m.get("type") == "send":
        p = m.get("payload") or {}
        if p.get("t") == "mods":
            names = p["names"]
            print("module count", len(names), flush=True)
            for n in names:
                if any(k in n.lower() for k in ("game", "unity", "il2cpp", "xlua", "lua", "tpr", "main", "chong", "local", "tencent", "msdk", "hot")):
                    print("  ", n, flush=True)
        elif p.get("t") == "lua":
            print("lua modules:", p.get("found"), flush=True)
    else:
        print("ERR", m, flush=True)
try:
    sc.unload()
except Exception:
    pass
