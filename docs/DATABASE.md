# Database management — v2.4 (SQLite profile)

## Supported profile
The application still executes SQLite SQL through `app.db()`. SQLAlchemy 2 is installed and used to parse database URLs in the new utilities. **This is not a SQLAlchemy ORM or Alembic migration of the runtime. PostgreSQL and MySQL/MariaDB are unsupported in this release.** The app rejects their URLs instead of silently using SQLite.

Default: `SONIQ_DATA/soniq.db` (the default SONIQ_DATA is the project `data/` directory). For an alternative local SQLite file, set `DATABASE_URL=sqlite:///data/soniq.db` or an absolute file URL. On Windows, e.g. `$env:DATABASE_URL='sqlite:///C:/soniq-data/soniq.db'`. Keep `SONIQ_DATA` pointing to the matching authorized audio and artwork directory. Do not run two application versions against the same live database. Foreign keys remain enabled by the connection helper. The existing schema uses SQLite DDL, placeholders, triggers, `BEGIN IMMEDIATE`, conflict clauses, text-serialized JSON and epoch timestamps; see `DATABASE_AUDIT_V23.md` for the exact original schema and counts of portability patterns.

## ER diagram, data dictionary, and constraints
See [DATABASE_DICTIONARY.md](DATABASE_DICTIONARY.md), generated from a fresh v2.4 database. It contains Mermaid entities/relations, FK actions, actual column definitions, primary keys, check/unique constraints, all stored indexes and triggers. Some inherited tables lack primary keys or full FK indexing; the dictionary does not imply a 3NF schema. The three new mood tables have primary keys, explicit foreign keys, and indexes on their FK columns. `mood_estimated` is added to tracks at startup; provider metadata is marked estimated. Demo tags are authored metadata, not inferred emotions.

## Safe database copy and backup
Stop or leave the SQLite app running; `sqlite3.Connection.backup` takes a consistent database snapshot. Media files are not included; coordinate an app shutdown if copying the media directory for a restorable application snapshot. A copy can be inspected without modifying the original.

```powershell
python -m soniq.db.transfer --from sqlite:///data/soniq.db --to sqlite:///backup/soniq.db --dry-run
python -m soniq.db.transfer --from sqlite:///data/soniq.db --to sqlite:///backup/soniq.db
```

The destination must not already exist. The utility verifies schema definitions, SQLite identity sequences, each table's row count and SHA-256 of sorted typed row encodings, `integrity_check`, and `foreign_key_check` before publishing the file via an atomic same-volume hard link. Source reads use read-only SQLite connections. Dry-run does not create a target. Use an NTFS or other hard-link-capable filesystem. Failed writes do not overwrite an existing database. A terminated process can leave an unpublished temporary file; clean it up after verifying the final target. The checksum approach is in-memory per table and not a streaming/batch solution for arbitrarily large databases.

## Neutral CSV export/import (SQLite schema only)
```powershell
python -m soniq.db.export --from sqlite:///data/soniq.db --out ./backup/neutral
python -m soniq.db.import --from ./backup/neutral --to sqlite:///backup/restored.db
```
The output directory must not exist. Each table is exported as CSV with a header and typed JSON cell encoding (NULL vs empty string, integers, floats, Unicode strings and base64 binary values). The manifest records schema/file hashes and row hashes. Import runs in a new temporary database: creates tables, loads rows before triggers, restores sequences, creates indexes/views/triggers, checks row/schema hashes and foreign keys, commits and only then publishes the destination. **Import only dumps you generated or fully trust: schema SQL is executable, and hashes detect corruption, not maliciously replaced manifests.** The dump includes private account data, session hashes and password hashes; restrict file permissions, never upload to a public repo and do not share it. Separate media is never embedded in the database export.

## Restore safely
1. Stop the server and back up the current database and its media tree separately. Preserve the existing database as a fallback.
2. Import or transfer the saved data into a **new** file and review the printed verification results. Do not replace an active SQLite database or discard WAL files manually.
3. Point `DATABASE_URL` to the new file and `SONIQ_DATA` to the corresponding copied media tree. Launch the app. If the restore is incorrect, stop and use the prior file. No automatic destructive restore UI is supplied.

Admin-only `GET /api/admin/db/health` reports actual SQLite integrity status and FK errors. It uses the existing role check and reports `portable_runtime: false`, `migration_revision: null`, `pool: null`. Scheduled backups, restore UI, WAL tuning and connection pooling have not been added.

## Moving to PostgreSQL: blocked prerequisites
A true dialect-independent runtime requires replacing all SQLite statements and triggers with SQLAlchemy repository/service methods, normalizing the inherited tables, versioning the DDL and data migration in Alembic, then running the API and concurrency suite on an actual PostgreSQL instance. Only after that should a cross-dialect transfer be enabled and verified. The new transfer/import CLI refuses PostgreSQL; no untested migration commands or claims of PostgreSQL support are supplied. Docker, PostgreSQL driver and PostgreSQL server were unavailable in the build environment.

Actual example verification: `TRANSFER_VERIFICATION.json` (synthetic seeded fixture; row counts and checksums for all tables). The full offline test run includes Unicode, emoji, 64-bit integer bounds, blobs, NULL/empty strings, timestamps encoded as text, sequence retention and tamper rejection. No physical media is part of the database round trip. See `TEST_REPORT.md` for the current run.
