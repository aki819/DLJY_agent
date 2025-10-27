import requests
import json
import uuid

def reg_fewshot(json_str, busi_id, url, op = "update"):
    params = {
        "project_id": busi_id,
        "created": 123,
        "trace_id": "1719210141",
        "business_id": busi_id,
        "reg_type": "enumeration",
        "data": json_str,
        "op": op
    }
    res = requests.post(url, data=json.dumps(params)).json()
    print(res)

def process_tables_for_enum_registration():
    """从tables.json读取数据并准备枚举注册数据"""
    
    # 读取tables.json文件
    try:
        with open('./tables.json', 'r', encoding='utf-8') as f:
            tables = json.load(f)
    except FileNotFoundError:
        print("❌ 未找到 tables.json 文件")
        return []
    except json.JSONDecodeError as e:
        print(f"❌ 解析 tables.json 时出错: {e}")
        return []
    
    data_for_register = []
    
    # 处理每个表
    for table in tables:
        table_id = table.get('table_id')
        table_columns = table.get('table_columns', [])
        
        # 处理每个字段
        for column in table_columns:
            column_id = column.get('column_id')
            column_name = column.get('column_name')
            is_enum = column.get('is_enum', 0)
            
            # 只处理枚举类型的字段
            if is_enum == 1 and 'enum' in column:
                enum_list = column.get('enum', [])
                
                # 准备枚举值数据
                enumeration_values = []
                for enum_item in enum_list:
                    enum_id = enum_item.get('enum_id')
                    enum_value = enum_item.get('enum_value')
                    
                    if enum_id and enum_value:
                        enumeration_values.append({
                            "enumeration_id": enum_id,
                            "enumeration_key": enum_value,  # 使用enum_value作为key
                            "enumeration_value": ''
                        })
                
                # 如果有枚举值，添加到注册数据中
                if enumeration_values:
                    data_for_register.append({
                        "table_id": table_id,
                        "table_columns": [
                            {
                                "column_id": column_id,
                                "enumeration_value": enumeration_values
                            }
                        ]
                    })
                    print(f"✓ 准备注册表 {table.get('table_name', '未知')} 的字段 {column_name}，包含 {len(enumeration_values)} 个枚举值")
    
    return data_for_register

# 获取注册数据
data_for_register = process_tables_for_enum_registration()

# 按要求：即使为空列表也执行 init 注册
url = 'http://36.150.165.80:30549/v2/register/register_db'

if not data_for_register:
    print("⚠️ 没有找到需要注册的枚举数据，按要求使用空列表进行初始化(init)")

print(data_for_register)
# 转换为JSON字符串，确保为空时使用空列表
json_str = json.dumps(data_for_register or [], ensure_ascii=False)

# 注册枚举数据（init）
print(f"\n📤 开始注册 {len(data_for_register or [])} 个字段的枚举数据...")
reg_fewshot(json_str, 'bs_dljy', url, 'init')