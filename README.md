# Conduit

An AWS-style data integration platform. It moves operational data — customers and orders — through a pipeline: ingest files from object storage, validate and reconcile them, load them into a warehouse, and answer analytical queries over the warehouse.

I built it because most ETL demos stop at "load a CSV into a database." The interesting part of real data work is everything around the load: catching bad rows without losing the good ones, proving the warehouse matches the source, and making the same pipeline work whether the storage is a local folder or S3. So Conduit is built around those pieces — a storage abstraction, a validation stage that rejects rows instead of crashing, and a reconciliation report at the end of every run.

Everything runs offline. The object store is a local folder by default, the warehouse is SQLite, and the SQL is standard enough to move to PostgreSQL as-is. The Lambda-style handlers take real S3 event shapes, so the same code can be wired to S3 notifications later.

## What it does

- Ingests CSV/JSON customer and order records from S3-style object storage (local filesystem backend included)
- Validates every row — required fields, valid dates, known regions/channels, positive quantities and prices, known customers, no duplicate ids — and records rejected rows instead of failing the run
- Transforms records (line totals, year/month parts, normalized casing) and loads them into a warehouse (`dim_customers`, `fact_orders`)
- Reconciles each run: source counts and revenue vs. warehouse, orphan orders, duplicate ids — and writes a Markdown report
- Answers analytical queries: revenue by region, monthly order trends, top customers, revenue by category, data-quality report
- Exposes the pipeline and the queries over a FastAPI service, and through a CLI

## Quickstart

Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

# load the seed data into the local object store and run the pipeline
python scripts/load_seed.py
python -m conduit.cli run
```

That loads 24 customers and 48 orders (plus 4 intentionally bad rows, so you can see validation and reconciliation working) and prints a run report. The warehouse lands at `data/warehouse.db`, run reports at `data/lake/reports/`.

## Try it

```bash
# analytical queries over the warehouse
python -m conduit.cli query revenue-by-region
python -m conduit.cli query monthly-trends
python -m conduit.cli query top-customers
python -m conduit.cli query data-quality
python -m conduit.cli report

# ingest your own file, then run the pipeline against it
python -m conduit.cli ingest --file my-orders.csv --key raw/orders.csv
python -m conduit.cli run
```

Or run the API:

```bash
uvicorn conduit.app:app --reload
```

Interactive docs at `http://localhost:8000/docs`.

```bash
curl -X POST http://localhost:8000/pipeline/run \
  -H "Content-Type: application/json" \
  -d '{"customers_key": "raw/customers.csv", "orders_key": "raw/orders.csv"}'

curl http://localhost:8000/queries/revenue-by-region
curl http://localhost:8000/queries/data-quality
```

## How the pipeline works

```
raw/customers.csv ─┐
                   ├─ extract ─► validate ─► transform ─► load ─► warehouse
raw/orders.csv ────┘                                        │
                                              reconcile ────┘
```

1. **Extract** — reads CSV/JSON objects out of storage (`src/conduit/extract.py`).
2. **Validate** — every row gets checked against the rules in `src/conduit/validate.py`. Bad rows are recorded in `rejected_records` with the field and the reason; good rows keep going.
3. **Transform** — line totals, year/month parts, normalized casing (`src/conduit/transform.py`).
4. **Load** — upserts into `dim_customers` / `fact_orders` after applying the migrations in `sql/migrations/` (`src/conduit/warehouse.py`).
5. **Reconcile** — source counts and revenue vs. warehouse, orphan and duplicate checks, Markdown report (`src/conduit/reconcile.py`).

The Lambda-style handlers in `src/conduit/handlers.py` take real S3 event shapes (`handle_s3_event`) and a direct-invoke shape (`handle_ingest`), so the pipeline can be triggered by an S3 ObjectCreated notification without changing the pipeline code.

## Project structure

```
conduit/
├── src/conduit/
│   ├── app.py         # FastAPI service: ingest, pipeline runs, queries
│   ├── cli.py         # CLI: ingest, run, query, report
│   ├── config.py      # settings from env (lake root, warehouse path)
│   ├── storage.py     # S3-style object store interface + local backend
│   ├── extract.py     # CSV/JSON parsing
│   ├── validate.py    # data-quality rules
│   ├── transform.py   # normalization, derived fields
│   ├── warehouse.py   # schema migrations, loading, counts
│   ├── queries.py     # analytical queries (revenue, trends, quality)
│   ├── reconcile.py   # source-vs-warehouse reconciliation report
│   ├── pipeline.py    # orchestration: extract → validate → transform → load
│   ├── handlers.py    # Lambda-style S3 event handlers
│   └── models.py      # Customer / Order records
├── sql/
│   ├── migrations/    # warehouse schema (SQLite + PostgreSQL compatible)
│   └── queries/       # the analytical queries as plain SQL
├── data/seed/         # anonymised seed customers + orders (4 bad rows on purpose)
├── scripts/
│   └── load_seed.py   # copies seed data into the local object store
├── tests/             # pytest, offline — storage, validation, pipeline, API
├── Dockerfile
├── requirements.txt
└── LICENSE
```

## Configuration

- `CONDUIT_LAKE_ROOT` — object store root (default `data/lake`)
- `CONDUIT_WAREHOUSE_PATH` — warehouse file (default `data/warehouse.db`)
- `CONDUIT_HOST` / `CONDUIT_PORT` — API bind address (default `127.0.0.1:8000`)

## Running tests

```bash
pytest
```

Tests use temporary storage and a temporary warehouse, so they run offline in seconds and leave nothing behind.

## Tech stack

Python 3.12, FastAPI, SQLite (PostgreSQL-compatible SQL), pytest, Docker.

## License

MIT — see [LICENSE](LICENSE).
