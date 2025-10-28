# 数据分析 Agent（后端）

基于 FastAPI 与大模型的 ReAct Agent，支持 NL2SQL 查数与数据分析工具链（相关性、相似日、插值、列间计算等）。

## 快速开始

```
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

可选：服务启动后运行示例客户端

```
python client_example.py "查询2024年3月20日5点直调负荷预测和真实值的差值"
```

## 配置

编辑 `config/config.yaml`：
- `model_big` / `model_small`：模型网关与参数（本项目通过 `tools/llm_api.py` 调用）。
- `mysql` 或 `sql_server`：数据库连接（若只存在 `sql_server` 会作为 MySQL 配置使用）。
- `nl2sql_defaults`：与 `nl2sql_data/sql_client.py` 一致的默认入参（如 `business_id`、`table_infos` 等）。

## 接口

- GET `/health` -> `ok`

- POST `/agent/run`
  - 请求体
    ```json
    {
      "question": "查询2024年3月20日5点直调负荷预测和真实值的差值"
    }
    ```
  - 响应（结构示例）
    ```json
    {
      "final_answer": "...",
      "steps": [
        {
          "tool": "nl2sql",
          "args": { "query": "...", "execute": true },
          "preview": {
            "columns": ["..."],
            "row_count": 123,
            "preview_rows": [{"...": "..."}],
            "data_ref": "ref_abc"
          }
        },
        {
          "tool": "correlation",
          "args": { "data_ref": "ref_abc", "columns": ["colA","colB"] },
          "preview": {
            "matrices": { "pearson": {"colA": {"colB": 0.8}}, "spearman": {"...": "..."}, "kendall": {"...": "..."} },
            "columns": ["colA","colB"]
          }
        }
      ],
      "nl2sql_result": {
        "data_ref": "ref_abc",
        "columns": ["..."],
        "row_count": 123,
        "preview_rows": [{"...": "..."}]
      }
    }
    ```

- GET `/dataset/{ref}?format=jsonl|csv`
  - 根据 `data_ref` 流式下载完整数据集（不限制行数），便于本地分析或排查。

## Agent 流程

1. TODO 总计划：Planner 先产出与“可用工具集合”对齐的可执行 TODO 列表。
2. ReAct 循环：每轮仅选择一个动作（具体工具与参数）或直接结束；若需要，自动串联上一步的 `data_ref`。
3. 工具返回精简结果（columns/row_count/preview_rows/...），供后续步骤与总结使用。
4. Summarizer 汇总 `steps` 产出最终答复。

说明
- 传入 LLM 的上下文会安全序列化（datetime/Decimal 等类型自动转换）。
- 服务器会通过 `logging.info` 打印关键进度（开始、计划、每次工具调用与耗时、结束）；响应中的 `steps` 仅保留真实工具结果，不含日志噪声。

## 内置工具

- nl2sql
  - 参数：`query`（推荐）或 `question`，`execute`（是否执行并返回数据引用）
  - 行为：生成 SQL；当 `execute=true` 时返回 `{data_ref, columns, row_count, preview_rows}`

- exec_sql
  - 参数：`sql`（单条只读 SELECT）
  - 行为：执行并返回 `{data_ref, columns, row_count, preview_rows}`

- interpolate（线性插值）
  - 参数：`data_ref` 或 `sql`，`index_col`，`columns?`，`sort?`
  - 行为：按 `index_col` 进行线性插值，返回新的 `{data_ref, ...}`

- correlation（相关性）
  - 参数：`data_ref` 或 `sql`，`columns?`
  - 行为：一次性返回三种相关性矩阵 `matrices`：`pearson`、`spearman`、`kendall`（优先使用 SciPy tau-b）

- similar_day（相似日）
  - 参数：`data_ref` 或 `sql`，`date_col`，`features[]`，`target_date`，`k`
  - 行为：基于欧氏距离返回 Top-K 相似日期

- calculator（计算器）
  - 标量模式：`mode=scalar`，`op=add|sub|mul|div`，`a`，`b` -> `{value}`
  - 列运算模式：`mode=column`，`op=...`，`data_ref|sql`，`left_col`，`right(列名或数值)`，`output_col` -> 新 `{data_ref,...}`

## 其他说明

- 若配置中只有 `sql_server`，会当作 MySQL 配置使用。
- 数据集通过 `data_ref` 在内存中缓存（带 TTL）；需要完整数据可用 `/dataset/{ref}` 下载。
- Agent 不限制 SQL 返回行数；底层采用分块拉取以避免内存压力。
