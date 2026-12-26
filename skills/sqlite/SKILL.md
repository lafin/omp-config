---
name: sqlite
description: "Use when writing or reviewing code that stores data in SQLite, in any language and especially Rust with rusqlite: connection setup and PRAGMAs, WAL and locking, SQLITE_BUSY, transactions, STRICT schemas, user_version migrations, queries and upserts, error codes, FTS5 integrity, backups, VACUUM, and corruption. Not for general Rust code (rust), other database engines, exploit review (security-review), or choosing an agent memory architecture."
license: MIT
metadata:
  provenance: repository-original
---

# SQLite

Rules for applications that own a SQLite database file. API names are from `rusqlite`; in another language use the driver's equivalent. The SQL, PRAGMAs, and locking rules are the same.

Rules worded with **MUST**, **never**, or **no** are required; an exception needs a written reason in the repository. The other rules are defaults; departing from one needs a concrete reason.

## Scope

- Rust outside the storage adapter: `skill://rust`.
- SQL injection or access-control review: `skill://security-review`.
- Behavior of a driver version that you cannot confirm locally: `skill://source-driven-development`.

## Workflow

1. Find the linked SQLite version (`SELECT sqlite_version()`), the function that opens connections, the migration mechanism, and who else opens the file. Features below are marked with the first SQLite release that has them. The repository's own rules win over this skill.
2. Apply the sections that the change touches. Never rewrite an existing schema or change durability settings unasked; report the gap.
3. Test against a file-backed database and report the results.

## Library and build

- The linked SQLite MUST be 3.51.3 or later when WAL is used, or a patch release with the backported fix (3.50.7, 3.44.6). Other versions from 3.7.0 to 3.51.2 have the WAL-reset bug: a commit on one connection during a checkpoint on another can lose committed pages and corrupt the file ([wal §11](https://www.sqlite.org/wal.html#the_wal_reset_bug)).
- With `rusqlite`, use the `bundled` feature so the crate version pins SQLite, and set `default-features = false` with the features you use: `cache` for `prepare_cached`, `backup` for `Connection::backup`. Assert `rusqlite::version_number() >= 3_051_003` in a test: `LIBSQLITE3_SYS_USE_PKG_CONFIG` links the host's SQLite in spite of `bundled`.
- Link exactly one copy of SQLite into a process. Two copies keep separate POSIX lock lists, and closing a file in one can drop the other's locks ([howtocorrupt §2.3](https://www.sqlite.org/howtocorrupt.html)). Check `cargo tree -i libsqlite3-sys` after adding a dependency.

## Opening a connection

One function creates every connection, applies these settings, and checks the values SQLite returns. *Per connection* settings are lost on close, so a connection that skips the function is a bug.

| Setting | Value | Scope | Why |
|---|---|---|---|
| `PRAGMA foreign_keys` | `ON` | per connection | Off by default ([foreignkeys §2](https://www.sqlite.org/foreignkeys.html)). |
| `PRAGMA journal_mode` | `WAL` | stored in the file | Readers and the writer do not block each other. Check that it returns `wal`; in-memory databases return `memory`. |
| `PRAGMA synchronous` | `FULL` | per connection | In WAL mode, `NORMAL` stays consistent, but a committed transaction can roll back after power loss ([pragma synchronous](https://www.sqlite.org/pragma.html#pragma_synchronous)). Use `NORMAL` only for data that may lose its last commits, with a written reason. |
| `PRAGMA fullfsync` | `ON` | per connection | On macOS, `fsync()` leaves data in the drive's cache, so `FULL` alone does not survive power loss. Other systems ignore it ([pragma fullfsync](https://www.sqlite.org/pragma.html#pragma_fullfsync)). It makes each commit take milliseconds, so batch writes. |
| busy timeout | explicit, configurable | per connection | Bounds the wait for a lock. `rusqlite` silently sets 5000 ms; plain SQLite waits 0 ms. |
| `PRAGMA trusted_schema` | `OFF` | per connection | Triggers and views in a crafted file cannot call functions with side effects ([security](https://www.sqlite.org/security.html)). |
| `SQLITE_DBCONFIG_DEFENSIVE` | on | per connection | Ordinary SQL cannot corrupt the file. |
| `SQLITE_DBCONFIG_DQS_DDL`, `SQLITE_DBCONFIG_DQS_DML` | off | per connection | Otherwise a misspelled `"column"` becomes a string literal ([quirks §8](https://www.sqlite.org/quirks.html)). |
| `PRAGMA secure_delete` | `ON` for sensitive data | per connection | Overwrites deleted content with zeros. FTS5 needs its own persistent `secure-delete` option too ([fts5 §6.13](https://www.sqlite.org/fts5.html#the_secure_delete_configuration_option)). |
| `PRAGMA journal_size_limit` | explicit | per connection | The WAL file does not stay at its peak size after a checkpoint. |
| `PRAGMA optimize=0x10002` | once, last | writer only | For long-lived connections, since 3.46.0. It writes statistics, so it fails on a read-only connection. |
| `PRAGMA application_id` | the application's fixed value | stored in the file | Set at creation. On open, a different non-zero value is a typed error, so the application never writes to another program's file. Read it and `user_version` before applying any other setting: `journal_mode = WAL` already writes to the file. |

Use `pragma_update` or `pragma_update_and_check`, not string formatting.

## Connections and concurrency

- One process owns the write path: one writer connection and a bounded set of readers opened with `SQLITE_OPEN_READ_ONLY`. Do not default to one connection shared behind a mutex.
- WAL needs shared memory, so every process using the file MUST be on one host. Never put the database on a network filesystem ([wal §1](https://www.sqlite.org/wal.html#overview)).
- Never carry an open connection across `fork()`. While any connection is open, never rename, unlink, or hard-link the database, or delete its `-wal` or `-shm` file ([howtocorrupt §1–2](https://www.sqlite.org/howtocorrupt.html)).
- Never open the database file with ordinary file APIs in a process that has a connection open, not even to hash it or read its header. On POSIX, closing that descriptor drops every lock the process holds on the file ([howtocorrupt §2.2](https://www.sqlite.org/howtocorrupt.html#_posix_advisory_locks_canceled_by_a_separate_thread_doing_close_)). `stat` is safe because it opens nothing.
- WAL reads can still return `SQLITE_BUSY` in rare cases ([wal §9](https://www.sqlite.org/wal.html#sometimes_queries_return_sqlite_busy_in_wal_mode)). Handle it as an error everywhere.
- Keep the automatic checkpoint. Run one by hand only when old bytes must leave the WAL, as after an erasure, and only on the writer.
- `PRAGMA wal_checkpoint(TRUNCATE)` reports a blocked checkpoint in its result row, not as an error: a first column of `1` means that the WAL was not truncated ([pragma wal_checkpoint](https://www.sqlite.org/pragma.html#pragma_wal_checkpoint)).

## Transactions

- Start every transaction that may write with `BEGIN IMMEDIATE` (`TransactionBehavior::Immediate`). A `DEFERRED` transaction that reads and then writes can fail with `SQLITE_BUSY_SNAPSHOT` when another connection committed in between. The busy timeout does not help; the whole transaction must restart ([rescode](https://www.sqlite.org/rescode.html#busy_snapshot)).
- Group related writes into one transaction. Each commit is a sync, and readers must not see half of a logical change.
- Keep transactions short: no network I/O, model calls, or waits on other tasks inside. A long read transaction also blocks checkpoints, and the WAL grows without limit ([wal §6](https://www.sqlite.org/wal.html#avoiding_excessively_large_wal_files)).
- Retry only the whole transaction, only on `SQLITE_BUSY` or `SQLITE_LOCKED`, and only up to a configured limit. Then return a typed error.
- Call `commit()` explicitly. Dropping a `rusqlite::Transaction` rolls it back.

## Schema

- Every new table is `STRICT` (3.37.0). Otherwise an `INTEGER` column stores a string without error ([stricttables](https://www.sqlite.org/stricttables.html)). Allowed types: `INT`, `INTEGER`, `REAL`, `TEXT`, `BLOB`, `ANY`.
- Row IDs are `INTEGER PRIMARY KEY`, which is the rowid. In a non-`STRICT` rowid table, any other primary key also needs `NOT NULL`, because SQLite allows NULLs in it ([quirks §5](https://www.sqlite.org/quirks.html)).
- Without `AUTOINCREMENT`, the ID of a deleted last row can be used again. Add it only when IDs leave the database and must never be reused.
- Write invariants as constraints: `NOT NULL` by default, `CHECK (kind IN ('fact', 'event'))`, `CHECK (score BETWEEN 0 AND 1)`. Application types guard the same rules; neither replaces the other.
- `length()` on text stops at the first U+0000, so a `CHECK (length(x) <= 10)` accepts a longer value with an embedded NUL. Reject U+0000 before the insert, and use `octet_length()` (3.43.0) for byte limits.
- Foreign keys have an explicit `ON DELETE` action and an index on every child key; without it, each parent delete scans the child table ([foreignkeys §3](https://www.sqlite.org/foreignkeys.html#fk_indexes)).
- Use one stored form per kind of value: timestamps as `INTEGER` Unix milliseconds in UTC, booleans as `INTEGER CHECK (x IN (0, 1))`.
- Use `WITHOUT ROWID` only for small rows with a non-integer or composite key, after measuring ([withoutrowid §4](https://www.sqlite.org/withoutrowid.html)).
- Strings use single quotes; identifiers use double quotes or none.

## Migrations

- `PRAGMA user_version` stores the schema version. Migrations are numbered steps compiled into the binary. Never edit an applied migration; add a new one.
- Each migration runs in one `IMMEDIATE` transaction that also sets `user_version`, so a crash leaves the old schema or the new one.
- A `user_version` newer than the binary knows is a typed error. Never open that file for writing.
- `ALTER TABLE` can rename, add a column, and drop a column with restrictions. Since 3.53.0 it can also set or drop `NOT NULL` and add or drop a named `CHECK`; adding one fails when an existing row violates it. Name every `CHECK` that a later migration may drop.
- For any other change, use the documented rebuild ([lang_altertable §8](https://www.sqlite.org/lang_altertable.html#making_other_kinds_of_table_schema_changes)):
  1. Turn `foreign_keys` off *before* `BEGIN`; the pragma does nothing inside a transaction.
  2. Create `new_X`, copy the rows, drop `X`, and rename `new_X` to `X`.
  3. Recreate indexes, triggers, and views.
  4. Run `PRAGMA foreign_key_check`. If it returns any row, roll back and return an error; otherwise commit. In both cases, then turn `foreign_keys` back on.
- Run `PRAGMA optimize` after a migration that creates indexes.

## Queries

- Bind every value (`?1`, `:name`). A table or column name that must vary comes from a fixed enum that returns static strings.
- Use `prepare_cached` for repeated statements and size the cache with `set_prepared_statement_cache_capacity`; the `rusqlite` default is 16.
- Every multi-row query has a `LIMIT` or streams rows, and every `ORDER BY` ends with a unique tie-breaker (`..., id`).
- Check hot queries with `EXPLAIN QUERY PLAN`. A test asserts the intended index (`SEARCH ... USING INDEX` or `USING COVERING INDEX`) and no full `SCAN` of a large table.
- Upsert with `INSERT ... ON CONFLICT (...) DO UPDATE`, not read-then-write. When the rows come from a `SELECT`, add `WHERE true` so that `ON` parses as the upsert clause ([lang_upsert §2.2](https://www.sqlite.org/lang_upsert.html)).
- Get generated values with `RETURNING` (3.35.0).
- Many small queries are cheap because there is no network round trip ([np1queryprob](https://www.sqlite.org/np1queryprob.html)). Prefer clear queries unless a measurement says otherwise.
- Read columns as their SQLite type, with `Option` for nullable ones, then convert with a checked conversion. A row that does not convert is a typed corruption error, never a panic or a default.

## Errors

Match codes, never message text. Use the primary code (`extended_code & 0xff`) for busy, locked, and corrupt, so that variants such as `SQLITE_BUSY_RECOVERY` are not missed. Use the extended code for constraints.

| Code | Meaning for the caller |
|---|---|
| `SQLITE_BUSY`, `SQLITE_LOCKED` | Retryable, with the limit above. For `SQLITE_LOCKED`, first finish or reset open statements on the same connection |
| `SQLITE_CONSTRAINT_UNIQUE`, `SQLITE_CONSTRAINT_PRIMARYKEY` | Already exists |
| `SQLITE_CONSTRAINT_FOREIGNKEY`, `_CHECK`, `_NOTNULL`, `_DATATYPE` | Domain validation error |
| `SQLITE_CORRUPT`, `SQLITE_NOTADB` | Corruption: stop writing and report. Exception: check the extended code first; `SQLITE_CORRUPT_VTAB` from an FTS5 integrity check is repaired with `'rebuild'` |
| `SQLITE_FULL`, `SQLITE_IOERR` | Visible error, never retried in a loop |

## Maintenance and backups

- Back up with `VACUUM INTO 'path'` or `Connection::backup`; both copy a live database consistently. Never use `cp` or a file-sync tool while a connection is open ([howtocorrupt §1.2](https://www.sqlite.org/howtocorrupt.html)).
- An interrupted `VACUUM INTO` leaves an incomplete file. A snapshot counts only after the command returned and `PRAGMA integrity_check` on the snapshot gave `ok`. `quick_check` misses a damaged index, which `VACUUM INTO` copies as it is ([lang_vacuum §2.1](https://www.sqlite.org/lang_vacuum.html#vacuum_with_an_into_clause)).
- For private data, create database and snapshot files yourself, empty, exclusively, and with mode 0600, before SQLite opens them; its default mode is 0644 ([compile options](https://www.sqlite.org/compile.html#default_file_permissions)). `VACUUM INTO` accepts an existing empty file, and `-wal` and `-shm` take the database's mode.
- Never put a database file next to another database's `-wal` file ([howtocorrupt §1.4](https://www.sqlite.org/howtocorrupt.html)).
- `PRAGMA quick_check` is O(N) and fits a health command. `PRAGMA integrity_check` is O(N log N) and also compares indexes with tables and checks `UNIQUE`. Neither checks foreign keys; use `PRAGMA foreign_key_check`. For the first two, any row other than `ok` is corruption; for `foreign_key_check`, each row is a violation.
- Neither check compares an external-content FTS5 index with its content table. Use `INSERT INTO ft(ft, rank) VALUES('integrity-check', 1)`; without the `1` it passes even when rows are missing. A mismatch is `SQLITE_CORRUPT_VTAB`; fix it with the `'rebuild'` command ([fts5 §6.7](https://www.sqlite.org/fts5.html#the_integrity_check_command)).
- Run `PRAGMA optimize` on the writer on a schedule, for example hourly. Do not schedule `VACUUM`: it rewrites the file and needs free space of up to twice its size.

## Tests

- Use file-backed databases in a temporary directory. `:memory:` has no WAL and no locking between connections, so it hides the failures above.
- Migrate from every earlier `user_version` to the latest, and refuse a newer one.
- Test busy handling with two connections: one holds `BEGIN IMMEDIATE`, the other gets the retryable error after its timeout and retry limit.
- Read back the pragmas set by the connection function.
- Test that a wrong-typed or out-of-range row returns the corruption error.

## Failure modes

- Raising the busy timeout to fix `SQLITE_BUSY_SNAPSHOT`.
- Setting `foreign_keys` once at creation, or inside a transaction.
- Trusting a green `:memory:` test for locking, WAL, or durability.
- Treating a returned `wal_checkpoint` or an existing snapshot file as success.
- Copying, hashing, or replacing the file under a live connection.

## Output

Return the change, or review findings as `path:line`, the rule broken, the consequence, and the fix. Name the SQLite version you relied on, the checks you ran and their results, and any required rule left unmet with its reason.

A layout that the caller specifies overrides this one; follow it exactly.
