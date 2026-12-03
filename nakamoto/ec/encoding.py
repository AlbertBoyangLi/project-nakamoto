"""SEC1 point encoding/decoding.

The K1 target `Q` is, in effect, a public key: a curve point. Standards (SEC1)
encode points either uncompressed (`04 || X || Y`) or compressed
(`02/03 || X`, the leading byte carrying the parity of `Y`). Supporting both
lets the toolkit ingest points in the form they are usually published and emit
them for interop with other tools (OpenSSL, libsecp256k1, Sage).

Decoding a compressed point exercises the same `lift_x` square-root machinery
that repaired the qsecp1024k1 generator.
"""

from __future__ import annotations

from .curve import Curve, Point


def _field_bytes(curve: Curve) -> int:
    return (curve.p.bit_length() + 7) // 8


def encode_point(curve: Curve, point: Point, compressed: bool = True) -> bytes:
    """Encode a point per SEC1. The point at infinity encodes as a single 0x00."""
    if point.is_infinity:
        return b"\x00"
    size = _field_bytes(curve)
    x = point.x.to_bytes(size, "big")
    if compressed:
        prefix = 0x03 if (point.y & 1) else 0x02
        return bytes([prefix]) + x
    y = point.y.to_bytes(size, "big")
    return b"\x04" + x + y


def decode_point(curve: Curve, data: bytes) -> Point:
    """Decode a SEC1-encoded point and verify it lies on the curve."""
    if len(data) == 1 and data[0] == 0x00:
        return Point(None, None)
    size = _field_bytes(curve)
    prefix = data[0]
    if prefix == 0x04:
        if len(data) != 1 + 2 * size:
            raise ValueError("bad uncompressed point length")
        x = int.from_bytes(data[1 : 1 + size], "big")
        y = int.from_bytes(data[1 + size :], "big")
        pt = Point(x, y)
        if not curve.is_on_curve(pt):
            raise ValueError("decoded point is not on the curve")
        return pt
    if prefix in (0x02, 0x03):
        if len(data) != 1 + size:
            raise ValueError("bad compressed point length")
        x = int.from_bytes(data[1:], "big")
        pt = curve.lift_x(x, odd=(prefix == 0x03))
        if pt is None:
            raise ValueError("compressed x has no corresponding point")
        return pt
    raise ValueError(f"unknown SEC1 prefix {prefix:#x}")


def encode_hex(curve: Curve, point: Point, compressed: bool = True) -> str:
    return encode_point(curve, point, compressed).hex()


def decode_hex(curve: Curve, hexstr: str) -> Point:
    return decode_point(curve, bytes.fromhex(hexstr.removeprefix("0x")))
