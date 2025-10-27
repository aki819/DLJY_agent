import json
import uuid
import pymysql
from pymysql.cursors import DictCursor

# 生成一个UUID

# MySQL连接配置
DB_CONFIG = {
    'host': '36.150.165.76',
    'port': 3306,
    'user': 'ckp',
    'password': '12345ckp',
    # 'database': 'shandong_power_trade_agent',
    'charset': 'utf8mb4'
}

def get_sample_value(table_name, column_name):
    """获取字段的示例值，如果distinct值少于5个则返回所有值"""
    try:
        connection = pymysql.connect(**DB_CONFIG, cursorclass=DictCursor)
        with connection.cursor() as cursor:
            # 首先查询distinct值的数量
            distinct_count_sql = f"SELECT COUNT(DISTINCT `{column_name}`) as count FROM {table_name} WHERE `{column_name}` IS NOT NULL AND `{column_name}` != ''"
            cursor.execute(distinct_count_sql)
            distinct_count_result = cursor.fetchone()
            distinct_count = distinct_count_result['count'] if distinct_count_result else 0
            
            # 如果distinct值少于3个，返回所有distinct值
            if distinct_count <= 5 and distinct_count > 0:
                distinct_values_sql = f"SELECT DISTINCT `{column_name}` FROM {table_name} WHERE `{column_name}` IS NOT NULL AND `{column_name}` != ''"
                cursor.execute(distinct_values_sql)
                distinct_results = cursor.fetchall()
                distinct_values = [str(result[column_name]) for result in distinct_results]
                return distinct_values
            else:
                # 否则返回一个示例值
                sample_sql = f"SELECT `{column_name}` FROM {table_name} WHERE `{column_name}` IS NOT NULL AND `{column_name}` != '' LIMIT 1"
                cursor.execute(sample_sql)
                result = cursor.fetchone()
                if result:
                    sample_value = str(result[column_name])
                    return [sample_value]
                else:
                    return []
    except Exception as e:
        print(f"查询字段 {table_name}.{column_name} 时出错: {e}")
        return []
    finally:
        if 'connection' in locals():
            connection.close()

with open('./table.json', 'r', encoding='utf-8') as f:
    tables = json.load(f)

# 读取现有的tables.json文件（如果存在）
save = []
try:
    with open('./tables.json', 'r', encoding='utf-8') as f:
        save = json.load(f)
except FileNotFoundError:
    save = []

# 处理每个表
for table in tables:
    # 检查是否已存在相同的表
    existing_table_index = -1
    for i, existing_table in enumerate(save):
        if existing_table.get('table_name') == table['table_name']:
            existing_table_index = i
            break

    case = {}   

    # 如果表已存在，使用现有的table_id，否则生成新的
    if existing_table_index != -1:
        case['table_id'] = save[existing_table_index]['table_id']
    else:
        case['table_id'] = str(uuid.uuid4())

    case['table_name'] = table['table_name']
    case['table_desc'] = table['table_desc']
    case['table_columns'] = []

    # 如果表已存在，获取现有字段的comments映射和column_id映射
    existing_comments = {}
    existing_column_ids = {}
    if existing_table_index != -1:
        existing_table = save[existing_table_index]
        for existing_column in existing_table.get('table_columns', []):
            existing_comments[existing_column['column_name']] = existing_column.get('comments', '')
            existing_column_ids[existing_column['column_name']] = existing_column.get('column_id', '')

    for column in table['columns']:
        # 如果表已存在且字段已存在，保留原有的column_id，否则生成新的
        column_id = existing_column_ids.get(column['column_name'], str(uuid.uuid4()))
        # 获取字段示例值
        sample_values = get_sample_value(table['table_name'], column['column_name'])
        
        # 如果示例值都没找到，说明全是null，is_asked设为0
        is_asked = 1 if sample_values else 0
        
        # 如果表已存在且字段已存在，保留原有的comments，否则使用新的
        comments = existing_comments.get(column['column_name'], column['column_desc'])
        
        case['table_columns'].append({
            'column_id': column_id,
            'column_name': column['column_name'],
            'column_type': column['column_type'],
            'comments': comments,
            'is_asked': is_asked,
            'column_values': sample_values,
            'is_enum': 0,
            'is_code': 0,
        })

    # 更新或添加表
    if existing_table_index != -1:
        save[existing_table_index] = case
        print(f"✓ 已更新表: {table['table_name']}")
    else:
        save.append(case)
        print(f"✓ 已添加新表: {table['table_name']}")

with open('./tables.json', 'w', encoding='utf-8') as f:
    json.dump(save, f, ensure_ascii=False, indent=4)
print(f"✓ 数据已保存到 tables.json")