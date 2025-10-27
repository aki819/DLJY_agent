# Data Analysis Agent (Backend)

## Run

```
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Endpoints
- GET `/health` -> ok
- POST `/agent/run`
  - body
    ```json
    {"question":"查询2024年3月20日5点直调负荷预测和真实值的差值"}
    ```
  - response (example)
    ```json
    {
      "final_answer": "...",
      "steps": [{"tool":"nl2sql","args":{},"preview":{"columns":[".."],"row_count":100,"preview_rows":[{"..":".."}]}}],
      "nl2sql_result": {"data_ref":"abc123","columns":[".."],"row_count":100}
    }
    ```
- GET `/dataset/{ref}` -> stream full dataset (jsonl|csv)

## Config
Edit `config/config.yaml` for DB and model endpoints. NL2SQL defaults are taken from `nl2sql_data/sql_client.py` semantics.
