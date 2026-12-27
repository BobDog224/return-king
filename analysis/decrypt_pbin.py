#!/usr/bin/env python3
"""Decrypt the client's XOR-"encrypt" pbin configuration tables (1.28.0.66).

Background
----------
645 tables under ``assets/res/main/protobuf/cfg/pbin/`` start with the 7-byte
magic ``b"encrypt"`` instead of the usual ``com.tencent.nk.xlsRes.table_...``
protobuf wrapper.  The 64-byte ASCII XOR keystream is embedded in
``assets/bin/Data/Managed/Metadata/global-metadata.dat`` next to the
"AES PBIN header" literal::

    stE87SXqBEYf2PA4qsvSeKbXuRVuP9qAOXp1SJiCOmGs813LYWz5RHe3uv0AlyZs

Plaintext = ciphertext[7:] XOR key[i % 64].  The decrypted bytes are the normal
readable pbin (``com.tencent.nk.xlsRes.table_<Name>\\n`` + table rows).  Example:
``SoldierConf_1.pbin`` decrypts to table ``SoldierConfData`` with real soldier
ids such as 101001003 (精锐剑士), 102001001 (见习枪兵), 103001001 (见习骑士),
104001001 (见习弓兵).

NOTE: ``AOEPBIN`` tables (e.g. HeroConfigData.pbin) use a different container
and are NOT handled by this script.

Usage
-----
    python analysis/decrypt_pbin.py [--apk chongfan1218.apk]
                                    [--out analysis/decrypted_pbin]
"""
from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

MAGIC = b"encrypt"
XOR_KEY = b"stE87SXqBEYf2PA4qsvSeKbXuRVuP9qAOXp1SJiCOmGs813LYWz5RHe3uv0AlyZs"
PBIN_PREFIX = "assets/res/main/protobuf/cfg/pbin/"


def decrypt(data: bytes) -> bytes:
    """Decrypt one ``encrypt``-prefixed pbin payload (raises if not encrypted)."""
    if not data.startswith(MAGIC):
        raise ValueError("not an encrypt-pbin file")
    body = data[len(MAGIC):]
    return bytes(body[i] ^ XOR_KEY[i % len(XOR_KEY)] for i in range(len(body)))


def main() -> None:
    here = Path(__file__).resolve().parent
    root = here.parent
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apk", default=str(root / "chongfan1218.apk"))
    ap.add_argument("--out", default=str(here / "decrypted_pbin"))
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    decrypted = skipped = 0
    with zipfile.ZipFile(args.apk) as zf:
        for name in zf.namelist():
            if PBIN_PREFIX not in name or not name.endswith(".pbin"):
                continue
            data = zf.read(name)
            if not data.startswith(MAGIC):
                skipped += 1
                continue
            plain = decrypt(data)
            (out_dir / name.rsplit("/", 1)[-1]).write_bytes(plain)
            decrypted += 1
    print(f"decrypted {decrypted} encrypt-pbin tables -> {out_dir} (skipped {skipped} readable/other)")


if __name__ == "__main__":
    main()
