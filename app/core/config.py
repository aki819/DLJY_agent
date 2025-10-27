import yaml
from typing import Any, Dict


class Settings:
    def __init__(self, data: Dict[str, Any]) -> None:
        self.raw = data
        self.mysql = data.get("mysql") or data.get("sql_server") or {}
        self.agent = data.get("agent", {
            "max_loops": 3,
            "default_business_id": "bs_dljy",
            "default_db_type": "mysql",
        })
        self.nl2sql_defaults = data.get("nl2sql_defaults", {
            "table_infos": [],
            "dept_info": [],
            "final_dept_info": {},
            "if_all_dept": True,
            "if_recall_dept": False,
        })
        self.fetch_chunk_size = (data.get("mysql", {}).get("fetch_chunk_size")
                                  or data.get("fetch_chunk_size") or 50000)


def load_settings(path: str = 'config/config.yaml') -> Settings:
    with open(path, 'r', encoding='utf-8') as f:
        cfg = yaml.load(f, Loader=yaml.FullLoader)
    # Backward compatibility: map existing sql_server section to mysql
    if 'mysql' not in cfg and 'sql_server' in cfg:
        # keep existing keys, add defaults
        cfg['mysql'] = cfg['sql_server']
    return Settings(cfg)


settings = load_settings()


