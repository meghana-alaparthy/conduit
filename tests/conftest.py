import shutil
from pathlib import Path

import pytest

from conduit.pipeline import run_pipeline
from conduit.storage import LocalObjectStore

SEED_DIR = Path(__file__).resolve().parents[1] / "data" / "seed"


@pytest.fixture()
def store(tmp_path):
    lake = tmp_path / "lake"
    (lake / "raw").mkdir(parents=True)
    for name in ("customers.csv", "orders.csv"):
        shutil.copy(SEED_DIR / name, lake / "raw" / name)
    return LocalObjectStore(lake)


@pytest.fixture()
def warehouse_path(tmp_path):
    return tmp_path / "warehouse.db"


@pytest.fixture()
def loaded(store, warehouse_path):
    """A store + warehouse after one full pipeline run over the seed data."""
    report = run_pipeline(store, warehouse_path)
    return report, store, warehouse_path
