"""Loading challenge curves and target points from the ``data/`` directory.

The JSON files under ``data/`` are the single source of truth for the curve
parameters. Keeping them as data (rather than hard-coded constants) makes it
easy to correct a transcription, drop in a reduced-size practice curve, or
add a new challenge without touching code.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .curve import Curve, Point

# data/ lives at the repository root, two levels up from this file.
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _to_int(value: str | int) -> int:
    """Parse an int from JSON, accepting ``"0x..."`` hex or decimal."""
    if isinstance(value, int):
        return value
    value = value.strip().replace(" ", "")
    return int(value, 16) if value.lower().startswith("0x") else int(value)


@dataclass
class Target:
    """A challenge target: the public point ``Q`` whose log we want."""

    label: str
    Q: Point


@dataclass
class ChallengeCurve:
    """A loaded challenge: the curve, its metadata, and the target point."""

    curve: Curve
    target: Target
    nominal_classical_security_bits: int
    source_verified: bool
    field_bits: int

    @property
    def name(self) -> str:
        return self.curve.name


def _find(name: str) -> Path | None:
    """Locate a curve JSON by stem, searching data/ then data/practice/."""
    direct = DATA_DIR / f"{name}.json"
    if direct.exists():
        return direct
    nested = DATA_DIR / "practice" / f"{name}.json"
    if nested.exists():
        return nested
    return None


def load(name: str) -> ChallengeCurve:
    """Load a challenge curve by file stem, e.g. ``load("secp256k1")``."""
    path = _find(name)
    if path is None:
        names = ", ".join(available())
        raise FileNotFoundError(
            f"no challenge named {name!r}; available: {names}"
        )
    spec = json.loads(path.read_text())

    curve = Curve(
        p=_to_int(spec["p"]),
        a=_to_int(spec["a"]),
        b=_to_int(spec["b"]),
        gx=_to_int(spec["Gx"]),
        gy=_to_int(spec["Gy"]),
        n=_to_int(spec["n"]),
        h=_to_int(spec.get("h", 1)),
        name=spec["name"],
    )
    tspec = spec["target"]
    target = Target(
        label=tspec["label"],
        Q=Point(_to_int(tspec["Qx"]), _to_int(tspec["Qy"])),
    )
    return ChallengeCurve(
        curve=curve,
        target=target,
        nominal_classical_security_bits=int(
            spec.get("nominal_classical_security_bits", 0)
        ),
        source_verified=bool(spec.get("source_verified", False)),
        field_bits=int(spec.get("field_bits", 0)),
    )


def available(include_practice: bool = False) -> list[str]:
    """Return the names of challenge curves shipped in ``data/``.

    Practice curves under ``data/practice/`` are excluded unless
    ``include_practice`` is set, so the main ``list`` stays focused on the
    real targets.
    """
    names = [p.stem for p in DATA_DIR.glob("*.json")]
    if include_practice:
        names += [p.stem for p in (DATA_DIR / "practice").glob("*.json") if p.stem != "index"]
    return sorted(names)
