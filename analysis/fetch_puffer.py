"""Fetch CFDG dynamic puffer resource packs from the CDN.

The Android client ships a content-addressed manifest under
``assets/cfdg-meta/<version>/manifest-<md5>.json`` which lists every optional
puffer file with its CDN ``key``, byte size and MD5.  The CFDG local backend
serves the base resources from the APK and expects the dynamic packs under
``<IFS>/res/dynamic/puffer<N>/...`` (and a few ``main/...`` files).

Usage (from the workspace root):
  python analysis/fetch_puffer.py --packs 1004
  python analysis/fetch_puffer.py --packs all --workers 16 --out analysis/puffer

The default CDN is the author's mirror used by the client:
  http://box2.0h7cf7.com/cfdg/

Files that already exist with the right size and MD5 are skipped, so the
script is resumable.  A different mirror can be supplied with --cdn (must end
with a slash); the manifest ``key`` is appended verbatim.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import sys
import threading
import time
import urllib.request
import zipfile

DEFAULT_APK = "chongfan1218.apk"
DEFAULT_CDN = "http://box2.0h7cf7.com/cfdg/"
DEFAULT_OUT = "analysis/puffer"
DEFAULT_WORKERS = 16


def load_manifest(apk_path: str) -> dict:
    with zipfile.ZipFile(apk_path) as z:
        names = [
            n
            for n in z.namelist()
            if n.startswith("assets/cfdg-meta/") and "manifest-" in n and n.endswith(".json")
        ]
        if not names:
            raise SystemExit(f"no cfdg manifest inside {apk_path}")
        names.sort()
        return json.loads(z.read(names[-1]).decode("utf-8", "replace"))


def pack_of(path: str) -> str:
    if path.startswith("dynamic/puffer"):
        return path.split("/", 2)[1][len("puffer") :]
    if path.startswith("main/"):
        return "main"
    return "other"


def md5_of(path: str) -> str | None:
    try:
        h = hashlib.md5()
        with open(path, "rb") as f:
            while True:
                b = f.read(1 << 20)
                if not b:
                    break
                h.update(b)
        return h.hexdigest()
    except OSError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apk", default=DEFAULT_APK)
    ap.add_argument("--cdn", default=DEFAULT_CDN, help="CDN base ending with /")
    ap.add_argument("--out", default=DEFAULT_OUT, help="output root (maps to IFS res/)")
    ap.add_argument("--packs", default="all", help="'all' or comma separated pack ids, e.g. 1004,0,1")
    ap.add_argument("--match", default="", help="comma separated path substrings; keep only files whose path contains any of them")
    ap.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    ap.add_argument("--retries", type=int, default=4)
    args = ap.parse_args()

    cdn = args.cdn if args.cdn.endswith("/") else args.cdn + "/"
    manifest = load_manifest(args.apk)
    files = manifest.get("files", [])
    wanted = None if args.packs.strip().lower() == "all" else {p.strip() for p in args.packs.split(",") if p.strip()}
    selected = [f for f in files if wanted is None or pack_of(f["path"]) in wanted]
    matches = [m.strip() for m in args.match.split(",") if m.strip()]
    if matches:
        selected = [f for f in selected if any(m in f["path"] for m in matches)]
    total_bytes = sum(int(f.get("bytes", 0)) for f in selected)
    print(f"manifest: {len(files)} files; selected {len(selected)} files / {total_bytes / 1048576:.1f} MB; out={args.out}", flush=True)
    if not selected:
        return 0

    lock = threading.Lock()
    done = {"files": 0, "bytes": 0, "skipped": 0, "failed": 0}
    failures: list[str] = []
    t0 = time.time()

    def work(f: dict) -> None:
        rel = f["path"]
        dst = os.path.join(args.out, *rel.split("/"))
        size = int(f.get("bytes", 0))
        want_md5 = f.get("md5")
        if os.path.exists(dst) and os.path.getsize(dst) == size:
            if not want_md5 or md5_of(dst) == want_md5:
                with lock:
                    done["files"] += 1
                    done["bytes"] += size
                    done["skipped"] += 1
                return
        url = cdn + f["key"]
        err = ""
        data = None
        for _ in range(args.retries):
            try:
                with urllib.request.urlopen(url, timeout=90) as r:
                    data = r.read()
                if len(data) != size:
                    raise ValueError(f"size {len(data)} != {size}")
                if want_md5 and hashlib.md5(data).hexdigest() != want_md5:
                    raise ValueError("md5 mismatch")
                break
            except Exception as e:  # noqa: BLE001 - retry any network error
                err = repr(e)[:120]
                data = None
                time.sleep(1.0)
        if data is None:
            with lock:
                done["failed"] += 1
                failures.append(f"{rel}: {err}")
            return
        # Unique temp name: two fetcher processes may run at once (e.g. a
        # targeted world subset and the full pack); sharing one ``.part``
        # triggers PermissionError on Windows.
        tmp = f"{dst}.part.{os.getpid()}.{threading.get_ident()}"
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, dst)
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            with lock:
                done["failed"] += 1
                failures.append(f"{rel}: write {e!r}")
            return
        with lock:
            done["files"] += 1
            done["bytes"] += size
            if done["files"] % 250 == 0 or done["files"] == len(selected):
                el = max(time.time() - t0, 0.001)
                print(
                    f"  {done['files']}/{len(selected)}  {done['bytes'] / 1048576:.1f}/{total_bytes / 1048576:.1f} MB"
                    f"  ({done['bytes'] / 1048576 / el:.1f} MB/s)  skip={done['skipped']} fail={done['failed']}",
                    flush=True,
                )

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        list(ex.map(work, selected))
    el = time.time() - t0
    print(
        f"done: {done['files']} files, {done['bytes'] / 1048576:.1f} MB, skipped={done['skipped']}, "
        f"failed={done['failed']}, elapsed={el:.1f}s ({done['bytes'] / 1048576 / max(el, 0.001):.1f} MB/s)",
        flush=True,
    )
    for x in failures[:20]:
        print("FAILED", x, flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
