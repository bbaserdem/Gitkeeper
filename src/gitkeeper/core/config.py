from __future__ import annotations

import os
from pathlib import Path
from typing import List

from pydantic import BaseModel, Field, field_validator

from .paths import default_config_path, default_db_path


class Config(BaseModel):
    root: Path = Field(default_factory=lambda: Path("~/Projects"))
    db_path: Path = Field(default_factory=default_db_path)
    ignore: List[str] = Field(default_factory=list)

    @field_validator("root", "db_path", mode="before")
    @classmethod
    def _expand_path(cls, value):
        if isinstance(value, Path):
            return value.expanduser()
        if isinstance(value, str):
            return Path(value).expanduser()
        return value


def resolve_config_path() -> Path:
    override = os.environ.get("GITKEEPER_CONFIG_FILE")
    if override:
        return Path(override).expanduser()
    return default_config_path()


def load_config() -> Config:
    path = resolve_config_path()
    if not path.exists():
        return Config()

    try:
        import tomllib
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise RuntimeError("Python 3.12+ is required for tomllib") from exc

    data = tomllib.loads(path.read_text())
    return Config(**data)
