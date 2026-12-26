# Architecture Adapter: Databases & Data-Processing Systems

- **Support status:** `explicitly_supported`
- **Signals:** SQL/DDL, migrations (Alembic, Flyway, Prisma, Goose, Diesel), ORM models, ETL/stream pipelines, storage engines, query builders.
- **Primary risk focus:**
  - **Security:** SQL/Cypher/NoSQL injection, missing row-level/tenant scoping, over-privileged DB roles, unencrypted sensitive columns/backups, secrets in DSN/logs.
  - **Functional & Data Integrity:** migration reversibility & rolling-deploy safety (expand-and-contract), FK/unique/check constraints, NULL semantics (`NOT IN` with NULL!), timezone/collation quirks, duplicate ingestion.
  - **Reliability:** transaction boundaries & isolation anomalies (write skew, lost update), deadlocks, partial batch failures, crash/WAL recovery, unbounded scans exhausting RAM/connections.
  - **Mathematical:** aggregation precision (float vs. numeric/decimal), window-function frame bounds, skew/partition balancing, checkpoint offsets.
  - **Architectural:** schema vs. code drift, N+1 queries, missing indexes on join/filter keys, retention/PII deletion consistency across replicas and caches.
