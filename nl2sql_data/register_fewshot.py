import json

# 从 JSON 文件加载数据
try:
    with open('fewshot_data.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
except FileNotFoundError:
    data = []
except json.JSONDecodeError:
    data = []

url = 'http://36.150.165.80:30549/v2/register/register_db'
import requests
import json
def reg_fewshot(json_str, busi_id, url, op = "update"):
    params = {
        "project_id": busi_id,
        "created": 123,
        "trace_id": "1719210141",
        "business_id": busi_id,
        "reg_type": "fewshot",
        "data": json_str,
        "op": op
    }
    res = requests.post(url, data=json.dumps(params, ensure_ascii=False)).json()
    print(res)

if data:
    json_str = json.dumps(data, ensure_ascii=False)
else:
    json_str = json.dumps([], ensure_ascii=False)

reg_fewshot(json_str, 'bs_dljy', url, 'init')


