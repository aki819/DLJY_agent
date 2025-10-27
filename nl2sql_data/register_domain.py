import pandas as pd
import requests
import json
import numpy as np


def reg_fewshot(json_str, busi_id, url, op = "update"):
    params = {
        "project_id": busi_id,
        "created": 123,
        "trace_id": "1719210141",
        "business_id": busi_id,
        "reg_type": "domain",
        "data": json_str,
        "op": op
    }
    res = requests.post(url, data=json.dumps(params)).json()
    print(res)

# 读取domain.json文件
def load_domain_data():
    try:
        with open('domain.json', 'r', encoding='utf-8') as f:
            domain_data = json.load(f)
        return domain_data
    except FileNotFoundError:
        print("错误：找不到domain.json文件")
        return None
    except json.JSONDecodeError:
        print("错误：domain.json文件格式不正确")
        return None

# 注册domain数据
def register_domain_data():
    # 读取domain数据
    domain_data = load_domain_data()
    if not domain_data:
        domain_data = []
    
    # 转换为JSON字符串
    json_str = json.dumps(domain_data, ensure_ascii=False)
    
    # 注册URL
    url = 'http://36.150.165.80:30549/v2/register/register_db'
    
    # 注册数据
    print("开始注册domain数据...")
    reg_fewshot(json_str, 'bs_dljy', url, 'init')
    print("domain数据注册完成！")

if __name__ == "__main__":
    register_domain_data()