"""Small protobuf wire helpers (no third-party protobuf runtime required)."""

from __future__ import annotations

import struct
from typing import Any, Iterable


def varint(value: int) -> bytes:
    if value < 0:
        value &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def vint(field: int, value: int) -> bytes:
    return varint((field << 3) | 0) + varint(value)


def boolean(field: int, value: bool) -> bytes:
    return vint(field, 1 if value else 0)


def bytes_field(field: int, value: bytes) -> bytes:
    return varint((field << 3) | 2) + varint(len(value)) + value


def string(field: int, value: str) -> bytes:
    return bytes_field(field, value.encode("utf-8"))


def message(field: int, value: bytes) -> bytes:
    return bytes_field(field, value)


def double(field: int, value: float) -> bytes:
    """Fixed64 (wire type 1) little-endian double."""
    return varint((field << 3) | 1) + struct.pack("<d", value)


def float32(field: int, value: float) -> bytes:
    """Fixed32 (wire type 5) little-endian float."""
    return varint((field << 3) | 5) + struct.pack("<f", value)


def packed_varints(field: int, values: Iterable[int]) -> bytes:
    payload = b"".join(varint(v) for v in values)
    return bytes_field(field, payload)


def read_varint(buf: bytes, pos: int) -> tuple[int, int]:
    shift = 0
    value = 0
    while True:
        if pos >= len(buf):
            raise ValueError("truncated varint")
        b = buf[pos]
        pos += 1
        value |= (b & 0x7F) << shift
        if not b & 0x80:
            return value, pos
        shift += 7
        if shift > 70:
            raise ValueError("varint too long")


def parse(buf: bytes) -> list[tuple[int, int, Any]]:
    """Return [(field_number, wire_type, value)] for a protobuf message."""
    out: list[tuple[int, int, Any]] = []
    pos = 0
    while pos < len(buf):
        key, pos = read_varint(buf, pos)
        field, wire = key >> 3, key & 7
        if wire == 0:
            value, pos = read_varint(buf, pos)
        elif wire == 1:
            if pos + 8 > len(buf):
                raise ValueError("truncated fixed64")
            value = buf[pos : pos + 8]
            pos += 8
        elif wire == 2:
            ln, pos = read_varint(buf, pos)
            if pos + ln > len(buf):
                raise ValueError("truncated bytes")
            value = buf[pos : pos + ln]
            pos += ln
        elif wire == 5:
            if pos + 4 > len(buf):
                raise ValueError("truncated fixed32")
            value = buf[pos : pos + 4]
            pos += 4
        else:
            raise ValueError(f"unsupported wire type {wire}")
        out.append((field, wire, value))
    return out


def as_dict(buf: bytes) -> dict[int, list[Any]]:
    result: dict[int, list[Any]] = {}
    for field, _wire, value in parse(buf):
        result.setdefault(field, []).append(value)
    return result


def first_varint(fields: dict[int, list[Any]], field: int, default: int = 0) -> int:
    values = fields.get(field)
    return int(values[0]) if values else default


def first_bytes(fields: dict[int, list[Any]], field: int) -> bytes | None:
    values = fields.get(field)
    return bytes(values[0]) if values else None
