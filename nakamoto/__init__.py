"""Project Nakamoto -- tooling for the K1 classical cryptographic challenge.

Project Nakamoto is an open, honest attempt at the K1 challenge: recover the
private scalar ``d`` with ``Q = d*G`` on ``secp256k1`` (128-bit nominal
security) and on the synthetic ``qsecp1024k1`` curve (512-bit nominal
security), using only classical computation and our own software.

The package is organised as:

* :mod:`nakamoto.ec`       -- finite fields, curves, point arithmetic, params
* :mod:`nakamoto.attacks`  -- BSGS, Pollard's rho, Pohlig-Hellman
* :mod:`nakamoto.analysis` -- feasibility and cost estimates

Nothing here is a shortcut around the mathematics. The discrete-log problem
on these curves is believed to require work on the order of the square root
of the group size; this code implements the best *generic* classical methods
correctly, measures them, and documents exactly how far they get.
"""

__version__ = "0.2.0"
