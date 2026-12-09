import pytest

from conduit.storage import LocalObjectStore, ObjectNotFoundError


def test_put_get_roundtrip(tmp_path):
    store = LocalObjectStore(tmp_path)
    store.put("raw/orders.csv", b"a,b\n1,2\n")
    assert store.get("raw/orders.csv") == b"a,b\n1,2\n"
    assert store.exists("raw/orders.csv")
    assert not store.exists("raw/missing.csv")


def test_get_missing_key_raises(tmp_path):
    store = LocalObjectStore(tmp_path)
    with pytest.raises(ObjectNotFoundError):
        store.get("nope.csv")


def test_list_keys_with_prefix(tmp_path):
    store = LocalObjectStore(tmp_path)
    store.put("raw/a.csv", b"x")
    store.put("raw/b.csv", b"x")
    store.put("reports/r.json", b"x")
    assert store.list_keys("raw/") == ["raw/a.csv", "raw/b.csv"]
    assert len(store.list_keys()) == 3


def test_delete(tmp_path):
    store = LocalObjectStore(tmp_path)
    store.put("raw/a.csv", b"x")
    store.delete("raw/a.csv")
    assert not store.exists("raw/a.csv")


def test_key_cannot_escape_root(tmp_path):
    store = LocalObjectStore(tmp_path)
    with pytest.raises(ValueError):
        store.put("../escape.txt", b"x")
