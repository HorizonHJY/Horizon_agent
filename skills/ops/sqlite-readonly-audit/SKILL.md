---
name: sqlite-readonly-audit
description: Use when reviewing a SQLite schema, migration, index, or slow query: read-only snapshot, WAL-safe open, EXPLAIN-only gate, and table-rebuild checks.
---

# SQLite read-only audit

Use before approving a schema change, migration, new index, or a query that will scan a growing table. The audit must never write to the shared database.

## 1. Snapshot first

Never point the audit at the live file. Make a consistent copy with the backup API, restrict permissions, pull it, and remove the remote copy:

```bash
ssh <host> 'umask 077; sqlite3 <db> ".backup /tmp/snapshot.db"'
scp <host>:/tmp/snapshot.db /tmp/snapshot.db
ssh <host> 'rm -f /tmp/snapshot.db'
chmod 600 /tmp/snapshot.db
```

Run every query against `/tmp/snapshot.db`. State the snapshot time and size in the report.

## 2. Open strictly read-only, with a WAL fallback

```python
import sqlite3
sqlite3.connect(f"file:{path}?mode=ro", uri=True)
```

A `.backup` copy keeps `journal_mode=wal`. On an older Python/SQLite a `mode=ro` open can fail with `unable to open database file`; retry once with:

```python
sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
```

`immutable=1` is safe only for a private snapshot nobody else writes. If both opens fail, report both errors; do not fall back to the live file.

## 3. Inventory schema and volume

Read these pragmas and keep the output as evidence:

```sql
PRAGMA page_size; PRAGMA page_count; PRAGMA freelist_count;
PRAGMA journal_mode; PRAGMA foreign_keys; PRAGMA busy_timeout;
PRAGMA quick_check;
SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';
PRAGMA table_info(<table>);
PRAGMA index_list(<table>); PRAGMA index_info(<index>);
PRAGMA foreign_key_list(<table>);
SELECT COUNT(*) FROM <table>;
```

Flag: tables without a primary key, foreign-key columns with no index whose leftmost columns match the full FK tuple, tables over 100k rows, empty tables, and duplicate index definitions. A composite FK needs one index whose leftmost columns equal the whole FK column tuple in declaration order; separate single-column indexes do not cover it.

## 4. Gate the query plan

Run `EXPLAIN QUERY PLAN <sql>` and read for `SCAN` on a growing table and temporary B-trees used for sort or group. To reject non-read statements, compile the input with `EXPLAIN <sql>` on the read-only connection and inspect the opcode rows:

```python
cur = conn.execute("EXPLAIN " + sql)
for row in cur.fetchall():
    opcode = row[1]
    if opcode in WRITE_OPCODES:  # Insert, Update, Delete, OpenWrite, Create*, Drop*
        raise ValueError("only read-only SELECT statements are allowed")
```

Reject a write transaction (`Transaction` with `p2 != 0`). Let the driver reject multiple statements (`ProgrammingError`); do not reject a semicolon inside a string literal. Test `WITH x AS (SELECT 1) DELETE FROM t` and `SELECT ';' AS s` explicitly. `ATTACH` is inert because the statement is only compiled, never executed.

## 5. Check a migration on a copy

SQLite cannot drop a `NOT NULL` constraint with `ALTER TABLE`. When a column becomes nullable, rebuild the table inside one transaction:

1. Take a backup and confirm the source row and child-row counts.
2. `CREATE TABLE <table>_new (...)` with the target schema.
3. `INSERT INTO <table>_new SELECT ... FROM <table>` for every column.
4. `DROP TABLE <table>; ALTER TABLE <table>_new RENAME TO <table>;`
5. Recreate every index from `sqlite_master`/`index_list`.
6. Run the migration twice; the second run must be a no-op and counts must match.

Check that child rows still join by unchanged ids, that `PRAGMA foreign_keys` is off by default, and that a failed migration leaves the old table usable.

## 6. Report

Return: `Verdict: PASS | PASS WITH P2 | BLOCK`, snapshot time/size, table and row counts, the plan lines that matter, and P1/P2 as `file:line — what breaks — required fix`. A P1 is data loss, a write path on production, an unbounded scan on a growing table, or a migration without a tested copy and rollback. Do not list style nits.

## Check it worked

- The audit file's bytes and mtime are unchanged after the run.
- A WAL-mode snapshot opens with either URI.
- CTE-prefixed DELETE/INSERT/UPDATE are rejected; a SELECT with a semicolon in a literal is accepted.
- The second migration run is a no-op and row/child counts match.
