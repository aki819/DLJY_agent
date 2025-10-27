import json
import sys
import requests


def run(question: str, base_url: str = "http://127.0.0.1:8000"):
    url = f"{base_url}/agent/run"
    payload = {"question": question}
    r = requests.post(url, json=payload, timeout=600)
    r.raise_for_status()
    data = r.json()

    print("\n=== Final Answer ===")
    print(data.get("final_answer"))

    nl2 = data.get("nl2sql_result")
    if nl2 and nl2.get("data_ref"):
        print("\n=== NL2SQL Result Preview ===")
        print("columns:", nl2.get("columns"))
        print("row_count:", nl2.get("row_count"))
        preview = nl2.get("preview_rows") or []
        for row in preview[:5]:
            print(row)
        print("\nFull dataset:")
        print(f"{base_url}/dataset/{nl2['data_ref']}?format=jsonl")


if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "查询2024年3月20日5点直调负荷预测和真实值的差值"
    run(q)


