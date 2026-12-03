"""Multiprocess distinguished-points runner: correctness and checkpointing."""

import json
from pathlib import Path

import pytest

from nakamoto.attacks.dp_parallel import ParallelDPSolver
from nakamoto.ec import load

PRACTICE = Path(__file__).resolve().parents[1] / "data" / "practice"


def _known(bits: int) -> int:
    return int(json.loads((PRACTICE / f"practice-{bits}.json").read_text())["known_d"], 16)


@pytest.mark.parametrize("bits", [16, 18])
def test_parallel_recovers_known_log(bits):
    c = load(f"practice-{bits}")
    theta = max(4, c.curve.n.bit_length() // 2 - 2)
    solver = ParallelDPSolver(c.curve, c.target.Q, theta_bits=theta, processes=2,
                              max_walk=1 << 14)
    d = solver.solve(rounds=400, steps_per_round=8000)
    assert d == _known(bits)


def test_checkpoint_roundtrip(tmp_path):
    c = load("practice-16")
    ckpt = tmp_path / "dp.json"
    theta = max(4, c.curve.n.bit_length() // 2 - 2)
    solver = ParallelDPSolver(c.curve, c.target.Q, theta_bits=theta, processes=2,
                              max_walk=1 << 14, checkpoint=str(ckpt))
    d = solver.solve(rounds=400, steps_per_round=8000)
    assert d == _known(16)
    assert ckpt.exists()
    # The checkpoint is valid JSON of [x, y, a, b] rows.
    rows = json.loads(ckpt.read_text())
    assert isinstance(rows, list)
    if rows:
        assert len(rows[0]) == 4
