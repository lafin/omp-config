# Core loop and orchestrator

Read this for a bare `/skill:autoresearch` invocation (no subcommand word). Shared blocks (setup questions, preconditions, TSV, handoff, flags, eval checkpoints, chain, active marker) live in `skill://autoresearch/references/contracts.md`.

## Dispatch

Parse the invocation arguments in this order:

| Condition | Mode |
|---|---|
| `--classic` flag | **Classic** regardless of goal text |
| `--auto` flag | **Orchestrator** regardless of goal text |
| `Metric:` or `Verify:` present | **Classic**: the metric loop below |
| Free-form natural-language goal, no metric or verify | **Orchestrator**: see Orchestrator below |
| Nothing | **Setup wizard**: ask the setup questions below, then run Classic |

Print a banner on every invocation: `[autoresearch] mode: classic | orchestrator | wizard`.

## Classic loop

### Parse arguments

- `Goal:` — what to improve.
- `Scope:` or `--scope` — file globs the loop may modify.
- `Metric:` — what to measure.
- `Direction:` — `higher_is_better` or `lower_is_better`. If absent, derive it from the Goal and record it in `plan.md`; ask when the Goal does not settle it.
- `Verify:` — shell command that outputs a number.
- `Guard:` — optional safety command that must always pass.
- `Iterations:` or `--iterations` — integer N (default 25), or `unlimited`.
- `Repeats:` — Verify runs per measurement (default 3 at baseline; per iteration, 1 run when baseline noise is 0, otherwise at least 3 incumbent/candidate pairs); the metric is their median.
- `Min-delta:` — smallest gain worth keeping (default: the baseline noise, max minus min of the baseline repeats).
- `Cases:` — optional path Verify writes on every run: one row per scored case, `case<TAB>group<TAB>pass|fail|number`. `group` is the unit that shares a cause (source file, fixture family, data source, date). It gives the miss table, the denominator, and the fragility check.
- `--resume` — continue a stopped run (Resume below).
- `--evals`, `--evals-interval N`, `--chain <targets>`, `--no-fork`, `Forks: K`, `Guided: R` (contracts: Flags).

### Setup (if Goal, Scope, Metric, or Verify is missing)

Ask the user once, batching:

1. Goal: what do you want to improve?
2. Scope: which files? Suggest globs from the project.
3. Metric and Verify: how to measure; a shell command that outputs a number.
4. Guard: a safety command that must always pass (options: test command, build command, skip).

If all are provided inline, skip setup.

### Preconditions and safety screen

Apply the Preconditions and Verify safety screen blocks from the contracts, including the commit-signing check and the stale-marker rule.

Performance, latency, throughput, runtime, CPU, memory, allocations, binary size, power, energy, bandwidth, or compute-cost goals: read `skill://autoresearch/references/behavior-preserving-optimization.md` before the baseline. A `keep` is an exploratory incumbent, not proof that behavior is preserved.

### Baseline (iteration 0)

1. **Freeze the plan** before the first Verify run. Create `autoresearch/loop-<YYMMDD>-<HHMM>/` and write `plan.md`: Goal, Scope, Metric, Direction, Verify, Guard, Cases, Repeats, Min-delta, the result that would mean the goal failed, and the result that counts as inconclusive. Its `sha256` goes in the TSV as `# plan_sha256: <hash>`, and into git before the first Verify run: `git commit --allow-empty -m "autoresearch: plan <sha256>"` (the run directory is kept out of git, contracts: Run directory, so the commit is the only tamper-evident record of when the plan was fixed). A changed plan is a new run. Inputs outside git (datasets, downloaded fixtures, model files) are pinned in `plan.md`: their `shasum -a 256` lines, and the tool and package versions Verify uses. When Verify reads inputs outside git, save the lines with absolute paths as `inputs.sha256` in the run directory, and have Verify read the inputs by those same absolute paths (a worktree has no untracked or gitignored files); before each Verify run, in any worktree (incumbent and candidate too), run `shasum -a 256 -s -c <absolute path of run dir>/inputs.sha256` (silent on success); a mismatch is `crash`. With no such inputs, create no file and skip the check. Name each eligibility filter (a case excluded before scoring) in `plan.md`. A setting chosen after reading Verify output on the same cases is `exploratory`: only a held-out set can confirm it. List every group or case id inspected before the freeze (read outputs, debugged, used as examples) in `seen.txt` in the run directory and name it in `plan.md` as `Seen:`; those cases are exploratory too and never join a held-out set.
   **Prior runs.** Read every `autoresearch/*/handoff.json` whose `config` has the same Metric and Verify. Their `findings` (ruled-out ideas, open failing cases) seed Review, and an idea one of them ruled out is retried only with a stated reason it may now differ. `python3 scripts/orchestrate.py spent autoresearch` lists the held-out set ids every earlier run has spent, whether or not it was chained.
2. Run Verify `Repeats` times (at least 3) and take the median as the metric. Record `noise` = max minus min; it sets the `Min-delta` default. Record `denominator`: the number of rows in `Cases:`, else the count of scored items Verify or Guard reports (tests collected, files scored, requests sent). With neither, log `-` and say in the summary that coverage was unchecked. Time these runs. Before iteration 1, print the projected number of Verify runs and the wall time for the whole bound (per iteration when unbounded), fork rounds included. If the user gave a time limit, lower Iterations or Forks to fit it and say so.
3. **Known-bad check.** Make one deliberately bad change inside `Scope:` (break the code path the metric measures), in files with no uncommitted changes (if there are none, ask the user to commit or stash first), run Verify and Guard, then `git restore -- <those files>`. Verify must move in the wrong direction by more than `Min-delta`, or Guard must fail. A check pair that stays green on a known-bad change cannot catch a regression: fix the commands before the baseline counts.
   **Known-good check**, when the metric counts things found (detections, matches, bugs, recovered items): plant one known positive outside `Scope:` (a fixture, an injected signal, a seeded fault), run Verify, then remove it. Verify must recover it; a search that misses a planted positive cannot support a zero or a null. The planted case never enters the score or `Cases:`.
4. Write `loop-results.tsv`: the `# metric_direction:` and `# plan_sha256:` lines, the header (common columns, then `timestamp`, `guard_metric`, `noise`, `denominator`, `rival`), and the iteration-0 row with status `baseline`, delta `0`. Copy the baseline `Cases:` file to `cases-0.tsv` in the run directory.
5. When `noise` is above 0, add a git worktree outside the project tree at the baseline commit and tag that commit `autoresearch/incumbent`. Verify measures it there for paired runs (step 4 of the loop). Install dependencies there and confirm that Verify prints a number before iteration 1. Do the same for fork branches and the final-check worktree.
6. Write the active marker (contracts).

### Iteration loop (1 to N, or unbounded)

1. **Review.** Read the last 10-20 TSV lines, the prior runs' findings, and `git log --oneline -20`. After a `keep`, read `git diff HEAD~1` to see what moved the metric. With `Cases:`, pick one cause shared by failing cases in at least two groups, because a gain in a single group is reverted as `fragile`; aim the change at it. Name the strongest rival explanation for that miss (the `rival` column). Note what worked, what failed, what is untried.
2. **Modify.** Make ONE change toward the metric, inside `Scope:`: one idea, of any size. Replacing the current approach counts as one change; bundling unrelated ideas does not. The change must not read the `Cases:` file, expected outputs, or fixtures that hold the answers, and must not branch on a case id or name: that is leakage, logged `discard` whatever the metric says. Lookahead is leakage too: every input the change adds must exist before the outcome it predicts (no later rows, post-outcome fields, or labels computed after the event). A change that only moves a constant, threshold, or cutoff starts its description with `tune: <name>`. After 2 `discard` or `inconclusive` rows tuning one name, stop tuning it: the next change must come from another idea, not another cutoff for the same failed one.
3. **Commit.** Stage and commit with the prefix `experiment: <description>`. Record the SHA. With `Cases:`, `git diff HEAD~1 | grep -Fwf <(cut -f1 <cases file> | grep -v '^#')` lists diff lines naming a case id; read each hit for leakage before Verify.
4. **Verify.** When `noise` is 0, run Verify once and compute delta against the previous kept metric. Otherwise measure in pairs: run Verify on the incumbent worktree, then on the candidate, `Repeats` times (at least 3) alternating; delta is the median of the per-pair differences, so drift and load hit both sides. Improvement in the configured direction by more than `Min-delta` makes it a keep candidate.
   - **Coverage.** A `denominator` below the incumbent's means cases stopped being scored (collection error, skipped tests, a narrowed glob): status `coverage-loss`, whatever the metric says. An unscored or unannotated case is unknown, never a pass or a negative, and a `0/0` (no eligible case) is no opportunity, never a pass or a fail.
   - **Fragility.** With `Cases:`, run `python3 scripts/orchestrate.py fragile --direction <Direction> <incumbent cases> <candidate cases>` on a keep candidate. `fragile <group>` means the gain disappears when one group is left out: status `fragile`.
5. **Guard** (if configured). Run Guard. A failure reverts the change regardless of the metric.
6. **Decide.**
   - `keep` — metric improved, coverage held, the gain is `robust` (with `Cases:`), and guard passed; the commit stays. Move the incumbent worktree and tag to it.
   - `discard` — metric worsened or did not improve, or Guard failed; `git revert HEAD --no-edit`.
   - `inconclusive` — metric improved by no more than `Min-delta` (within noise); `git revert HEAD --no-edit`. Counts as no `keep` for fork-and-flush and plateau.
   - `coverage-loss` — fewer cases scored than the incumbent; `git revert HEAD --no-edit`.
   - `fragile` — the gain rests on one group; `git revert HEAD --no-edit`. Log the group in the description.
   - `crash` — Verify or Guard failed to run; `git revert HEAD --no-edit`.
   - `no-op` — no change was made this iteration.
   - `hook-blocked` — a git hook blocked the commit. Undo only your own change: `git restore --staged --worktree -- <files you changed>` for files that had no uncommitted edits before it, reverse your edit by hand in files that did, and delete files you added.
   - `metric-error` — Verify output was not a valid number; `git revert HEAD --no-edit`.
7. **Log.** Append the TSV row (common columns plus `timestamp`, `guard_metric`, `noise`, `denominator`, `rival`). With `Cases:`, copy the candidate file to `cases-<iteration>.tsv`.
8. **Eval checkpoint.** With `--evals`, run the checkpoint when `iteration % interval == 0` (contracts).
   - **Fork-and-flush.** Unless `--no-fork`, at a scheduled round or after 5 iterations with no `keep`, run one round from the incumbent per `skill://autoresearch/references/fork-and-flush.md` before the next iteration. Its branch iterations count toward N.
9. **Bounded check.** When bounded and `iteration >= N`, exit the loop.

### Summary

**Final check** before the summary, when any change was kept: re-run Verify from a fresh worktree at the final commit (no build cache, no incumbent state), with `shasum -a 256 -s -c <absolute path of run dir>/inputs.sha256` passing first (when inputs outside git are pinned): changed inputs mean the result is not reproduced. A result that misses the kept metric by more than `Min-delta` is reported as not reproduced, and the run status is `BOUNDED`. A fresh run on the same cases is a recount, not a replication; only a held-out set gives new evidence.

**Mechanism control** before the summary, when any change was kept and the summary names why it worked: make one placebo variant at the final commit, the same kind and size of change with the named mechanism removed or scrambled (an instruction block of the same length with irrelevant content, a shuffled table, the lookup with its keys permuted), and measure it against the baseline the same way. A placebo gain within `Min-delta` of the kept gain means the gain is real but its cause is not the named one: report it as `cause unsupported` and drop the mechanism from the verdict. Revert the placebo; log it as a `discard` row with `control:` in the description.

**Hand recount** before the summary, when any change was kept and `Cases:` is set: pick 1 to 3 decisive rows (the cases the kept changes turned from fail to pass, or moved most) and re-derive each verdict without Verify, by running the case directly or reading its source. A disagreement means the scorer, not the change, may have moved the metric: report the run as not reproduced, status `BOUNDED`, and name the case.

Print: total iterations, kept and discarded counts, starting metric → best metric reached by any branch or the leader, improvement percentage, the top 3 most effective changes, fork rounds run and which moved the incumbent, wins by kind (random vs guided). Then four lines: **verdict** (goal met, disproved per `plan.md`, or inconclusive), **observed vs baseline** with the denominator, and the result with each `plan.md` eligibility filter removed in turn (a verdict that flips without one filter names it in the limitation), **limitation** (the strongest reason the result may not hold: exploratory settings, a small group count, coverage unchecked, not reproduced), and **next test** (the one measurement that would most change the verdict). A run with no `keep` is a result: report which ideas were ruled out. Label every check not frozen in `plan.md` (added after seeing results or after review) `post hoc`: it may qualify the verdict, never support it.

### Finish

Write `handoff.json` (`source: "loop"`, `findings`: the ruled-out ideas and open failing cases, `config`: goal, scope, metric, direction, verify, cases, `limitation`, `next_test`), remove the incumbent worktree and tag, delete the active marker, then run any chain (contracts).

### Resume (`--resume`)

Only for a stale marker (contracts: stale-marker rule) whose run directory still exists. Read `plan.md` and check its hash against `# plan_sha256:` and against an `autoresearch: plan <sha256>` commit reachable from `HEAD` (`git log --format=%s | grep -Fx "autoresearch: plan <sha256>"`); either mismatch refuses. Re-screen Verify and Guard. Stay on the loop branch. Revert an `experiment:` commit that has no TSV row, then confirm `git diff --quiet <last kept commit>` (the last `keep` row, a fork round's winner, or the baseline); if it differs, stop and report. Rebuild the incumbent worktree, rewrite the marker, and continue numbering from the last TSV row. Count earlier hypotheses as stale: re-read the TSV and `git log` before the next change.

## Orchestrator

Activated by a plain-language goal without `Metric:` or `Verify:`. The deterministic seam is `python3 scripts/orchestrate.py` (path relative to the skill directory); all routing logic lives there. Its subcommands: `classify`, `next-hop`, `units`, `plateau`, `screen-cmd`, `verdict`, `validate-state`, `screen-state-predicate`.

### Goal archetypes

| Archetype | Trigger keywords | Mode | Preset pipeline |
|---|---|---|---|
| `ship-ready` | ship, release, deploy, publish, production-ready, merge | loop | probe, debug, fix, regression, ship |
| `optimize-metric` | improve, optimize, increase, reduce, faster, smaller, coverage, score | loop | plan, (classic loop), holdout-verify, evals |
| `fix-broken` | fix, broken, failing, error, crash, bug, can't run, tests fail | loop | debug, fix, regression |
| `harden` | security, vulnerability, audit, OWASP, CVE, harden, lock down | loop | security, fix, security |
| `build-feature` | build, add, implement, create, new feature, acceptance test | loop | (acceptance-test derive), debug, fix, regression |
| `explore` | understand, explore, investigate, what does, how does, edge cases | loop | probe, scenario, plan |
| `document` | document, wiki, generate docs, explain codebase, write guide | dispatch | learn |
| `what-to-build` | what should I build, ideas, improvements, PRD, roadmap | dispatch | improve |
| `decide-design` | which approach, compare options, design decision, architecture choice | dispatch | reason |

Keyword matching is fuzzy: partial matches and synonyms qualify. When a goal matches several archetypes prefer the more specific one (`fix-broken` over `explore`; `ship-ready` over `fix-broken` when "ship" is explicit). When ambiguous, show the top two candidates in the confirm step and let the user choose. Presets are starting pipelines; the router may skip, repeat, or reorder steps from observed state.

### Two modes

- **Orchestration loop** — the goal has an external mechanical Success predicate: a shell command whose value can be compared across cycles. Used by `ship-ready`, `optimize-metric`, `fix-broken`, `harden`, `build-feature`, `explore`. Progress is objective (Units remaining falls) and the loop ends on convergence or a safety backstop.
- **Single-pass dispatch** — no mechanical predicate (`document`, `what-to-build`, `decide-design`). Route once to `learn`, `improve`, or `reason`, let it self-terminate, then report. No loop, no Plateau counter, no ship gate.

The test: can the orchestrator verify "done" without re-running the subcommand? Yes → loop; no → dispatch.

### Orchestration loop steps

1. **Classify.** `python3 scripts/orchestrate.py classify "<goal>"` prints a first guess and falls back to `explore`. If the table's keywords point to another archetype, use the table and show both in the confirm step.
2. **Derive predicate.** Reuse `skill://autoresearch/references/plan.md` logic to produce a concrete Success predicate: exact shell command plus expected output. For `optimize-metric`, run the full plan derivation.
3. **Confirm.** Ask the user once, showing archetype, mode, the concrete predicate (command and expected output), and the terminal choice (`stop-at-verified` or `proceed-to-ship`). Misclassification is caught here, not mid-run.
4. **Round-0 dry-run.** Prove the predicate runs and returns a value. Run `screen-cmd` on every derived command. Print the projected cycle budget. Write `orchestrator-state.json` with the predicate verbatim and `validate-state` it. Write the active marker. Stop here when `--dry-run` is set.
5. **Loop until the predicate is met:**
   1. Assess state from cheap signals: the last `handoff.json`, the regression verdict, the error count, plus an affected-test run only when the last hop changed code and its handoff has no test result for the current commit.
   2. `python3 scripts/orchestrate.py validate-state orchestrator-state.json`, then `next-hop orchestrator-state.json` → next subcommand.
   3. Run that subcommand's reference with its own bounded inner loop.
   4. Record the hop outcome ∈ `progressed`, `no-op`, `failed`, `blocked`.
   5. Fold the hop's `handoff.json` into `orchestrator-state.json` (hop handoffs stay unchanged; two state objects, no overlap).
   6. `python3 scripts/orchestrate.py units <results.json>` recomputes Units remaining; append it to `units_remaining`. Write `results.json` with four non-negative numbers: `failing_tests`, `open_hard_regressions`, `metric_delta` (distance to target), and `metric_target` (above 0; use `metric_delta` 0 and `metric_target` 1 when there is no metric).
6. **Stop conditions**, checked after each hop:
   - Predicate met → ship gate only when `ship` is in the pipeline and `terminal_choice` is `proceed-to-ship`; otherwise treat a `ship` hop as `DONE` and report `CONVERGED`.
   - `cycle` above the ceiling (default 50, `--max-cycles N`) → stop and report `CEILING`. Checked first: fork rounds never extend a reached ceiling.
   - `plateau orchestrator-state.json` exits 0 → unless `--no-fork` or `fork_rounds_since_progress` is already 2, run one fork-and-flush round (`skill://autoresearch/references/fork-and-flush.md`), add 1 to `fork_rounds_since_progress`, and continue; otherwise stop and report `PLATEAU`. Exit 3 → stop and report `BLOCKED`. Reset the counter to 0 whenever units improve. Before calling `verdict`, write `plateau` (true when `plateau` exits 0, else false) and `ceiling` (true when `cycle` is above the ceiling) to the state.
   - A hop outcome `blocked` or `failed` with no alternative route → checkpoint, stop, report `BLOCKED`.

### Router decision table

`next-hop` reads `orchestrator-state.json` and applies the first matching rule. Signals are cheap reads; never re-run the full suite just to route.

| State signal | Next hop |
|---|---|
| `errors_remaining > 0` | `fix` |
| `regression_verdict` is `UNSTABLE` | `regression` |
| `untested_gaps > 0` | `debug` |
| `pending_verify` is true | `verify` (fresh independent acceptance check) |
| none of the above, archetype `ship-ready` | `ship` |
| none of the above, any other archetype | `DONE` (exit the loop) |

Always write `errors_remaining`, `regression_verdict` (`"none"` until a regression hop has run) and `untested_gaps`: `next-hop` exits 2 when one is missing. `fix`, `regression`, `debug`, and `verify` take priority. On `DONE` or `ship` while the predicate is unmet, run the next unused preset step other than `ship` instead. An absent `pending_verify` counts as false. `next-hop` vocabulary: `fix`, `regression`, `debug`, `verify`, `ship`, `DONE`. The rows above for plateau, blocked hops, and exhausted pipelines are not `next-hop` outputs: the orchestrator applies them from the stop conditions and uses `regression` as the convergence re-check when all preset steps are spent and the predicate is still unmet.

`verdict orchestrator-state.json` synthesizes the stop word. Vocabulary: `CONVERGED` (Units remaining is 0, no plateau or ceiling flag; prints `ship=yes`), `CEILING` (checked first), `FORK` (plateau with fewer than 2 `fork_rounds_since_progress`), `PLATEAU`, `BLOCKED` (prints `ship=no`). It takes the current units from the last numeric element of `units_remaining`. `plateau` accepts the state JSON (uses `units_remaining`; any element that is not a non-negative number or `"unknown"` is `BLOCKED`) or a newline history file; `--window N` sets the window (default 5).

### Independent verify and overfit guard

Never optimize and accept against the same signal. For `optimize-metric` and `build-feature`, the acceptance check runs on a held-out set (a fresh scenario set or holdout assertions) separate from the `units` signal used to choose the change. Name each held-out set with a stable id. Before its first score, `python3 scripts/orchestrate.py split-check --seen <run dir>/seen.txt <development cases> <held-out cases>` must print `ok`: a shared group or case id makes the set a recount, not a test, and a seen one makes it exploratory. `python3 scripts/orchestrate.py spent autoresearch <id>` must also print `ok`: it reads every earlier run's ledger, chained or not. Freeze the candidate before scoring it, score a held-out set once, then append its id to `holdout_spent` in the state (and in `handoff.json`). A set whose id is in `holdout_spent` is never scored again, in this run or a chained one: a retry after a failure needs a new held-out set with a new id. When a high-impact change is accepted on the working signal, set `pending_verify` in the state; `next-hop` then routes to a `verify` hop, dispatched to `reason` or `predict` as an independent adversarial check, before `DONE` or ship. Run the hop once, with `predict Depth: shallow` or `reason Rounds: 2`. Check each objection yourself against the code or with a command. An objection you reproduce becomes an open gap (`untested_gaps`); log the others as rejected, with the evidence. Then set `pending_verify` to false. The hop never approves ship.

### Build-feature: TDD ladder

`build-feature` has no pre-existing metric, so progress is `green-assertion-count` (monotone integer, higher is better). Keep a change that turns a red sub-test green; revert a change that regresses a green sub-test. A floor guard prevents reverting scaffolding commits that compile and add no new failures but pass zero new tests. When the scope is large and net-new (greenfield, no existing test suite), advise the user to plan the build separately rather than grinding cycles.

### Orchestrator safety invariants

- Never auto-approve ship, deploy, or push. The orchestrator never passes `--auto` to `ship`; deploy always needs explicit user approval. The orchestrator deletes the active marker before it invokes `ship`.
- Data migration stays behind the anchored DB-URL allowlist from `skill://autoresearch/references/regression.md`: host exactly `localhost`, `127.0.0.1`, or a container hostname, or a database name with a `_test` / `_ci` suffix. A bare substring does not qualify; anything else is refused.
- `screen-cmd` runs on every derived command before the loop starts AND on every command read from a persisted state file on resume. Persisted commands are never trusted: resume re-screens the pinned predicate with `screen-state-predicate` and refuses on `refuse`.
- No un-screened commands mid-loop: the loop cannot introduce shell commands that bypass `screen-cmd`.
- The predicate is pinned, not re-derived. Round 0 writes it verbatim into the state; every cycle and every resume reuses that exact string.
- Validate the ledger before routing: `validate-state` gates the state file; a malformed ledger is not trusted.
- Independent verify before convergence (above).
- Cycles whose `units` is `unknown` (for example a runner crash) are excluded from the Plateau counter; repeated `unknown` routes to `BLOCKED`.

### Glossary

| Term | Meaning |
|---|---|
| Goal archetype | Classification of the natural-language goal into one of the nine categories above |
| Success predicate | Exact shell command plus expected output that defines "done" for orchestration-loop goals |
| Units remaining | Scalar of open gaps (failing tests, errors, metric delta); lower is better; computed by `units` |
| Plateau | Units remaining flat or worse for N consecutive computed cycles (default 5); oscillation that nets zero also qualifies |
| Orchestration loop | The cycle-bounded assess → route → run → record loop for predicate-bearing archetypes |
| Single-pass dispatch | One-shot routing to a self-terminating subcommand; no loop, plateau, ceiling, or ship gate |
| Independent verify hop | A `verify` step (`reason` or `predict`) that checks an accepted high-impact change against a fresh signal; gated by `pending_verify` |
| Holdout-verify | Acceptance check on a held-out set, separate from the `units` signal, to prevent overfitting the metric; it shares no group with the development cases (`split-check`), is scored once, then listed in `holdout_spent` |

### Orchestrator finish

Append one row per hop to `orchestrator-results.tsv` (contracts: columns `hop`, `metric` = Units remaining). On stop, write `handoff.json` (`source: "orchestrator"`, `status`: `CONVERGED` → `COMPLETE`, `PLATEAU`/`CEILING`/`BLOCKED` → `BOUNDED`, user stop → `USER_INTERRUPT`; `findings` = open gaps; `config` = goal, archetype, predicate, terminal choice), delete the active marker if it is still present, and report the stop word.
