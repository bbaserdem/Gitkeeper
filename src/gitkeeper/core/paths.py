import os
from pathlib import Path


def _xdg_home(env_var: str, fallback: str) -> Path:
    value = os.environ.get(env_var)
    if value:
        return Path(value).expanduser()
    return Path(fallback).expanduser()


def config_home() -> Path:
    return _xdg_home("XDG_CONFIG_HOME", "~/.config")


def data_home() -> Path:
    return _xdg_home("XDG_DATA_HOME", "~/.local/share")


def state_home() -> Path:
    return _xdg_home("XDG_STATE_HOME", "~/.local/state")


def default_config_path() -> Path:
    return config_home() / "gitkeeper" / "config.toml"


def default_db_path() -> Path:
    return data_home() / "gitkeeper" / "gitkeeper.db"


def default_log_path() -> Path:
    return state_home() / "gitkeeper" / "gitkeeper.log"


def default_state_path() -> Path:
    return state_home() / "gitkeeper" / "state.json"
