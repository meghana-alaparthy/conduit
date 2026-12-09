"""Runtime settings, read from the environment with local defaults.

CONDUIT_LAKE_ROOT       root directory of the object-storage backend
CONDUIT_WAREHOUSE_PATH  SQLite warehouse file (PostgreSQL-compatible SQL)
CONDUIT_HOST / CONDUIT_PORT  API server bind address
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    lake_root: Path
    warehouse_path: Path
    host: str = "127.0.0.1"
    port: int = 8000

    @classmethod
    def from_env(cls) -> "Settings":
        root = _project_root()
        lake = os.environ.get("CONDUIT_LAKE_ROOT", str(root / "data" / "lake"))
        warehouse = os.environ.get(
            "CONDUIT_WAREHOUSE_PATH", str(root / "data" / "warehouse.db")
        )
        return cls(
            lake_root=Path(lake),
            warehouse_path=Path(warehouse),
            host=os.environ.get("CONDUIT_HOST", "127.0.0.1"),
            port=int(os.environ.get("CONDUIT_PORT", "8000")),
        )


def get_settings() -> Settings:
    return Settings.from_env()
