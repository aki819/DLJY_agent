from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
import math

from app.data.store import GlobalDataStore
from app.db.mysql import query_all
from app.tools.base import Tool


class SimilarDayArgs(BaseModel):
    data_ref: Optional[str] = Field(default=None, description="输入数据引用；与 sql 二选一")
    sql: Optional[str] = Field(default=None, description="SELECT 语句；与 data_ref 二选一")
    date_col: str = Field(default="date", description="日期列名，用于定位目标日期")
    features: List[str] = Field(default_factory=list, description="相似度计算用的特征列名，需为数值列")
    target_date: str = Field(description="目标日期（与 date_col 一致的格式）")
    k: int = Field(default=5, description="返回相似日的个数")


def _l2(a: List[float], b: List[float]) -> float:
    n = min(len(a), len(b))
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(n)))


class SimilarDayTool(Tool):
    name = "similar_day"
    description = (
        "在给定数据集中，以 features 指定的数值特征，查找与 target_date 最相似的 K 天（欧氏距离）。"
        "数据来源可为 data_ref 或 sql；若找不到目标日期，将返回 warning。"
    )
    args_schema = SimilarDayArgs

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
            return {"items": []}

        # build feature vectors
        def to_vec(r: Dict[str, Any]) -> List[float]:
            vec: List[float] = []
            for f in args.features:
                v = r.get(f)
                try:
                    vec.append(float(v))
                except (TypeError, ValueError):
                    vec.append(0.0)
            return vec

        target_row = next((r for r in rows if str(r.get(args.date_col)) == args.target_date), None)
        if not target_row:
            return {"items": [], "warning": "target_date not found"}
        target_vec = to_vec(target_row)

        scored: List[Dict[str, Any]] = []
        for r in rows:
            if str(r.get(args.date_col)) == args.target_date:
                continue
            dist = _l2(target_vec, to_vec(r))
            scored.append({"date": r.get(args.date_col), "distance": dist})
        scored.sort(key=lambda x: x["distance"])
        return {"items": scored[: max(1, args.k)]}


similar_day_tool = SimilarDayTool()


