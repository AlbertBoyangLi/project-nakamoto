"""Make the repository root importable so `import nakamoto` works under a
bare `pytest` invocation (CI), not only `python -m pytest`."""

import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
