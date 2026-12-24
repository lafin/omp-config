---
name: rust
description: "Use when writing, reviewing, or refactoring Rust: ownership and signatures, newtypes and enums, typed errors and panics, explicit bounds, checked arithmetic, unsafe, concurrency, Tokio async and cancellation, determinism, tests, Cargo dependencies, lints, and release profiles. Not for SQLite connections, transactions, schema, or queries (sqlite), evidence about a pinned external crate's behavior (source-driven-development), language-neutral API contracts (api-and-interface-design), or over-engineering-only review (leancode-review)."
license: MIT
metadata:
  upstream: "https://gist.github.com/auser/c3161f55a8393faa8af5ddda68c6befa"
  upstream_commit: "ac2e9cedc9f69d69398de98a0ab38d47c5b5baec"
  upstream_path: "rust-best-practices.md"
  adaptation: inspired
---

# Rust

Rules for `std` Rust applications and libraries. Priority order: correctness, safety, determinism, maintainability. Optimize only after measuring.

**MUST / MUST NOT** is required; an exception needs a written reason in the repository. **SHOULD / SHOULD NOT** is the default; departing from it needs a concrete reason in review.

## Scope

- SQLite access: also load `skill://sqlite`.
- Behavior of a pinned crate or toolchain that you cannot confirm locally: `skill://source-driven-development`.
- Vulnerability review at trust boundaries: `skill://security-review`.
- `no_std`, embedded, and kernel code need their own allocation and panic rules; apply only the parts that fit.

## Workflow

1. Read `Cargo.toml`, `rust-toolchain.toml`, the lint tables, and the module being changed. The repository's own rules win over this skill. Version-marked features need that toolchain or crate version.
2. Before writing a function, decide its input ownership, its limits, its error variants, and whether its output order matters.
3. Apply the rules below to the code you touch. Do not retrofit lints, profiles, or types onto unrelated code; report those gaps instead.
4. While working, run only the tests for the code you changed. When the change is complete, run the repository's checks once, or those in [Lints, profiles, checks](#lints-profiles-checks) if it defines none. Repeat a check only after it fails or the code it covers changes. Report the results.

## Types and states

- Use newtypes for IDs, offsets, lengths, units, and scores (`struct UserId(i64)`), not one bare `i64` or `String` for different kinds of identifier.
- Use enums instead of related `bool`s or sentinel values, and a policy enum or struct instead of `fn f(strict: bool, retry: bool)`.
- `Option<T>` means absence; never `""`, `0`, or `-1`. `Result<T, E>` is for failures the caller can recover from.
- Use type-state only when lifecycle decides which operations are legal and the extra types make the API clearer. Persisted or external state is a runtime enum.
- Keep items private. Widen to `pub(crate)`, then `pub`, only for a real consumer. Do not expose collections, locks, or third-party types that callers do not need.

## Ownership and allocation

- Borrow inputs the function only reads: `&str`, `&[T]`, `&Path`, not `&String`, `&Vec<T>`, `&PathBuf`, or an owned value. Pass small `Copy` values by value.
- Never clone to silence the borrow checker; fix the ownership model. A needed clone is visible and intentional.
- Name conversions by convention: `as_*` borrows cheaply, `to_*` may allocate, `into_*` consumes `self`.
- Prefer contiguous data with indexes or IDs over pointer-heavy graphs.
- Do not collect into a `Vec` only to iterate it again. Return `impl Iterator`, or use a plain `for` loop when it shows bounds and early exits better.
- Prefer generics, `impl Trait`, or enum dispatch. Use `dyn` for real runtime polymorphism at an outer boundary.
- Claim an allocation-free steady state only for a measured hot path. Document it under `# Allocation` and prove it with an allocation-counting test. A preallocated `Vec` is still on the heap, so do not call it "heapless".

## Bounds

Every operation that external input can grow, or that can run or accumulate indefinitely, MUST have an explicit limit: iterations, candidates, recursion, queues, output, temporary storage, retries, and concurrency. Work over input that is already bounded needs no second limit.

- At a limit, return a typed error or status (`CapacityError::Full { capacity }`). Never grow silently, drop or overwrite entries, retry forever, or switch to an unbounded fallback.
- No unbounded channels, task spawning, or recursion. Bound workers, queue capacity, and backpressure.
- Keep large buffers off thread stacks.

## Errors and panics

- Each library module returns a small typed error enum for its domain. `thiserror` is fine. Use `anyhow` only at the binary boundary.
- Wrap third-party errors in domain variants unless the coupling is intentional.
- Use `?` for plain propagation. Write translation, retry, rollback, and cleanup out explicitly.
- No `unwrap()` or `expect()` in production code; tests may use them.
- Panic only for a broken internal invariant, that is, a bug. Bad input, corrupt data, full capacity, I/O failure, and lock contention are errors. Document a possible panic under `# Panics`.
- `Display` writes to the formatter. Do not store preformatted context `String`s in errors.

## Arithmetic and trust boundaries

- Check lengths, offsets, capacities, and values from files, databases, config, or the network before they index or size anything: `checked_add`, `try_from`, `.get()`.
- Convert between integer and domain types with `TryFrom` or `From`, never `as`.
- Choose checked, saturating, or wrapping arithmetic on purpose and document it. Keep `overflow-checks = true` in the release profile.
- Validate external input in every build, never with `debug_assert!` alone.
- Never slice a `str` by an arbitrary byte offset (`&s[..n]`): it panics inside a multi-byte character. Use `.get(..n)`, `char_indices`, or `floor_char_boundary`.

`debug_assert!` is only for internal invariants already guaranteed by types or always-active checks. Release behavior must be the same without it, it must not guard `unsafe`, and its argument must have no side effect and no allocation: write `let ok = advance(&mut c); debug_assert!(ok);`.

## Unsafe and concurrency

- Set `unsafe_code = "forbid"`. `forbid` cannot be lifted by an inner `allow` or `expect`, so an exception lives in its own small crate that does not inherit the workspace lints. It needs a safe API, a `// SAFETY:` comment on every block stating each invariant, and Miri coverage where it applies.
- Never write `unsafe impl Send` or `unsafe impl Sync` without a written proof.
- Do not default to `Arc<Mutex<T>>`. Prefer one owner, bounded message passing, immutable shared data, or IDs into a store.

## Async (Tokio)

- Never block an async task: database calls, file I/O, and long computation go through `spawn_blocking`. A loop that runs for the life of the process gets its own `std::thread`; otherwise it holds a blocking-pool slot forever ([spawn_blocking](https://docs.rs/tokio/latest/tokio/task/fn.spawn_blocking.html)).
- A started `spawn_blocking` closure cannot be cancelled. A timeout or client disconnect drops only the waiting future; the closure still runs and may commit. Bound the work inside the closure.
- Dropping a runtime waits without limit for started blocking closures. When shutdown must be bounded, build the runtime in `main` and end it with `Runtime::shutdown_timeout`; `#[tokio::main]` cannot do this.
- Any future can be dropped at any `.await`: servers drop handlers when clients leave, and `select!` drops the losing branches. Leave no half-done state across an `.await`, and use only cancel-safe calls in a `select!` loop ([cancellation safety](https://docs.rs/tokio/latest/tokio/macro.select.html#cancellation-safety)).
- Release counters and claims with a drop guard, which runs on return, `?`, panic, and cancellation. A decrement written after an `.await` does not.
- Await every `JoinHandle` or use a `JoinSet`. A dropped handle detaches the task and hides its panic.
- Use `std::sync::Mutex` for plain data and never hold its guard across an `.await`. Use `tokio::sync::Mutex` only when the guard must live across one.
- Every network call has a timeout.

## Determinism

When output is compared, cached, hashed, or stored as canonical data:

- Make the sort order total: end it with a unique tie-breaker.
- Do not depend on `HashMap` or `HashSet` iteration order, thread scheduling, or IDs taken from atomics. Use `BTreeMap` or sort before output.
- Fix seeds, integer widths, endianness, serialized field order, and the order of multiple errors.
- Parallelism may change timing, never output bytes.

## Tests

- Name the condition and the result: `push_returns_full_when_capacity_reached`.
- Cover the edges the change can reach: empty, one, one under capacity, exactly full, maximum, malformed data, overflow, equal keys, repeated runs, and each recoverable error variant.
- Match the layer: unit tests for invariants, integration tests for public APIs and storage round trips, doc tests for public examples, property tests or fuzzing for parsers.
- When an optimization makes the logic hard to verify by reading (SIMD, `unsafe`, bit tricks, a custom algorithm), keep a readable reference implementation and a differential test against it.
- An allocation test uses a counting `#[global_allocator]` run with `--test-threads=1`. `GlobalAlloc` needs `unsafe`, so it lives in its own crate. It proves only the paths it runs.

## Docs and comments

- Comments explain why: invariants, compatibility, safety, measured trade-offs. If a type, constructor, or test can enforce the claim, enforce it there.
- Public items document what applies: `# Errors`, `# Panics`, `# Safety`, `# Allocation`, limits, ordering, complexity.
- Every `TODO` names an issue: `// TODO(#12): ...`.

## Dependencies and workspace

- Add a dependency only when local code would be worse. Set `default-features = false`, enable only needed features, and check the graph after feature unification.
- Commit `Cargo.lock`. Build scripts and proc macros run on the build machine, so review them as supply-chain code. Run `cargo deny check` or `cargo audit` when configured.
- Prefer versions at least 7 days old; compromised releases are often caught within hours. Rust 1.100 and later can enforce this in `.cargo/config.toml`:

  ```toml
  [registry]
  global-min-publish-age = "7 days"
  ```

  For an urgent security fix, override one update: `CARGO_RESOLVER_INCOMPATIBLE_PUBLISH_AGE=allow cargo update <crate> --precise <version>`.
- An application pins an exact release in `rust-toolchain.toml` and moves to each point release, because point releases fix miscompilations. A library that promises an MSRV tests it in CI.
- Keep core logic separate from adapters (storage, config, CLI, I/O, telemetry). Core code does not depend on CLI parsing, async runtimes, or telemetry.

## Lints, profiles, checks

Baseline for a new workspace. Add it to an existing one only on request.

```toml
[workspace.lints.rust]
missing_docs = "warn"
unsafe_code = "forbid"
unused_must_use = "deny"

[workspace.lints.clippy]
all = { level = "deny", priority = -1 }
pedantic = { level = "warn", priority = -1 }
allow_attributes_without_reason = "deny"
as_conversions = "deny"
dbg_macro = "deny"
expect_used = "deny"
indexing_slicing = "deny"
let_underscore_must_use = "deny"
panic = "deny"
string_slice = "deny"
todo = "deny"
unimplemented = "deny"
unreachable = "deny"
unwrap_used = "deny"

[profile.release]
overflow-checks = true

[profile.release-assertions]
inherits = "release"
debug-assertions = true
```

- Each member crate sets `[lints] workspace = true`; a crate that must not inherit has an empty `[lints]` table.
- Crate roots and integration test files may start with the line below. The `allow-*-in-tests` options in `clippy.toml` are not enough: they skip helper functions in integration tests.

  ```rust
  #![cfg_attr(test, allow(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::indexing_slicing, clippy::string_slice, reason = "tests may panic"))]
  ```

- Suppress a lint with `#[expect(lint, reason = "...")]` on the narrowest item, never for the whole workspace to fix one call site.
- A server does not set `panic = "abort"`: one panicking request would end the process instead of one task.

```sh
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features --locked -- -D warnings
cargo test --workspace --locked
```

If the workspace defines `release-assertions` and the change touches `debug_assert!`, arithmetic, or `unsafe`, also run `cargo test --workspace --locked --profile release-assertions` once.

In CI, set `CARGO_BUILD_WARNINGS=deny` where the toolchain supports it: Cargo's own lints, such as `unused_dependencies`, ignore `-D warnings`.

## Failure modes

- Cloning, or adding `Arc<Mutex<_>>`, to make a borrow error disappear.
- Using `debug_assert!` to validate input, or a timeout as the only bound on work.
- Assuming a timeout cancelled blocking work, or that code after an `.await` always runs.
- `#[allow]` for a whole crate because of one call site.
- Claiming code is allocation-free, or faster, from reading it.

## Output

Return the change, or review findings as `path:line`, the rule broken, the consequence, and the fix. Name the checks you ran and their results, and any MUST rule left unmet with its reason.

A caller-specified layout overrides this format; follow it exactly. When it asks for one line per field or newline-separated fields, start each field on its own line and keep each field on its one line, code inline, with no headings, fenced blocks, or extra lines.
