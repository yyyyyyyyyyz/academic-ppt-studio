"""Lightweight Daily 4-Stage Conversion Funnel Counter (Academic Studio v6.1).

Tracks only 4 privacy-safe aggregate daily counts (zero PII):
1. `home_visit`
2. `open_studio_or_import`
3. `click_export`
4. `click_get_code`
"""

from __future__ import annotations

import datetime
import json
import threading
from pathlib import Path
from typing import Dict, List


VALID_FUNNEL_EVENTS = (
    "home_visit",
    "open_studio_or_import",
    "click_export",
    "click_get_code",
)

_LOCK = threading.Lock()


class FunnelTracker:
    def __init__(self, stats_path: Path) -> None:
        self.stats_path = Path(stats_path)
        self.stats_path.parent.mkdir(parents=True, exist_ok=True)

    def _load_unlocked(self) -> Dict[str, Dict[str, int]]:
        if not self.stats_path.is_file():
            return {}
        try:
            raw = json.loads(self.stats_path.read_text(encoding="utf-8"))
            return raw if isinstance(raw, dict) else {}
        except Exception:
            return {}

    def _save_unlocked(self, data: Dict[str, Dict[str, int]]) -> None:
        tmp = self.stats_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.stats_path)

    def record(self, event: str) -> Dict[str, int]:
        ev = (event or "").strip()
        if ev not in VALID_FUNNEL_EVENTS:
            return {}
        day = datetime.date.today().isoformat()
        with _LOCK:
            data = self._load_unlocked()
            bucket = data.setdefault(day, {k: 0 for k in VALID_FUNNEL_EVENTS})
            bucket[ev] = int(bucket.get(ev, 0)) + 1
            # Retain recent 90 days cleanly
            if len(data) > 90:
                for old_k in sorted(data.keys())[:-90]:
                    data.pop(old_k, None)
            self._save_unlocked(data)
            return dict(bucket)

    def summary(self, days: int = 14) -> Dict[str, object]:
        with _LOCK:
            data = self._load_unlocked()
        keys = sorted(data.keys(), reverse=True)[: max(1, min(90, days))]
        daily: List[Dict[str, object]] = []
        totals = {k: 0 for k in VALID_FUNNEL_EVENTS}
        for d in keys:
            row = {k: int(data[d].get(k, 0)) for k in VALID_FUNNEL_EVENTS}
            for k in VALID_FUNNEL_EVENTS:
                totals[k] += row[k]
            daily.append({"date": d, **row})
        return {"totals": totals, "daily": daily}
