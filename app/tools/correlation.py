from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import math

try:  # optional fast path
    from scipy.stats import kendalltau as scipy_kendalltau  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    scipy_kendalltau = None

from app.data.store import GlobalDataStore
from app.db.mysql import query_all
from app.tools.base import Tool


class CorrelationArgs(BaseModel):
    data_ref: Optional[str] = Field(default=None, description="输入数据引用；与 sql 二选一")
    sql: Optional[str] = Field(default=None, description="SELECT 语句；与 data_ref 二选一")
    columns: List[str] = Field(default_factory=list, description="进行相关性计算的列名；留空则自动选择数值列")


def _calc_pearson(xs: List[float], ys: List[float]) -> float:
    n = min(len(xs), len(ys))
    if n == 0:
        return float('nan')
    x = xs[:n]
    y = ys[:n]
    mx = sum(x) / n
    my = sum(y) / n
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    denx = math.sqrt(sum((a - mx) ** 2 for a in x))
    deny = math.sqrt(sum((b - my) ** 2 for b in y))
    if denx == 0 or deny == 0:
        return float('nan')
    return num / (denx * deny)


def _rankdata_avg(values: List[float]) -> List[float]:
    # average ranks for ties
    indexed = list(enumerate(values))
    indexed.sort(key=lambda t: t[1])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        # average rank from i..j (1-based ranks)
        avg_rank = (i + 1 + j + 1) / 2.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def _calc_spearman(xs: List[float], ys: List[float]) -> float:
    n = min(len(xs), len(ys))
    if n == 0:
        return float('nan')
    rx = _rankdata_avg(xs[:n])
    ry = _rankdata_avg(ys[:n])
    return _calc_pearson(rx, ry)


def _calc_kendall_tau_a(xs: List[float], ys: List[float], max_n: int = 5000) -> float:
    # naive O(n^2) tau-a (ignoring ties). For large n, cap to first max_n values.
    n = min(len(xs), len(ys))
    if n == 0:
        return float('nan')
    if n > max_n:
        n = max_n
        xs = xs[:n]
        ys = ys[:n]
    concordant = 0
    discordant = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx = xs[i] - xs[j]
            dy = ys[i] - ys[j]
            prod = dx * dy
            if prod > 0:
                concordant += 1
            elif prod < 0:
                discordant += 1
            # ties ignored
    denom = n * (n - 1) / 2
    if denom == 0:
        return float('nan')
    return (concordant - discordant) / denom


def _calc_kendall(xs: List[float], ys: List[float]) -> float:
    # Prefer SciPy's O(n log n) tau-b (handles ties). Fallback to naive tau-a.
    if scipy_kendalltau is not None:
        try:
            tau, _ = scipy_kendalltau(xs, ys, variant='b', nan_policy='omit')
            return float(tau)
        except Exception:
            pass
    return _calc_kendall_tau_a(xs, ys)


class CorrelationTool(Tool):
    name = "correlation"
    description = (
        "计算多种相关性矩阵（pearson、spearman、kendall_tau_a）。从 data_ref 或 sql 读取数据；"
        "columns 留空则自动选择数值列。返回 matrices 字段包含全部方法，matrix 为 pearson 便于预览。"
    )
    args_schema = CorrelationArgs

    def __call__(self, **kwargs) -> Dict[str, Any]:
        args = self.args_schema(**kwargs)
        rows = None
        if args.data_ref:
            rows = GlobalDataStore.get(args.data_ref)
        elif args.sql:
            rows = query_all(args.sql)
        else:
            return {"error": "data_ref or sql is required"}

        rows = rows or []
        if not rows:
            return {"matrices": {"pearson": {}, "spearman": {}, "kendall": {}}, "matrix": {}, "columns": args.columns}
        cols = args.columns or list(rows[0].keys())
        # gather numeric columns only
        numeric: Dict[str, List[float]] = {}
        for c in cols:
            series: List[float] = []
            for r in rows:
                v = r.get(c)
                try:
                    series.append(float(v))
                except (TypeError, ValueError):
                    continue
            if series:
                numeric[c] = series

        cols = list(numeric.keys())
        pearson: Dict[str, Dict[str, float]] = {c: {} for c in cols}
        spearman: Dict[str, Dict[str, float]] = {c: {} for c in cols}
        kendall: Dict[str, Dict[str, float]] = {c: {} for c in cols}
        for i, a in enumerate(cols):
            for j, b in enumerate(cols):
                if j < i:
                    pearson[a][b] = pearson[b][a]
                    spearman[a][b] = spearman[b][a]
                    kendall[a][b] = kendall[b][a]
                    continue
                if a == b:
                    pearson[a][b] = 1.0
                    spearman[a][b] = 1.0
                    kendall[a][b] = 1.0
                else:
                    x = numeric[a]
                    y = numeric[b]
                    pearson[a][b] = _calc_pearson(x, y)
                    spearman[a][b] = _calc_spearman(x, y)
                    kendall[a][b] = _calc_kendall(x, y)
        return {"matrices": {"pearson": pearson, "spearman": spearman, "kendall": kendall}, "columns": cols}


correlation_tool = CorrelationTool()


