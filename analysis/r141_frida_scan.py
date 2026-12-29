"""Round 141 (D9/D18b AOEPBIN): scan the running client's memory for AOEPBIN
plaintext table headers / AOEPBIN ciphertext / Pbin key strings via Frida.

Usage (attach to the running com.chongfn.tmaoe process):
    python analysis/r141_frida_scan.py [--prot rw-|r--|all] [--max-mb N] [--out file.txt] PATTERN [PATTERN ...]

PATTERN may be plain text (ASCII) or hex prefixed with "hex:". Screenshots of
hit addresses (hexdump) are printed and written to --out.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time

import frida

ADB = r"D:\softwares\MuMuPlayer\nx_main\adb.exe"
DEVICE = "emulator-5554"


def device_pid() -> int:
    out = subprocess.check_output(
        [ADB, "-s", DEVICE, "shell", "pidof com.chongfn.tmaoe"], text=True
    ).strip()
    return int(out.split()[0])


JS = r"""
setTimeout(function(){
  var pats = __PATS__;
  var prot = __PROT__;
  var maxMb = __MAXMB__;
  function toHex(s){
    if (s.indexOf('hex:') === 0) return s.slice(4).match(/../g).join(' ');
    return s.split('').map(function(c){return ('0'+c.charCodeAt(0).toString(16)).slice(-2);}).join(' ');
  }
  var ranges = Process.enumerateRanges(prot);
  ranges = ranges.filter(function(r){ return r.size <= maxMb*1048576; });
  var total = 0; ranges.forEach(function(r){ total += r.size; });
  send({t:'ranges', n:ranges.length, totalMB: Math.round(total/1048576), prot:prot});
  for (var pi=0; pi<pats.length; pi++){
    var hex=toHex(pats[pi]); var hits=[]; var scanned=0; var t0=Date.now();
    for (var ri=0; ri<ranges.length; ri++){
      var r=ranges[ri];
      scanned += r.size;
      try {
        var res = Memory.scanSync(r.base, r.size, hex);
        for (var j=0; j<res.length && hits.length<10; j++){
          var x=res[j]; var ctx='';
          try { ctx = hexdump(x.address.sub(32), {length: 144, ansi:false}); } catch(e){ ctx='ERR '+e; }
          hits.push({addr:x.address.toString(), ctx:ctx});
        }
      } catch(e){}
      if (Date.now()-t0 > 90000) break;
    }
    send({t:'hits', pat:pats[pi], n:hits.length, scannedMB:Math.round(scanned/1048576), ms:Date.now()-t0, hits:hits});
  }
  send({t:'done'});
}, 200);
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prot", default="rw-")
    ap.add_argument("--max-mb", type=int, default=700)
    ap.add_argument("--out", default="")
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("patterns", nargs="+")
    args = ap.parse_args()
    pid = device_pid()
    print("pid", pid, "prot", args.prot, "patterns", args.patterns, flush=True)
    dev = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
    session = dev.attach(pid)
    js = (
        JS.replace("__PATS__", repr(args.patterns).replace("'", '"'))
        .replace("__PROT__", repr(args.prot))
        .replace("__MAXMB__", str(args.max_mb))
    )
    script = session.create_script(js)
    msgs: list[dict] = []
    script.on("message", lambda m, d: msgs.append(m))
    script.load()
    lines: list[str] = []
    t0 = time.time()
    done = False
    while time.time() - t0 < args.timeout and not done:
        time.sleep(0.4)
        while msgs:
            m = msgs.pop(0)
            if m.get("type") == "send":
                p = m["payload"]
                if p.get("t") == "ranges":
                    line = f"ranges={p['n']} totalMB={p['totalMB']} prot={p['prot']}"
                    print(line, flush=True)
                    lines.append(line)
                elif p.get("t") == "hits":
                    line = f"--- {p['pat']} hits={p['n']} scannedMB={p['scannedMB']} ms={p['ms']}"
                    print(line, flush=True)
                    lines.append(line)
                    for h in p["hits"]:
                        print("ADDR", h["addr"], flush=True)
                        print(h["ctx"], flush=True)
                        lines.append("ADDR " + h["addr"])
                        lines.append(h["ctx"])
                elif p.get("t") == "done":
                    done = True
                else:
                    print(p, flush=True)
            else:
                print("ERR", str(m)[:300], flush=True)
    if args.out:
        open(args.out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
        print("wrote", args.out, flush=True)
    try:
        script.unload()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
