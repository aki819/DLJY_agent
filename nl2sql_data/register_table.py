import requests
import json
import numpy as np

# 读取tables.json文件
try:
    with open('./tables.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"✓ 成功读取tables.json，包含 {len(data)} 个表")
except FileNotFoundError:
    print("❌ 未找到tables.json文件")
    exit(1)
except json.JSONDecodeError as e:
    print(f"❌ tables.json文件格式错误: {e}")
    exit(1)


def reg_fewshot(json_str, busi_id, url, op = "update"):
    params = {
        "project_id": busi_id,
        "created": 123,
        "trace_id": "1719210141",
        "business_id": busi_id,
        "reg_type": "table",
        "data": json_str,
        "op": op
    }
    res = requests.post(url, data=json.dumps(params)).json()
    print(res)

data_for_register = []
for table in data:
    table_id = table['table_id']
    table_name = table['table_name']
    table_desc = table['table_desc']
    data_for_register.append({
        "table_id": table_id,
        "table_desc": table_desc,
        "table_name": table_name,
    })
url = 'http://36.150.165.80:30549/v2/register/register_db'
class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

# 注册表数据
print(f"✓ 准备注册 {len(data_for_register)} 个表")
json_str = json.dumps(data_for_register, cls=NumpyEncoder)
reg_fewshot(json_str, 'bs_dljy', url, 'init')