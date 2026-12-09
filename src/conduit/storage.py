"""S3-style object storage abstraction.

The pipeline only talks to the ``ObjectStore`` interface, so the local
filesystem backend used here (and in tests) can be swapped for a real
S3 client later without changing any pipeline code. Keys look like S3
keys: ``raw/orders/2026-12-08/orders.csv``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol


class ObjectStore(Protocol):
    def put(self, key: str, data: bytes) -> None: ...
    def get(self, key: str) -> bytes: ...
    def exists(self, key: str) -> bool: ...
    def delete(self, key: str) -> None: ...
    def list_keys(self, prefix: str = "") -> list[str]: ...


class ObjectNotFoundError(FileNotFoundError):
    """Raised when a key does not exist in the store."""


class LocalObjectStore:
    """Filesystem-backed object store. Keys map to paths under ``root``."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        # Guard against keys escaping the root (e.g. "../...").
        resolved = (self.root / key).resolve()
        if self.root.resolve() not in resolved.parents and resolved != self.root.resolve():
            raise ValueError(f"key escapes store root: {key!r}")
        return resolved

    def put(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get(self, key: str) -> bytes:
        path = self._path(key)
        if not path.is_file():
            raise ObjectNotFoundError(f"no such key: {key!r}")
        return path.read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def delete(self, key: str) -> None:
        path = self._path(key)
        if path.is_file():
            path.unlink()

    def list_keys(self, prefix: str = "") -> list[str]:
        if not self.root.exists():
            return []
        keys = [
            str(p.relative_to(self.root))
            for p in sorted(self.root.rglob("*"))
            if p.is_file()
        ]
        return [k for k in keys if k.startswith(prefix)]
