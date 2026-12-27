"""Attach Frida to the running local test client (by pid) and dump xLua loads.

Usage: python analysis/frida_lua_dump.py <pid> [seconds]

Hooks luaL_loadbufferx / xluaL_loadbuffer / luaL_loadbuffer / luaL_loadfilex in
libxlua.so. Chunks whose chunk-name matches HeroLottery / Recruit / Menu_Hero /
PopupBox_Hero / HeroCollect are written to analysis/lua_chunks/.
"""
from __future__ import annotations

import os
import re
import sys
import time

import frida

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "lua_chunks")
os.makedirs(OUT, exist_ok=True)

JS = r"""
function safeStr(p){ if(p.isNull()) return ""; try{return p.readCString()||"";}catch(e){return "";} }
var installed=false;
function dumpBuffer(kind,name,dataPtr,size){
  try{
    var n=size.toUInt32?size.toUInt32():Number(size);
    if(n<=0||n>16*1024*1024) return;
    var b=new Uint8Array(n); b.set(new Uint8Array(dataPtr,n));
    send({t:'buf',kind:kind,name:name,size:n}, b.buffer);
  }catch(e){ send({t:'err',msg:''+e}); }
}
function install(){
  if(installed) return true;
  var mod=Process.findModuleByName('libxlua.so');
  if(!mod) return false;
  installed=true;
  send({t:'mod',name:mod.name,base:mod.base.toString()});
  var names=['luaL_loadbufferx','xluaL_loadbuffer','luaL_loadbuffer','luaL_loadfilex'];
  var found=[];
  names.forEach(function(nm){
    var addr=Module.findExportByName('libxlua.so',nm);
    if(!addr) return; found.push(nm);
    if(nm==='luaL_loadfilex'){
      Interceptor.attach(addr,{onEnter:function(args){
        var path=safeStr(args[1]); send({t:'file',path:path});
      }});
    } else {
      Interceptor.attach(addr,{onEnter:function(args){
        try{
          var name=safeStr(args[3]);
          var sz=(args[2].toUInt32?args[2].toUInt32():Number(args[2]));
          if(/HeroLottery|herolottery|Recruit|Menu_Hero|PopupBox_Hero|HeroCollect|Hero\/UI/i.test(name)){
            dumpBuffer(nm,name,args[1],args[2]);
          } else {
            send({t:'load',kind:nm,name:name,size:sz});
          }
        }catch(e){ send({t:'err',msg:''+e}); }
      }});
    }
  });
  send({t:'hooks',found:found});
  return true;
}
var iv=setInterval(function(){ if(install()) clearInterval(iv); },100);
"""


def main() -> int:
    pid = int(sys.argv[1])
    dur = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    mgr = frida.get_device_manager()
    dev = mgr.add_remote_device("127.0.0.1:27042")
    session = dev.attach(pid)
    script = session.create_script(JS)
    seen: dict[str, int] = {}

    def on_message(message, data):
        if message.get("type") != "send":
            print("ERR", message.get("description") or message, flush=True)
            return
        p = message.get("payload", {})
        t = p.get("t")
        if t == "buf":
            name = re.sub(r"[^A-Za-z0-9_.-]+", "_", p.get("name", "noname"))[:100]
            fn = f"{p['kind']}_{name}_{p['size']}.bin"
            raw = bytes(data) if data is not None else b""
            with open(os.path.join(OUT, fn), "wb") as fh:
                fh.write(raw)
            seen[fn] = len(raw)
            print("DUMP", fn, len(raw), flush=True)
        else:
            print("MSG", p, flush=True)

    script.on("message", on_message)
    script.load()
    print("attached", pid, "waiting", dur, flush=True)
    time.sleep(dur)
    print("summary", len(seen), "chunks", flush=True)
    try:
        script.unload()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
