from typing import Dict
from app.tools.base import register_tool, list_tools
from app.tools.nl2sql import nl2sql_tool
from app.tools.sql_exec import exec_sql_tool
from app.tools.correlation import correlation_tool
from app.tools.similar_day import similar_day_tool
from app.tools.interpolate import interpolate_tool
from app.tools.calculator import calculator_tool


def ensure_registered() -> Dict[str, object]:
    register_tool(nl2sql_tool)
    register_tool(exec_sql_tool)
    register_tool(correlation_tool)
    register_tool(similar_day_tool)
    register_tool(interpolate_tool)
    register_tool(calculator_tool)
    return list_tools()


