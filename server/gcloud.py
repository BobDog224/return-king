"""GCloud 0x3366 ("legacy") TGCP transport used by the game's net connector.

The wire format was cross-checked against:

* The client's first SYN captured from the running emulator (pack_version 11,
  protocol version 12, key_mode 2 = static AES key, enc_method 3 = AES-128-CBC).
* The public clean-room implementation in w3ngzv/pubg-revival-server
  (wire/src/legacy.rs, GPL-2.0) and the public TGCP write-up by lsj9383.

A frame is::

    u16 magic(0x3366) | u16 pack_version | u16 version | u16 cmd
    u8  encrypted/dir | u32 seq | u32 header_len | u32 body_len
    <head_union: header_len - 21 bytes> <body: body_len bytes>

With key_mode=2 the server returns a random 16-byte AES-128 key in the ACK
union and encrypts/decrypts bodies using AES-128-CBC with IV 00..0f and the
TSF4G padding scheme (plaintext || random || "tsf4g" || pad).
"""

from __future__ import annotations

import os
import struct
from dataclasses import dataclass
from typing import Any

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


MAGIC = 0x3366
MAGIC_BYTES = b"\x33\x66"
HEADER_LEN = 21
MAX_PACK_VERSION = 16  # client currently sends 11; the known format is 1..10+
MAX_HEADER_LEN = 64 * 1024
MAX_BODY_LEN = 4 * 1024 * 1024

CMD_SYN = 0x1001
CMD_ACK = 0x1002
CMD_AUTH_REQ = 0x2001
CMD_AUTH_RSP = 0x2002
CMD_WAIT = 0x3002
CMD_READY = 0x6002  # bingo
CMD_DATA = 0x4013
CMD_STOP = 0x5001
CMD_HEARTBEAT = 0x9001

KEY_MODE_NONE = 0
KEY_MODE_STATIC = 2
KEY_MODE_DH = 3
ENC_NONE = 0
ENC_AES128 = 3

KEY_LEN = 16
BLOCK = 16
PAD_MARK = b"tsf4g"
IV = bytes(range(16))


class GcpError(Exception):
    pass


class NeedMore(Exception):
    pass


@dataclass
class Header:
    pack_version: int
    version: int
    cmd: int
    encrypted: int
    seq: int


@dataclass
class Frame:
    header: Header
    head_union: bytes
    body: bytes
    frame_len: int


@dataclass
class Ident:
    raw: bytes
    unk_f0: int
    kind: int
    value: bytes | int | None
    tail: bytes
    rest: bytes

    def as_text(self) -> str:
        if self.kind == 3 and isinstance(self.value, (bytes, bytearray)):
            return bytes(self.value).decode("utf-8", "replace")
        return repr(self.value)


@dataclass
class Syn:
    key_mode: int
    enc_method: int
    service_id: int
    client_type: int
    ident: Ident
    raw: bytes


def _be16(b: bytes, at: int) -> int:
    return struct.unpack_from(">H", b, at)[0]


def _be32(b: bytes, at: int) -> int:
    return struct.unpack_from(">I", b, at)[0]


def decode(buf: bytes) -> Frame | None:
    """Decode the first complete frame, or None when more bytes are needed."""
    if len(buf) < 2:
        return None
    if buf[:2] != MAGIC_BYTES:
        raise GcpError("bad legacy TGCP magic")
    if len(buf) < HEADER_LEN:
        return None
    pack_version = _be16(buf, 2)
    if not 1 <= pack_version <= MAX_PACK_VERSION:
        raise GcpError(f"unsupported pack version {pack_version}")
    version = _be16(buf, 4)
    cmd = _be16(buf, 6)
    encrypted = buf[8]
    seq = _be32(buf, 9)
    header_len = _be32(buf, 13)
    body_len = _be32(buf, 17)
    if header_len < HEADER_LEN or header_len > MAX_HEADER_LEN:
        raise GcpError(f"bad header length {header_len}")
    if body_len > MAX_BODY_LEN:
        raise GcpError(f"body too large {body_len}")
    frame_len = header_len + body_len
    if len(buf) < frame_len:
        return None
    return Frame(
        Header(pack_version, version, cmd, encrypted, seq),
        bytes(buf[HEADER_LEN:header_len]),
        bytes(buf[header_len:frame_len]),
        frame_len,
    )


def encode(header: Header, head_union: bytes, body: bytes) -> bytes:
    header_len = HEADER_LEN + len(head_union)
    if header_len > MAX_HEADER_LEN or len(body) > MAX_BODY_LEN:
        raise GcpError("frame too large")
    return (
        MAGIC_BYTES
        + struct.pack(
            ">HHHBIII",
            header.pack_version,
            header.version,
            header.cmd,
            header.encrypted,
            header.seq,
            header_len,
            len(body),
        )
        + head_union
        + body
    )


def _u16(b: bytes, pos: int) -> tuple[int, int]:
    if pos + 2 > len(b):
        raise GcpError("truncated u16")
    return _be16(b, pos), pos + 2


def _u32(b: bytes, pos: int) -> tuple[int, int]:
    if pos + 4 > len(b):
        raise GcpError("truncated u32")
    return _be32(b, pos), pos + 4


def parse_syn(frame: Frame) -> Syn:
    u = frame.head_union
    pos = 0
    if not u:
        raise GcpError("empty SYN union")
    key_mode = u[0]
    pos = 1
    if key_mode >= KEY_MODE_DH:
        raise GcpError(f"unsupported DH key mode {key_mode}")
    if pos >= len(u):
        raise GcpError("missing enc_method")
    enc_method = u[pos]
    pos += 1
    service_id, pos = _u32(u, pos)
    client_type, pos = _u32(u, pos)
    # TSF4GSmallAccount-ish: u16 unk, u8 kind, value, u64 tail
    if pos + 3 > len(u):
        raise GcpError("truncated ident")
    ident_start = pos
    unk_f0 = _be16(u, pos)
    kind = u[pos + 2]
    pos += 3
    value: bytes | int | None = None
    if kind == 1:
        value, pos = _u32(u, pos)
    elif kind == 2:
        if pos + 8 > len(u):
            raise GcpError("truncated u64 ident")
        value = int.from_bytes(u[pos : pos + 8], "big")
        pos += 8
    elif kind == 3:
        ln, pos = _u32(u, pos)
        if ln == 0 or ln > 0x100 or pos + ln > len(u):
            raise GcpError("bad ident string length")
        raw = u[pos : pos + ln]
        pos += ln
        if raw[-1] != 0 or b"\x00" in raw[:-1]:
            raise GcpError("bad ident string terminator")
        value = raw[:-1]
    else:
        raise GcpError(f"bad ident kind {kind}")
    if pos + 8 > len(u):
        raise GcpError("truncated ident tail")
    tail = u[pos : pos + 8]
    pos += 8
    # Version 12 adds two trailing bytes to the SYN union; keep them opaque.
    rest = u[pos:]
    raw = u[ident_start:pos]
    return Syn(
        key_mode=key_mode,
        enc_method=enc_method,
        service_id=service_id,
        client_type=client_type,
        ident=Ident(raw=raw, unk_f0=unk_f0, kind=kind, value=value, tail=tail, rest=rest),
        raw=u,
    )


def pad_len(n: int) -> int:
    r = n % BLOCK
    if r < BLOCK - len(PAD_MARK):
        return BLOCK - r
    return 2 * BLOCK - r


def _aes(key: bytes, encrypt: bool) -> Any:
    cipher = Cipher(algorithms.AES(key), modes.CBC(IV))
    return cipher.encryptor() if encrypt else cipher.decryptor()


def encrypt(key: bytes, plain: bytes, *, filler: bytes | None = None) -> bytes:
    """AES-128-CBC + TSF4G padding.  Empty plaintext is not valid here."""
    if not plain:
        raise GcpError("empty plaintext cannot be encrypted with tsf4g padding")
    pad = pad_len(len(plain))
    random_len = pad - len(PAD_MARK) - 1
    if filler is None:
        rand = os.urandom(random_len)
    else:
        rand = (filler * ((random_len // max(1, len(filler))) + 1))[:random_len]
    block = plain + rand + PAD_MARK + bytes([pad])
    enc = _aes(key, True)
    return enc.update(block) + enc.finalize()


def decrypt(key: bytes, ciphertext: bytes) -> bytes:
    if not ciphertext or len(ciphertext) % BLOCK:
        raise GcpError("encrypted body length is not a positive multiple of 16")
    dec = _aes(key, False)
    out = dec.update(ciphertext) + dec.finalize()
    pad = out[-1]
    if pad > len(out):
        raise GcpError("invalid tsf4g padding length")
    mark_at = len(out) - 1 - len(PAD_MARK)
    if mark_at < 0 or out[mark_at : len(out) - 1] != PAD_MARK:
        raise GcpError("tsf4g padding marker missing")
    plain_len = len(out) - pad
    if plain_len <= 0 or pad_len(plain_len) != pad:
        raise GcpError("non-canonical tsf4g padding")
    return out[:plain_len]


def ack_union(pack_version: int, key: bytes | None) -> bytes:
    """ACK union: key_mode, key_len, key, then compression fields (v>=5)."""
    if key is None:
        out = bytes([KEY_MODE_NONE])
    else:
        out = bytes([KEY_MODE_STATIC, len(key)]) + key
    if pack_version >= 5:
        # compression method (0=none), threshold, reserved
        out += bytes([0]) + struct.pack(">II", 0, 0)
    return out


def auth_rsp_body(pack_version: int, ident: Ident) -> bytes:
    """Echo the account identity, followed by empty token blocks."""
    b = bytearray(ident.raw)
    b += struct.pack(">H", 0)  # token type
    b += struct.pack(">H", 0) + struct.pack(">I", 0)
    b += struct.pack(">H", 0) + struct.pack(">I", 0)
    b += struct.pack(">H", 0)
    b += struct.pack(">H", 0)
    return bytes(b)


def ready_body(pack_version: int) -> bytes:
    """Bingo / ready body: relay info + compression fields for newer versions."""
    v = min(pack_version, 9)
    b = bytearray(4 + 16)
    if v == 9:
        b += struct.pack(">Q", 0)
    if v >= 8:
        b += bytes([0]) + struct.pack(">I", 0)
    # GCloud 2.25 / pack_version 11+ appends 32 more zero bytes after the
    # version-10 layout.  Without them the 1.28 client fails to unpack READY
    # ("tdr unpack failed").  CFDG_TGCP_READY_EXTRA can override for testing.
    extra = int(os.environ.get("CFDG_TGCP_READY_EXTRA", "32"))
    if pack_version >= 11 and extra > 0:
        b += bytes(extra)
    return bytes(b)


def data_union(pack_version: int) -> bytes:
    """DATA union: compression flag + route fields for newer versions."""
    u = bytearray([0])
    if pack_version >= 9:
        u += bytes([0, 0])
    if pack_version >= 10:
        u += bytes([0])
    return bytes(u)


class LegacySession:
    """Server side of the 0x3366 TGCP handshake for one client connection."""

    def __init__(
        self,
        frame: Frame,
        syn: Syn,
        *,
        key: bytes | None = None,
        seq_start: int = 0,
        ack_body_mode: str = "empty",
    ) -> None:
        self.pack_version = frame.header.pack_version
        self.version = frame.header.version
        self.syn = syn
        self.seq = seq_start
        self.key = key or (os.urandom(KEY_LEN) if syn.enc_method == ENC_AES128 else None)
        self.ack_body_mode = ack_body_mode
        self.ready_sent = False
        self.auth_sent = False

    def _next_seq(self) -> int:
        seq = self.seq
        self.seq = (self.seq + 1) & 0xFFFFFFFF
        return seq

    def frame(self, cmd: int, head_union: bytes, body: bytes, *, encrypted: int = 0) -> bytes:
        header = Header(self.pack_version, self.version, cmd, encrypted, self._next_seq())
        return encode(header, head_union, body)

    def ack(self) -> bytes:
        union = ack_union(self.pack_version, self.key)
        if self.ack_body_mode == "empty":
            return self.frame(CMD_ACK, union, b"")
        # Some real TConnd builds put an encrypted 3-byte success code in the
        # ACK body.  Kept as an option for interoperability tests.
        if self.key is None:
            return self.frame(CMD_ACK, union, b"\x00\x00\x00")
        return self.frame(CMD_ACK, union, encrypt(self.key, b"\x00\x00\x00"))

    def auth_rsp(self) -> bytes:
        body = auth_rsp_body(self.pack_version, self.syn.ident)
        self.auth_sent = True
        return self.frame(CMD_AUTH_RSP, b"", body)

    def ready(self) -> bytes:
        body = ready_body(self.pack_version)
        self.ready_sent = True
        return self.frame(CMD_READY, b"", body)

    def data(self, payload: bytes, *, prefix_seq: bool = False) -> bytes:
        union = data_union(self.pack_version)
        seq = self._next_seq()
        body = (struct.pack(">I", seq) + payload) if prefix_seq else payload
        header = Header(self.pack_version, self.version, CMD_DATA, 0, seq)
        return encode(header, union, body)

    def open(self, body: bytes) -> bytes:
        """Decrypt an inbound client body (empty body stays empty)."""
        if not body:
            return b""
        if self.syn.enc_method == ENC_NONE or self.key is None:
            return body
        if self.syn.enc_method == ENC_AES128:
            return decrypt(self.key, body)
        raise GcpError(f"unsupported enc_method {self.syn.enc_method}")
