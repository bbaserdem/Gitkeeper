import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

from .paths import default_state_path


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_state() -> Dict[str, str]:
    path = default_state_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}


def update_state(key: str) -> None:
    path = default_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    state = read_state()
    state[key] = _now()
    path.write_text(json.dumps(state, indent=2, sort_keys=True))
