from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.core.config import settings
from app.data.store import GlobalDataStore
from app.db.mysql import query_all
from app.tools.base import Tool
from nl2sql_data.sql_client import post_nl2sql_auto


class NL2SQLArgs(BaseModel):
    question: Optional[str] = Field(default=None, description="用户输入的原始问题")
    query: Optional[str] = Field(default=None, description="当前自然语言查询需求，用于生成 SQL")
    execute: Optional[bool] = Field(default=True, description="是否立即执行生成的 SQL 并返回数据引用")


class NL2SQLTool(Tool):
    name = "nl2sql"
    description = (
        "根据自然语言生成 SQL。可选是否执行：当 execute=true 时，执行并返回 {data_ref, columns, row_count}；"
        "当 execute=false 时，仅返回 {sql}，不落库。使用 query 字段描述要查的内容，如‘查询近7日直调负荷与地方电厂负荷’。"
    )
    args_schema = NL2SQLArgs

    def __call__(self, **kwargs) -> Dict[str, Any]:
        args = self.args_schema(**kwargs)
        q = args.query or args.question
        if not q:
            raise ValueError("nl2sql requires 'query' (or legacy 'question')")
        d = settings.nl2sql_defaults
        sql = post_nl2sql_auto(
            question=q,
            tb_infos=d.get("table_infos", []),
            business_id=settings.agent.get("default_business_id", "bs_dljy"),
            db_type=settings.agent.get("default_db_type", "mysql"),
            dept_info=d.get("dept_info", []),
            final_dept_info=d.get("final_dept_info", {}),
            if_all_dept=d.get("if_all_dept", True),
            stream=False,
            if_recall_dept=d.get("if_recall_dept", False),
        )
        if not sql:
            return {"sql": None, "data_ref": None, "columns": None, "row_count": 0, "preview_rows": []}

        if not args.execute:
            return {"sql": sql, "data_ref": None, "columns": None, "row_count": 0, "preview_rows": []}

        rows = query_all(sql)
        data_ref = GlobalDataStore.put(rows)
        columns = list(rows[0].keys()) if rows else []
        preview = rows[: min(50, len(rows))]
        return {"sql": sql, "data_ref": data_ref, "columns": columns, "row_count": len(rows), "preview_rows": preview}


nl2sql_tool = NL2SQLTool()


