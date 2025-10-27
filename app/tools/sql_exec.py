from typing import Any, Dict, Optional
from pydantic import BaseModel, Field

from app.db.mysql import query_all
from app.data.store import GlobalDataStore
from app.tools.base import Tool


class ExecSQLArgs(BaseModel):
    sql: str = Field(description="必须是单条只读 SELECT 语句；禁止 DML/DDL；不自动加 LIMIT")


class ExecSQLTool(Tool):
    name = "exec_sql"
    description = (
        "执行只读 SELECT 语句并返回数据引用：{data_ref, columns, row_count}。仅允许单条 SELECT，"
        "严禁包含 INSERT/UPDATE/DELETE/DDL；用于处理复杂但安全可控的查询。"
    )
    args_schema = ExecSQLArgs

    def __call__(self, **kwargs) -> Dict[str, Any]:
        args = self.args_schema(**kwargs)
        rows = query_all(args.sql)
        data_ref = GlobalDataStore.put(rows)
        columns = list(rows[0].keys()) if rows else []
        preview = rows[: min(50, len(rows))]
        return {"data_ref": data_ref, "columns": columns, "row_count": len(rows), "preview_rows": preview}


exec_sql_tool = ExecSQLTool()


