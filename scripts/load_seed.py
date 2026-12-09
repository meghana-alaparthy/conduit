"""Copy the seed data into the local object store (default data/lake)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from conduit.config import get_settings  # noqa: E402


def main() -> None:
    settings = get_settings()
    seed_dir = ROOT / "data" / "seed"
    for name in ("customers.csv", "orders.csv"):
        dest = settings.lake_root / "raw" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(seed_dir / name, dest)
        print(f"copied {name} -> {dest}")
    print("done. Run: python -m conduit.cli run")


if __name__ == "__main__":
    main()
