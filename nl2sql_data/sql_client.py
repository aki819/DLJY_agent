import requests
import json

def post_nl2sql_auto(question, tb_infos, business_id, db_type, dept_info, final_dept_info=None, if_all_dept=False, stream=False, if_recall_dept=False):
    url = "http://36.150.165.80:32227/v2/chat/text_to_sql"
    header = {"Content-Type": "application/json;charset=utf-8"}
    query = {
        'project_id': business_id,
        'business_id': business_id,
        'trace_id': "123",
        'created': 123456,
        'table_infos': tb_infos,
        'question': question,
        'use_icl': True,
        "enable_schema_linking": False,
        "db_type": db_type,
        'stream': stream,  # 关键点：由参数控制
        'history': [],
        'dept_info': dept_info,
        'final_dept_info': final_dept_info,
        'if_all_dept': if_all_dept,
        'if_recall_dept': if_recall_dept
    }
    data = json.dumps(query).encode("utf-8")
    if stream:
        response = requests.post(url=url, headers=header, data=data, stream=True)
        sql = None
        for line in response.iter_lines(decode_unicode=True):
            if line:
                # print(line)
                # 将string转换为json
                line = json.loads(line)
                if 'sql' in line:
                    sql = line['sql']
        return sql

    else:
        response = requests.post(url=url, headers=header, data=data)
        result = response.json()
        # print(result)
        response = result.get('response', {})
        sql = None
        for case in response:
            if 'sql' in case:
                sql = case['sql']
        return sql

# 调用方式
# question = '''查询2024年3月20日5点直调负荷预测和真实值的差值'''
# table_infos = []
# business_id = "bs_dljy"
# db_type = 'mysql'
# dept_info = []
# final_dept_info = {}
# if_all_dept = True
# if_recall_dept = False

# # 非流式调用
# print('非流式输出:')
# sql = post_nl2sql_auto(question, table_infos, business_id, db_type, dept_info, final_dept_info, if_all_dept,stream=False, if_recall_dept=if_recall_dept)
# print(sql)
# 流式调用
# print('\n流式输出:')
# sql = post_nl2sql_auto(question, table_infos, business_id, db_type, dept_info, final_dept_info, if_all_dept, stream=True, if_recall_dept=if_recall_dept)
# print(sql)