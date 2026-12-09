"""Extract stage: read CSV/JSON record files out of object storage."""

from __future__ import annotations

import csv
import io
import json


def parse_csv(data: bytes) -> list[dict[str, str]]:
    """Parse a CSV payload into a list of string-valued row dicts."""
    text = data.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    rows: list[dict[str, str]] = []
    for raw in reader:
        rows.append({(k or "").strip(): (v or "").strip() for k, v in raw.items()})
    return rows


def parse_json(data: bytes) -> list[dict[str, str]]:
    """Parse a JSON payload (a list of objects, or {"records": [...]})."""
    payload = json.loads(data.decode("utf-8"))
    records = payload["records"] if isinstance(payload, dict) else payload
    return [{str(k): ("" if v is None else str(v)) for k, v in row.items()} for row in records]


def parse_records(key: str, data: bytes) -> list[dict[str, str]]:
    """Pick a parser from the object key's extension."""
    if key.endswith(".json"):
        return parse_json(data)
    if key.endswith(".csv"):
        return parse_csv(data)
    raise ValueError(f"unsupported file type for key {key!r} (want .csv or .json)")
