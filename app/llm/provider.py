from typing import Any, Dict, List, Tuple
from tools.llm_api import llm_api


def chat(messages: List[Dict[str, str]], **kwargs) -> Tuple[str, bool]:
    # messages: [{"role": "system|user|assistant", "content": "..."}, ...]
    return llm_api(messages, **kwargs)


