from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str
    content: str


class RunOptions(BaseModel):
    stream: Optional[bool] = False
    trace_id: Optional[str] = None


class RunRequest(BaseModel):
    question: str
    history: Optional[List[ChatMessage]] = None
    options: Optional[RunOptions] = None


class StepPreview(BaseModel):
    tool: str
    args: Dict[str, Any] = {}
    preview: Optional[Dict[str, Any]] = None


class NL2SQLResult(BaseModel):
    data_ref: Optional[str] = None
    columns: Optional[List[str]] = None
    row_count: Optional[int] = None
    preview_rows: Optional[List[Dict[str, Any]]] = None


class RunResponse(BaseModel):
    final_answer: str
    steps: List[StepPreview] = Field(default_factory=list)
    nl2sql_result: Optional[NL2SQLResult] = None


