from pathlib import Path
from typing import Any, Dict
from jinja2 import Environment, FileSystemLoader


_TEMPLATE_DIR = Path(__file__).parent / "prompts"

_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATE_DIR)),
    autoescape=False,  # prompts are plain text; avoid HTML entity escaping like &#34;
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_prompt(template_name: str, context: Dict[str, Any] | None = None) -> str:
    tpl = _env.get_template(template_name)
    return tpl.render(**(context or {}))


