"""
Bootstrap: make the packages/ai engine importable.

The AI engine lives at packages/ai/src and exposes top-level modules
(eligibility, schemas, knowledge, ...). We prepend that directory to sys.path
once, at import time, so the rest of the API can simply do
`from eligibility.engine.eligibility_engine import EligibilityEngine`.
"""
from __future__ import annotations

import sys
from pathlib import Path

# apps/api/src/bootstrap.py -> repo root is parents[3]
_REPO_ROOT = Path(__file__).resolve().parents[3]
_AI_SRC = _REPO_ROOT / "packages" / "ai" / "src"

if _AI_SRC.is_dir():
    p = str(_AI_SRC)
    if p not in sys.path:
        sys.path.insert(0, p)
else:  # pragma: no cover - defensive
    raise RuntimeError(f"AI engine source not found at {_AI_SRC}")

AI_SRC_PATH = str(_AI_SRC)
REPO_ROOT = str(_REPO_ROOT)
