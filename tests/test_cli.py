import json

import pytest

from conduit.cli import main


def test_cli_run_and_query(monkeypatch, tmp_path, store, warehouse_path):
    monkeypatch.setenv("CONDUIT_LAKE_ROOT", str(store.root))
    monkeypatch.setenv("CONDUIT_WAREHOUSE_PATH", str(warehouse_path))
    assert main(["run"]) == 0
    assert main(["query", "revenue-by-region"]) == 0
    assert main(["query", "data-quality"]) == 0
    assert main(["report"]) == 0


def test_cli_query_rejects_unknown_name():
    with pytest.raises(SystemExit):
        main(["query", "nope"])
