"""Decode official TGCP game traffic captured with tcpdump.

Usage:
  python analysis/pcap_tgcp_decode.py analysis/cap_tgcp.pcap --scan
  python analysis/pcap_tgcp_decode.py analysis/cap_game.pcap --decode --out analysis/official_capture

The legacy TGCP transport (server/gcloud.py) negotiates key_mode=2: the server
returns the 16-byte AES-128-CBC key in the ACK head_union.  This script
reassembles TCP flows, parses TGCP frames, extracts the ACK key and decrypts
DATA frames into CSHeader game messages (game_protocol.decode_game_frame).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "server"))
import gcloud  # noqa: E402
import game_protocol  # noqa: E402

try:  # official ACK compression method 1 = raw LZ4 block
    import lz4.block as _lz4_block
except Exception:  # pragma: no cover
    _lz4_block = None


def parse_game_payload(payload: bytes):
    """Return (GameFrame|None, mode, error).  Official bodies >300B are LZ4-raw-compressed."""
    e_plain = ""
    try:
        return game_protocol.decode_game_frame(payload), "plain", ""
    except Exception as e:
        e_plain = str(e)
    if _lz4_block is not None:
        try:
            out = _lz4_block.decompress(payload, uncompressed_size=4 * 1024 * 1024)
            return game_protocol.decode_game_frame(out), "lz4", ""
        except Exception as e:
            return None, "", f"plain:{e_plain} lz4:{e}"
    return None, "", f"plain:{e_plain}"


CMD_SYN = 0x1001
CMD_ACK = 0x1002
CMD_AUTH_REQ = 0x2001
CMD_AUTH_RSP = 0x2002
CMD_WAIT = 0x3002
CMD_READY = 0x6002
CMD_DATA = 0x4013
CMD_STOP = 0x5001
CMD_HEARTBEAT = 0x9001
CMD_NAMES = {
    CMD_SYN: "SYN", CMD_ACK: "ACK", CMD_AUTH_REQ: "AUTH_REQ", CMD_AUTH_RSP: "AUTH_RSP",
    CMD_WAIT: "WAIT", CMD_READY: "READY", CMD_DATA: "DATA", CMD_STOP: "STOP", CMD_HEARTBEAT: "HB",
}


def iter_tcp_packets(path: str):
    """Yield (ts, src, sport, dst, dport, seq, flags, payload) for IPv4 TCP packets."""
    with open(path, "rb") as f:
        gh = f.read(24)
        if len(gh) < 24:
            return
        magic = gh[:4]
        if magic == b"\xd4\xc3\xb2\xa1":
            endian = "<"
        elif magic == b"\xa1\xb2\xc3\xd4":
            endian = ">"
        else:
            raise SystemExit(f"unsupported pcap magic {magic.hex()}")
        link = struct.unpack_from(endian + "I", gh, 20)[0]
        while True:
            ph = f.read(16)
            if len(ph) < 16:
                break
            ts_sec, ts_usec, incl, orig = struct.unpack(endian + "IIII", ph)
            data = f.read(incl)
            if len(data) < incl:
                break
            if link == 1:
                if len(data) < 14:
                    continue
                eth = struct.unpack_from(">H", data, 12)[0]
                off = 14
                while eth in (0x8100, 0x88A8):
                    eth = struct.unpack_from(">H", data, off + 2)[0]
                    off += 4
                if eth != 0x0800:
                    continue
                ip = data[off:]
            elif link == 113:  # Linux cooked
                ip = data[16:]
            elif link == 101:  # raw IP
                ip = data
            else:
                continue
            if len(ip) < 20 or (ip[0] >> 4) != 4:
                continue
            ihl = (ip[0] & 0xF) * 4
            if ip[9] != 6:
                continue
            tot = struct.unpack_from(">H", ip, 2)[0]
            if tot < ihl + 20:
                continue
            src = ".".join(str(b) for b in ip[12:16])
            dst = ".".join(str(b) for b in ip[16:20])
            tcp = ip[ihl:tot]
            sport, dport, seq = struct.unpack_from(">HHI", tcp, 0)
            doff = (tcp[12] >> 4) * 4
            flags = tcp[13]
            payload = tcp[doff:]
            yield ts_sec + ts_usec / 1e6, src, sport, dst, dport, seq, flags, payload


def is_tgcp_start(payload: bytes) -> int | None:
    if len(payload) < 21 or payload[:2] != b"\x33\x66":
        return None
    try:
        pack_version = struct.unpack_from(">H", payload, 2)[0]
        cmd = struct.unpack_from(">H", payload, 6)[0]
    except Exception:
        return None
    if 1 <= pack_version <= 16 and cmd in CMD_NAMES:
        return cmd
    return None


def scan(path: str) -> None:
    flows = collections.Counter()
    acks = []
    n = 0
    for ts, src, sport, dst, dport, seq, flags, payload in iter_tcp_packets(path):
        n += 1
        cmd = is_tgcp_start(payload)
        if cmd is not None:
            flows[(src, sport, dst, dport, CMD_NAMES.get(cmd, hex(cmd)))] += 1
            if cmd == CMD_ACK:
                acks.append((src, sport, dst, dport, payload))
    print(f"tcp packets: {n}; tgcp flows: {len(set((f[0],f[1],f[2],f[3]) for f in flows))}")
    for f, c in sorted(flows.items(), key=lambda x: -x[1])[:40]:
        print(" ", f, "x", c)
    print(f"ACK frames: {len(acks)}")
    for ac in acks[:10]:
        src, sport, dst, dport, payload = ac
        fr = gcloud.decode(payload)
        u = fr.head_union if fr else b""
        key = u[2:2 + u[1]] if len(u) >= 2 and u[0] == 2 else None
        print("  ACK", src, sport, "->", dst, dport, "cmd", hex(fr.header.cmd) if fr else "?",
              "union", u[:24].hex(), "key", key.hex() if key else None)


def reassemble(segs: list[tuple[int, bytes]]) -> bytes:
    segs = sorted(segs, key=lambda x: x[0])
    out = bytearray()
    cur = None
    for seq, payload in segs:
        if not payload:
            continue
        if cur is None:
            cur = seq
        if seq > cur:
            # gap: cannot merge; skip ahead
            cur = seq
        if seq + len(payload) <= cur:
            continue
        if seq < cur:
            payload = payload[cur - seq:]
        out += payload
        cur = seq + len(payload)
    return bytes(out)


def parse_frames(buf: bytes):
    """Return list of (offset, Frame, raw) scanning for TGCP magic boundaries."""
    out = []
    i = 0
    n = len(buf)
    while i + 21 <= n:
        j = buf.find(b"\x33\x66", i)
        if j < 0:
            break
        try:
            fr = gcloud.decode(buf[j:])
        except Exception:
            fr = None
        if fr is not None and fr.frame_len >= 21 and 1 <= fr.header.pack_version <= 16:
            # sanity: cmd should be a known/plausible cmd
            out.append((j, fr, buf[j:j + fr.frame_len]))
            i = j + fr.frame_len
        else:
            i = j + 1
    return out


def decode_pcap(path: str, out_prefix: str, forced_key: str = "") -> None:
    print("pass 1: finding TGCP flows...", flush=True)
    flow_set = set()
    for ts, src, sport, dst, dport, seq, flags, payload in iter_tcp_packets(path):
        cmd = is_tgcp_start(payload)
        if cmd is not None:
            flow_set.add((src, sport, dst, dport))
    print("flows:", flow_set, flush=True)
    if not flow_set:
        return
    ports = set()
    for f in flow_set:
        ports.add((f[0], f[1], f[2], f[3]))
    segs = collections.defaultdict(list)
    print("pass 2: collecting segments...", flush=True)
    for ts, src, sport, dst, dport, seq, flags, payload in iter_tcp_packets(path):
        if (src, sport, dst, dport) in ports and payload:
            segs[(src, sport, dst, dport)].append((seq, payload))
    os.makedirs(out_prefix, exist_ok=True)
    # group by unordered endpoint pair -> conversation
    convs = collections.defaultdict(dict)
    for (src, sport, dst, dport), lst in segs.items():
        a = (src, sport)
        b = (dst, dport)
        conv_key = tuple(sorted([a, b]))
        convs[conv_key][(src, sport, dst, dport)] = lst
    report = []
    for conv_key, dirs in convs.items():
        print("\n=== conversation", conv_key, "===", flush=True)
        # find server->client direction: the one whose stream starts with ACK/READY or contains ACK
        streams = {}
        for d, lst in dirs.items():
            buf = reassemble(lst)
            frames = parse_frames(buf)
            cmds = collections.Counter(CMD_NAMES.get(fr.header.cmd, hex(fr.header.cmd)) for _, fr, _ in frames)
            print(" dir", d, "bytes", len(buf), "frames", len(frames), dict(cmds), flush=True)
            streams[d] = (buf, frames)
        # pick server direction: has ACK/READY or DATA with encrypted flag
        srv_dir = None
        for d, (buf, frames) in streams.items():
            if any(fr.header.cmd == CMD_ACK for _, fr, _ in frames):
                srv_dir = d
                break
        if srv_dir is None:
            # heuristics: DATA frames whose header.encrypted != 0 -> server; or first payload differs
            for d, (buf, frames) in streams.items():
                if any(fr.header.cmd in (CMD_READY, CMD_AUTH_RSP) for _, fr, _ in frames):
                    srv_dir = d
                    break
        if srv_dir is None:
            for d, (buf, frames) in streams.items():
                if any(fr.header.cmd == CMD_DATA and fr.header.encrypted for _, fr, _ in frames):
                    srv_dir = d
                    break
        cli_dir = None
        for d in streams:
            if d != srv_dir:
                cli_dir = d
        print(" server_dir", srv_dir, "client_dir", cli_dir, flush=True)
        # extract key from server ACK or client SYN-less? ACK carries key.
        aes_key = None
        for d, (buf, frames) in streams.items():
            for _, fr, _ in frames:
                if fr.header.cmd == CMD_ACK:
                    u = fr.head_union
                    if len(u) >= 2 and u[0] == gcloud.KEY_MODE_STATIC:
                        kl = u[1]
                        if kl == 16 and len(u) >= 2 + kl:
                            aes_key = bytes(u[2:2 + kl])
                    print("  ACK union:", u[:32].hex(), "key_mode", u[0] if u else None, flush=True)
        if aes_key is None:
            # If SYN included key? no. Try to infer from either stream? skip
            print("  !! no AES key found in capture (connection handshake not captured?)", flush=True)
        if aes_key is None and forced_key:
            try:
                aes_key = bytes.fromhex(forced_key)
                print("  using forced key", aes_key.hex(), flush=True)
            except ValueError:
                pass
        msgs = []
        for d, (buf, frames) in streams.items():
            role = "S2C" if d == srv_dir else ("C2S" if d == cli_dir else "?")
            for off, fr, raw in frames:
                cmd = fr.header.cmd
                item = {"role": role, "dir": "->".join([f"{d[0]}:{d[1]}", f"{d[2]}:{d[3]}"]),
                        "cmd": CMD_NAMES.get(cmd, hex(cmd)), "enc": fr.header.encrypted,
                        "seq": fr.header.seq, "body_len": len(fr.body)}
                if cmd == CMD_DATA:
                    plain = None
                    if not fr.header.encrypted:
                        # Some directions send plaintext DATA; try direct first.
                        plain = fr.body
                    elif aes_key:
                        try:
                            plain = gcloud.decrypt(aes_key, fr.body)
                        except Exception as e:
                            item["err"] = f"decrypt: {e}"
                    if plain is not None:
                        gf, mode, perr = parse_game_payload(plain)
                        if gf is None and not fr.header.encrypted and aes_key:
                            # Fallback: some DATA frames are AES-encrypted without the flag.
                            try:
                                alt = gcloud.decrypt(aes_key, fr.body)
                                gf, mode, perr = parse_game_payload(alt)
                                if gf is not None:
                                    plain = alt
                            except Exception:
                                pass
                        if gf is not None:
                            item["type"] = gf.header_type
                            item["gseq"] = gf.seq_id
                            item["gbody"] = gf.body
                            if mode != "plain":
                                item["packed"] = mode
                        else:
                            item["err2"] = f"gameframe: {perr}"
                            item["plain"] = plain
                    else:
                        item["raw_body"] = fr.body[:80]
                msgs.append(item)
            # end frames
        # stats
        s2c = [m for m in msgs if m["role"] == "S2C" and "type" in m]
        c2s = [m for m in msgs if m["role"] == "C2S" and "type" in m]
        print(" S2C game msgs:", len(s2c), "types:", dict(collections.Counter(m["type"] for m in s2c)), flush=True)
        print(" C2S game msgs:", len(c2s), "types:", dict(collections.Counter(m["type"] for m in c2s)), flush=True)
        # save messages
        conv_name = f"{conv_key[0][0]}_{conv_key[0][1]}__{conv_key[1][0]}_{conv_key[1][1]}".replace(":", "_")
        jpath = os.path.join(out_prefix, f"{conv_name}.json")
        with open(jpath, "w", encoding="utf-8") as fh:
            json.dump([{k: (v.hex() if isinstance(v, (bytes, bytearray)) else v) for k, v in m.items()} for m in msgs], fh, ensure_ascii=False, indent=1)
        print(" saved", jpath, flush=True)
        for m in msgs:
            if m["role"] == "S2C" and m.get("type") in (552, 109, 994, 995, 1415, 695, 696, 116, 991, 937, 935, 2302, 2303):
                print("  S2C type", m.get("type"), "len", m.get("body_len"), "gseq", m.get("gseq"), flush=True)
        report.append({"conv": conv_name, "key": aes_key.hex() if aes_key else None,
                       "s2c_types": dict(collections.Counter(m["type"] for m in s2c)),
                       "c2s_types": dict(collections.Counter(m["type"] for m in c2s))})
    with open(os.path.join(out_prefix, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pcap")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--decode", action="store_true")
    ap.add_argument("--out", default="analysis/official_capture")
    ap.add_argument("--key", default="", help="hex AES key (when the pcap lacks the handshake ACK)")
    args = ap.parse_args()
    if args.scan or not args.decode:
        scan(args.pcap)
    if args.decode:
        decode_pcap(args.pcap, args.out, args.key)


if __name__ == "__main__":
    main()
