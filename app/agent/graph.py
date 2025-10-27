import json
from typing import Any, Dict, List

from app.llm.provider import chat
import time
import logging
from datetime import datetime, date, time as dtime
from decimal import Decimal
from app.tools.registry import ensure_registered
from app.tools.base import list_tools
from app.agent.prompt_loader import render_prompt


def _build_tools_prompt() -> str:
    tools = list_tools()
    descs = []
    for name, tool in tools.items():
        schema = tool.args_schema.schema() if tool.args_schema else {}
        descs.append({
            "name": name,
            "description": tool.description,
            "args_schema": schema,
        })
    return json.dumps(descs, ensure_ascii=False)


def _json_default(obj: Any):
    if isinstance(obj, (datetime, date, dtime)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    return str(obj)


def _to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=_json_default)


def _summarize(question: str, steps: List[Dict[str, Any]]) -> str:
    system_prompt = render_prompt("summarizer_system.j2")
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": _to_json({"question": question, "steps": steps})}
    ]
    content, ok = chat(messages, model='big', enable_thinking=False, max_tokens=20000, temperature=0)
    if not ok:
        # fallback summary
        parts = [f"问题: {question}"]
        for s in steps:
            pv = s.get("preview") or {}
            if "row_count" in pv:
                parts.append(f"查数结果行数: {pv['row_count']}")
            if "items" in pv:
                parts.append("相似日TopK: " + json.dumps(pv["items"], ensure_ascii=False))
            if "matrix" in pv:
                parts.append("相关性矩阵已计算")
            if "error" in pv:
                parts.append("步骤错误: " + str(pv["error"]))
        return "\n".join(parts)
    return content


def _plan_step(question: str, steps: List[Dict[str, Any]], available_refs: List[Dict[str, Any]]) -> Dict[str, Any]:
    # render tools JSON pretty to avoid HTML entity escaping and keep readable
    tools_desc = _build_tools_prompt()
    system_prompt = render_prompt("planner_step_system.j2", {"tools_desc": tools_desc})
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": _to_json({"question": question, "steps": steps, "available_refs": available_refs})}
    ]
    content, ok = chat(messages, model='small', enable_thinking=False, max_tokens=2500, temperature=0)
    if not ok:
        return {"action": {"tool": "nl2sql", "args": {"question": question, "execute": True}}, "finish": None}
    try:
        return json.loads(content)
    except Exception:
        return {"action": {"tool": "nl2sql", "args": {"question": question, "execute": True}}, "finish": None}


def _plan_todo(question: str) -> List[Dict[str, Any]]:
    tools_desc = _build_tools_prompt()
    system_prompt = render_prompt("planner_todo_system.j2", {"tools_desc": tools_desc})
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question}
    ]
    content, ok = chat(messages, model='small', enable_thinking=False, max_tokens=2500, temperature=0)
    if not ok:
        return []
    try:
        data = json.loads(content)
        todo = data.get("todo", [])
        return todo
    except Exception:
        return []


def run_agent(question: str, history: List[Dict[str, str]], options: Dict[str, Any]) -> Dict[str, Any]:
    ensure_registered()
    steps: List[Dict[str, Any]] = []
    nl2sql_result = None

    last_data_ref = None
    refs: List[Dict[str, Any]] = []  # keep history of produced data refs
    max_loops = 6
    # Get initial TODO plan
    start_ts = time.time()
    logging.info("[agent] start question=%s", question)
    todo_list = _plan_todo(question)
    if todo_list:
        logging.info("[agent] todo planned: %s", _to_json(todo_list))
        steps.append({"tool": "planner_todo", "args": {"question": question}, "preview": {"todo": todo_list}})
    
    for _ in range(max_loops):
        logging.info("[agent] planning step, steps_so_far=%d", len(steps))
        plan = _plan_step(question, steps, refs)
        if plan.get("finish"):
            logging.info("[agent] finish: %s", _to_json(plan.get("finish")))
            break

        action = plan.get("action") or {}
        tool_name = (action.get("tool") or "").strip()
        args = action.get("args") or {}
        if not tool_name:
            break

        tools = list_tools()
        tool = tools.get(tool_name)
        if tool is None:
            # record unimplemented step and ask planner for alternative next round
            logging.warning("[agent] tool not implemented: %s", tool_name)
            steps.append({"tool": tool_name, "args": args, "preview": {"error": f"tool '{tool_name}' not implemented"}})
            continue

        # defaults and auto-wiring of dataset
        if tool_name == 'nl2sql' and ('query' not in args and 'question' not in args):
            args['query'] = question
        if tool_name in {"correlation", "similar_day"} and ('data_ref' not in args and 'sql' not in args) and last_data_ref:
            args['data_ref'] = last_data_ref

        exec_start = time.time()
        logging.info("[agent] exec tool=%s args=%s", tool_name, _to_json(args))
        try:
            result = tool(**args)
            preview = {k: v for k, v in result.items() if k in ("columns", "row_count", "preview_rows", "items", "matrices", "error", "data_ref")}
        except Exception as e:
            result = {}
            preview = {"error": str(e)}
        duration = round(time.time() - exec_start, 3)
        preview["ts"] = exec_start
        preview["duration_s"] = duration
        logging.info("[agent] done tool=%s duration=%.3fs summary_keys=%s", tool_name, duration, list(preview.keys()))

        steps.append({"tool": tool_name, "args": args, "preview": preview})

        if tool_name in {'nl2sql', 'exec_sql'} and result:
            last_data_ref = result.get("data_ref") or last_data_ref
            if result.get("data_ref"):
                refs.append({"from_tool": tool_name, "data_ref": result.get("data_ref"), "columns": result.get("columns"), "row_count": result.get("row_count")})
        if tool_name == 'nl2sql' and result:
            nl2sql_result = {
                "data_ref": result.get("data_ref"),
                "columns": result.get("columns"),
                "row_count": result.get("row_count"),
                "preview_rows": result.get("preview_rows"),
            }

    # Fallback summary when planner didn't finish explicitly
    final_answer = _summarize(question, steps)
    return {"final_answer": final_answer, "steps": steps, "nl2sql_result": nl2sql_result}


