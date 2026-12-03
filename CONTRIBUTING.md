# Contributing to Project Nakamoto

This is a public, reproducible cryptanalysis log. Contributions that make the
work more correct, faster, or better documented are welcome.

## Ground rules

1. **Correctness is non-negotiable.** Any new attack or optimisation must come
   with tests that recover a *known* discrete log on a small curve, checked
   against the pure-Python reference in `nakamoto/`.
2. **No magic.** Do not claim a result the mathematics does not support. A
   speed-up is a speed-up; it is not a break. Infeasibility, proven cleanly,
   is a valid and valued result.
3. **Measure it.** Performance claims need a reproducible benchmark and a note
   on the hardware.
4. **Document the trail.** Material work gets a dated entry in
   `docs/devlog/`, including what failed.

## Development setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

The runtime core must stay **dependency-free**. Optional accelerators
(`gmpy2`, compiled cores, GPU) belong behind clean fallbacks so the plain
Python path always works and always matches.

## Before you open a PR

- [ ] `pytest -q` is green.
- [ ] `python scripts/verify_points.py --check-order` still passes for any
      curve you touched.
- [ ] New algorithms have known-answer tests on small curves.
- [ ] A dev-log entry describes the change and any measurements.

## Working on the parameters

`data/*.json` is the single source of truth. If you correct a transcription,
flip `source_verified` to `true` only once
`scripts/verify_points.py <curve> --check-order` passes for that curve.

## Scope

This project targets the public K1 challenge points only. Please do not submit
anything aimed at third parties' keys or that relies on non-public data.
