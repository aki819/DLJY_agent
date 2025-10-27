from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.tools.base import Tool
from app.data.store import GlobalDataStore
from app.db.mysql import query_all


class CalculatorArgs(BaseModel):
    mode: str = Field(default="scalar", description="计算模式：scalar|column")
    op: str = Field(default="sub", description="操作：add|sub|mul|div")

    # scalar mode
    a: Optional[float] = Field(default=None, description="左操作数，mode=scalar 时必填")
    b: Optional[float] = Field(default=None, description="右操作数，mode=scalar 时必填")

    # column mode
    data_ref: Optional[str] = Field(default=None, description="数据引用；与 sql 二选一（mode=column）")
    sql: Optional[str] = Field(default=None, description="SELECT 语句；与 data_ref 二选一（mode=column）")
    left_col: Optional[str] = Field(default=None, description="左列名，mode=column 时必填")
    right: Optional[str] = Field(default=None, description="右操作数，可以是列名或数值字符串")
    output_col: str = Field(default="calc_result", description="结果列名（mode=column）")


def _apply_op(op: str, x: Optional[float], y: Optional[float]) -> Optional[float]:
    if x is None or y is None:
        return None
    if op == "add":
        return x + y
    if op == "sub":
        return x - y
    if op == "mul":
        return x * y
    if op == "div":
        try:
            return x / y
        except ZeroDivisionError:
            return None
    return None


def _to_float(v: Any) -> Optional[float]:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class CalculatorTool(Tool):
    name = "calculator"
    description = (
        "通用计算器：支持标量加减乘除（mode=scalar），或基于数据集按行计算两列/列与常数的结果并生成新列（mode=column）。"
    )
    args_schema = CalculatorArgs

    def __call__(self, **kwargs) -> Dict[str, Any]:
        args = self.args_schema(**kwargs)

        if args.mode == "scalar":
            if args.a is None or args.b is None:
                return {"error": "a and b required for scalar mode"}
            value = _apply_op(args.op, args.a, args.b)
            return {"value": value}

        # column mode
        if args.left_col is None:
            return {"error": "left_col required for column mode"}
        if args.data_ref:
            rows = GlobalDataStore.get(args.data_ref) or []
        elif args.sql:
            rows = query_all(args.sql)
        else:
            return {"error": "data_ref or sql is required for column mode"}

        if not rows:
            return {"data_ref": None, "columns": [], "row_count": 0, "preview_rows": []}

        right_is_column = False
        right_scalar: Optional[float] = None
        if args.right is not None and args.right in rows[0]:
            right_is_column = True
        else:
            right_scalar = _to_float(args.right) if args.right is not None else None

        output: List[Dict[str, Any]] = []
        for r in rows:
            lx = _to_float(r.get(args.left_col))
            if right_is_column:
                ry = _to_float(r.get(args.right))
            else:
                ry = right_scalar
            res = _apply_op(args.op, lx, ry)
            new_r = r.copy()
            new_r[args.output_col] = res
            output.append(new_r)

        data_ref = GlobalDataStore.put(output)
        columns = list(output[0].keys()) if output else []
        preview = output[: min(50, len(output))]
        return {"data_ref": data_ref, "columns": columns, "row_count": len(output), "preview_rows": preview}


calculator_tool = CalculatorTool()


