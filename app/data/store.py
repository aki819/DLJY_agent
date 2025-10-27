import time
import uuid
from typing import Any, Dict, List, Optional


class _InMemoryStore:
    def __init__(self, ttl_seconds: int = 3600, max_rows: int = 5_000_000) -> None:
        self._data: Dict[str, Dict[str, Any]] = {}
        self.ttl = ttl_seconds
        self.max_rows = max_rows

    def put(self, rows: List[Dict[str, Any]]) -> str:
        if rows is None:
            rows = []
        if len(rows) > self.max_rows:
            # cap to avoid OOM; still allow retrieval
            rows = rows[: self.max_rows]
        ref = uuid.uuid4().hex
        self._data[ref] = {"rows": rows, "ts": time.time()}
        return ref

    def get(self, ref: str) -> Optional[List[Dict[str, Any]]]:
        item = self._data.get(ref)
        if not item:
            return None
        if time.time() - item["ts"] > self.ttl:
            del self._data[ref]
            return None
        return item["rows"]

    def cleanup(self) -> None:
        now = time.time()
        expired = [k for k, v in self._data.items() if now - v["ts"] > self.ttl]
        for k in expired:
            del self._data[k]


GlobalDataStore = _InMemoryStore()


