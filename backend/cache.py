"""
Very small file-based cache used to avoid hammering slow/unreliable
external government APIs during the hackathon.

Design goals (per project rules):
- Simple. No database, no background eviction thread.
- Lives entirely under data/cache/, clearly separated from source code.
- NEVER stores credentials -- callers must only pass already-normalized,
  public response data into `set()`.
- Cache entries expire after a configurable TTL (default 15 minutes for
  weather data, since IMD forecasts do not change second-to-second).

This is intentionally NOT a general-purpose caching library.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Optional

DEFAULT_CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"
DEFAULT_TTL_SECONDS = 15 * 60  # 15 minutes


class SimpleFileCache:
    """A minimal JSON-file cache with TTL, keyed by a caller-supplied string."""

    def __init__(self, cache_dir: Path = DEFAULT_CACHE_DIR, ttl_seconds: int = DEFAULT_TTL_SECONDS):
        self.cache_dir = Path(cache_dir)
        self.ttl_seconds = ttl_seconds
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path_for(self, key: str) -> Path:
        safe_key = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in key)
        return self.cache_dir / f"{safe_key}.json"

    def get(self, key: str) -> Optional[Any]:
        path = self._path_for(key)
        if not path.exists():
            return None
        try:
            with path.open("r", encoding="utf-8") as f:
                envelope = json.load(f)
        except (json.JSONDecodeError, OSError):
            # Corrupt cache entry -- treat as a miss rather than crashing.
            return None

        cached_at = envelope.get("cached_at", 0)
        if (time.time() - cached_at) > self.ttl_seconds:
            return None  # expired

        return envelope.get("data")

    def set(self, key: str, data: Any) -> None:
        path = self._path_for(key)
        envelope = {"cached_at": time.time(), "data": data}
        tmp_path = path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as f:
            json.dump(envelope, f, ensure_ascii=False)
        tmp_path.replace(path)

    def clear(self, key: Optional[str] = None) -> None:
        if key is not None:
            path = self._path_for(key)
            if path.exists():
                path.unlink()
            return
        for f in self.cache_dir.glob("*.json"):
            f.unlink()
