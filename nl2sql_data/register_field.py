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
        "reg_type": "field",
        "data": json_str,
        "op": op
    }
    res = requests.post(url, data=json.dumps(params)).json()
    print(res)

data_for_register = []
for table in data:
    table_id = table['table_id']
    table_columns = []
    
    for column in table['table_columns']:
        column_id = column['column_id']
        column_name = column['column_name']
        column_type = column['column_type']
        comments = column['comments']
        is_asked = column['is_asked']
        is_enum = column['is_enum']
        is_code = column['is_code']
        column_values = column['column_values']
 
        code_key = ''
        org_type = ''
        org_level = ''
        default_time = ''
        
        table_columns.append({
            "column_id": column_id,
            "column_name": column_name,
            "data_type": column_type,
            "column_desc": comments,
            "column_values": column_values,
            "is_asked": is_asked,
            "is_enum": is_enum,
            "is_code": is_code,
            "code_key": code_key,
            "org_level": org_level,
            "org_type": org_type,
            "default_time": default_time,
        })
    
    data_for_register.append({
        "table_id": table_id,
        "table_columns": table_columns
    })

print(f"✓ 准备注册 {len(data_for_register)} 个表的字段信息")
busi_id = 'bs_dljy'
url = "http://36.150.165.80:30549/v2/register/register_db"
class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

# 注册字段数据
json_str = json.dumps(data_for_register, cls=NumpyEncoder)
reg_fewshot(json_str, busi_id, url, op="init")
