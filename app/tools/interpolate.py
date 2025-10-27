from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from app.data.store import GlobalDataStore
from app.db.mysql import query_all
from app.tools.base import Tool


class InterpolateArgs(BaseModel):
    data_ref: Optional[str] = Field(default=None, description="输入数据引用；与 sql 二选一")
    sql: Optional[str] = Field(default=None, description="SELECT 语句；与 data_ref 二选一")
    index_col: str = Field(description="排序/插值用索引列，支持数值或 ISO 日期时间字符串")
    columns: List[str] = Field(default_factory=list, description="需要插值的目标列；留空则自动选择数值列")
    sort: bool = Field(default=True, description="是否按 index_col 排序后再插值")


def _to_num_index(v: Any, fallback: float) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v)
        except ValueError:
            try:
                # handle 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM:SS'
                return datetime.fromisoformat(v).timestamp()
            except Exception:
                return fallback
    return fallback


def _to_float_or_none(v: Any) -> Optional[float]:
    if v is None:
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _linear_interpolate(x: List[float], y: List[Optional[float]]) -> List[Optional[float]]:
    n = len(x)
    if n == 0:
        return y
    # find known positions
    known = [i for i, val in enumerate(y) if val is not None]
    if len(known) < 2:
        return y  # not enough points to interpolate
    for a, b in zip(known, known[1:]):
        ya = y[a]
        yb = y[b]
        xa = x[a]
        xb = x[b]
        if ya is None or yb is None:
            continue
        denom = (xb - xa) if (xb - xa) != 0 else 1.0
        for i in range(a + 1, b):
            if y[i] is None:
                y[i] = ya + (yb - ya) * (x[i] - xa) / denom
    return y


class InterpolateTool(Tool):
    name = "interpolate"
    description = (
        "对数据中的缺失值进行线性插值。指定 index_col 作为插值轴；columns 留空则自动选择数值列。"
        "输出新的 {data_ref}，可在后续分析步骤中继续使用。"
    )
    args_schema = InterpolateArgs

    def __call__(self, **kwargs) -> Dict[str, Any]:
        args = self.args_schema(**kwargs)
        # load data
        if args.data_ref:
            # defensive: only accept exact known refs (string hex of uuid)
            rows = GlobalDataStore.get(str(args.data_ref)) or []
        elif args.sql:
            rows = query_all(args.sql)
        else:
            return {"error": "data_ref or sql is required"}

        if not rows:
            return {"data_ref": None, "columns": [], "row_count": 0, "preview_rows": []}

        # build index numeric array
        x: List[float] = []
        for idx, r in enumerate(rows):
            x.append(_to_num_index(r.get(args.index_col), float(idx)))

        # optionally sort by index
        order = list(range(len(rows)))
        if args.sort:
            order.sort(key=lambda i: x[i])
        rows_sorted = [rows[i].copy() for i in order]
        x_sorted = [x[i] for i in order]

        # target columns
        columns = list(args.columns)
        if not columns:
            sample = rows_sorted[0]
            for k, v in sample.items():
                if k == args.index_col:
                    continue
                if _to_float_or_none(v) is not None:
                    columns.append(k)

        modified_cols: List[str] = []
        for col in columns:
            y = [_to_float_or_none(r.get(col)) for r in rows_sorted]
            before_missing = any(v is None for v in y)
            y_interp = _linear_interpolate(x_sorted, y)
            if before_missing and any(yi is not None for yi in y_interp):
                modified_cols.append(col)
            # write back
            for i, yi in enumerate(y_interp):
                if yi is not None and _to_float_or_none(rows_sorted[i].get(col)) is None:
                    rows_sorted[i][col] = yi

        # restore original order
        # map sorted back to original positions
        inverse_order = [0] * len(order)
        for pos, orig_idx in enumerate(order):
            inverse_order[orig_idx] = pos
        final_rows = [rows_sorted[inverse_order[i]] for i in range(len(rows))]

        data_ref = GlobalDataStore.put(final_rows)
        preview = final_rows[: min(50, len(final_rows))]
        return {
            "data_ref": data_ref,
            "columns": modified_cols,
            "row_count": len(final_rows),
            "preview_rows": preview,
        }


interpolate_tool = InterpolateTool()


