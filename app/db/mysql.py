from typing import Any, Dict, Generator, Iterable, List
import pymysql

from app.core.config import settings


def get_connection():
    cfg = settings.mysql
    conn = pymysql.connect(
        host=cfg.get("host"),
        port=int(cfg.get("port", 3306)),
        user=cfg.get("user"),
        password=cfg.get("password"),
        database=cfg.get("database"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        read_timeout=int(cfg.get("read_timeout", 180)),
        connect_timeout=int(cfg.get("connect_timeout", 10)),
        autocommit=True,
    )
    return conn


def _is_safe_select(sql: str) -> bool:
    s = sql.strip().lower()
    if not s.startswith("select"):
        return False
    forbidden = [" insert ", " update ", " delete ", " drop ", " alter ", " create "]
    return not any(k in s for k in forbidden)


def query_iter(sql: str, chunk_size: int = None) -> Generator[List[Dict[str, Any]], None, None]:
    if not _is_safe_select(sql):
        raise ValueError("SQL not safe")
    chunk = chunk_size or int(settings.fetch_chunk_size)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            while True:
                rows = cur.fetchmany(chunk)
                if not rows:
                    break
                yield rows


def query_all(sql: str, limit_rows: int = None) -> List[Dict[str, Any]]:
    collected: List[Dict[str, Any]] = []
    for part in query_iter(sql):
        collected.extend(part)
        if limit_rows is not None and len(collected) >= limit_rows:
            return collected[:limit_rows]
    return collected


