from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse, PlainTextResponse
from typing import Optional
import logging

from app.schemas.api import RunRequest, RunResponse
from app.agent.graph import run_agent
from app.data.store import GlobalDataStore


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
app = FastAPI(title="Data Analysis Agent API", version="0.1.0")


@app.get("/health", response_class=PlainTextResponse)
def health() -> str:
    return "ok"


@app.post("/agent/run", response_model=RunResponse)
def agent_run(req: RunRequest) -> RunResponse:
    try:
        logging.info("/agent/run question=%s", req.question)
        result = run_agent(question=req.question, history=[m.model_dump() for m in (req.history or [])], options=(req.options or {}).model_dump() if req.options else {})
        return RunResponse(**result)
    except Exception as exc:
        logging.exception("/agent/run error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/dataset/{ref}")
def get_dataset(ref: str, format: Optional[str] = Query(default="jsonl", pattern="^(jsonl|csv)$")):
    dataset = GlobalDataStore.get(ref)
    if dataset is None:
        raise HTTPException(status_code=404, detail="dataset not found or expired")

    def jsonl_iter():
        for row in dataset:
            yield (str(row).replace("'", '"') + "\n").encode("utf-8")

    def csv_iter():
        if not dataset:
            return
        columns = list(dataset[0].keys())
        header = ",".join(columns) + "\n"
        yield header.encode("utf-8")
        for row in dataset:
            values = [str(row.get(col, "")) for col in columns]
            yield (",".join(values) + "\n").encode("utf-8")

    if format == "csv":
        return StreamingResponse(csv_iter(), media_type="text/csv")
    return StreamingResponse(jsonl_iter(), media_type="application/x-ndjson")


