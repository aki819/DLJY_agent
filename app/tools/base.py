from typing import Any, Dict, Optional, Type
from pydantic import BaseModel


class Tool:
    name: str = "tool"
    description: str = ""
    args_schema: Optional[Type[BaseModel]] = None

    def __call__(self, **kwargs) -> Dict[str, Any]:  # override in subclass
        raise NotImplementedError


TOOL_REGISTRY: Dict[str, Tool] = {}


def register_tool(tool: Tool) -> None:
    TOOL_REGISTRY[tool.name] = tool


def get_tool(name: str) -> Tool:
    return TOOL_REGISTRY[name]


def list_tools() -> Dict[str, Tool]:
    return TOOL_REGISTRY


