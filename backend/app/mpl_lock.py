"""Process-wide re-entrant lock serializing Matplotlib Agg/FreeType calls across FastAPI worker threads."""

from __future__ import annotations

import threading

MPL_LOCK = threading.RLock()
