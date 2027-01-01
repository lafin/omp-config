---
description: Review a topic, fix verified HIGH and MEDIUM findings, and repeat until a fresh full review finds only LOW findings.
---

# /review-and-fix

Invocation: `/review-and-fix [--max=N] <topic>`

Examples:

- `/review-and-fix security`
- `/review-and-fix --max=3 performance in src/api`
- `/review-and-fix correctness of all changes`

## Arguments

Parse only `$ARGUMENTS`.

- `<topic>` is required. Treat all non-flag text as one topic.
- `--max=N` sets the maximum repair iterations. The default is `3`.
- `N` MUST be an integer from `1` through `20`.
- Reject an unknown flag, a conflicting repeated flag, or an empty topic.
- On rejection, show the invocation syntax and stop without changing files.

The topic defines both the review lens and optional scope text. Do not replace the requested topic with a general review.

Resolve the scope in this order:

1. Use paths, globs, commits, or scope terms that the topic names.
2. Otherwise, use staged, unstaged, untracked, and deleted files in the current Git workspace.
3. If the workspace has no changes, use the smallest repository area that contains the topic's entry points.

Include direct callers, consumers, tests, schemas, and configuration only when they prove the reviewed contract. Exclude dependency caches, generated build output, session data, and logs unless the topic names them.

## Severity

Every finding MUST use one severity:

- `HIGH`: A supported path can cause an exploit, data loss, serious incorrect behavior, a crash, or a public-contract break. No reasonable workaround exists.
- `MEDIUM`: A supported path has a reproducible defect or material risk. The impact is bounded or a workaround exists.
- `LOW`: The issue is minor hardening, maintainability, usability, or an unlikely edge case. The fix is optional.

Severity depends on impact only. A large fix, or a fix that needs changes in several modules, is never a reason for a lower severity. Do not report style preferences without an observable consequence.

A finding MUST contain:

- stable ID;
- severity;
- path and line, when available;
- short title;
- concrete evidence;
- user or system impact;
- smallest safe fix.

Omit uncertain claims. Put missing evidence in review coverage instead of a finding.

## Agent routing

Delegate when the scope is too large for one context or when a check needs independence from the author of the fix. A small review needs only the post-fix reviewer; see [Efficient review](#efficient-review).

Use these agents first:

- `scout`: scope discovery and shard planning for a large review;
- `reviewer`: correctness, reliability, performance, architecture, tests, UI, UX, accessibility, external API contracts, and general topics;
- `security-reviewer`: security, authentication, authorization, privacy, and secret-handling topics;
- `deep-verifier`: independent evidence checks, severity checks, and cross-shard deduplication;
- `fixer`: implementation of confirmed findings.

Delegate with the `task` tool. Select the generic default task agent only when no specialist matches the topic. Use `sonic` only for mechanical inventory or counting.

Agent results are evidence, not orders. When a finding or a verdict conflicts with the source you can read, check the source and decide, and record the reason.

The controller owns scope, iteration state, finding IDs, deduplication, reports, stop decisions, and verification.

## Efficient review

First measure the resolved scope. Count review lines as changed lines for a diff scope and total lines for a snapshot scope. A review is small when it has at most 5 files and at most 500 review lines. It is large when it has more than 20 files or more than 3000 review lines.

For a small review, the controller does the review, candidate verification, and fixes itself, including the steps below that name `deep-verifier` or `fixer`. After a fix, dispatch one fresh matching reviewer for the full scope. That review is both the post-fix review and the closing review.

One review pass misses defects that a second independent pass finds. For a medium or large review, run two independent passes over the full scope before the first fix:

- **Module pass**: each shard is a group of files with one module or contract.
- **Flow pass**: each shard is an end-to-end behavior that crosses modules. Examples are a request from client to storage, startup and shutdown, recovery after a failure or configuration change, and install and rollback. The reviewer follows the behavior through every module, including its error paths.

For a medium review, one reviewer per pass is enough.

For a large review:

1. Dispatch one `scout` to return paths, module boundaries, contracts, the main end-to-end flows, and a shard plan for each pass.
2. Do not shard only by equal line counts.
3. Target at most 15 files or 2500 review lines per module shard. Limit a flow shard to the code on its path.
4. Dispatch both passes in one `task` batch, with at most six shards per pass.
5. Dispatch more waves only after the current wave reaches its barrier.
6. Send agents paths, the topic, scope rules, and the diff base. Use `NONE` as the diff base for a snapshot scope. Do not paste source files or full diffs into prompts.
7. Within one pass, do not assign one file to multiple module shards unless two topic specialists are necessary.
8. In a post-fix review, keep accepted results for unchanged shards. Re-review only dirty shards and their direct contract closure.

Do not tell a reviewer to skip a known defect. When findings are open, list them in the task with this text: "These defects are known. Report one again when you find a worse trigger, another affected place, or evidence for a different severity."

Every review task MUST skip builds, linters, formatters, and test suites. The controller runs verification once after the fix wave.

The bundled reviewers have their own severity scales, and `reviewer` skips defects that the patch did not introduce. State in every review task: "Existing defects in the assigned paths are in scope, whether or not a patch introduced them. Use this task's HIGH, MEDIUM, and LOW definitions and its fields instead of your own." Include the definitions from [Severity](#severity).

Require each review task to return structured data with these fields:

- `findings`: finding records without controller IDs;
- `reviewed_paths`: paths inspected for the assigned topic;
- `unreviewed_paths`: paths that need more evidence, with a reason.

If a reviewer reports an unreviewed in-scope path, reassign that path before the review is complete.

## Evidence and deduplication

After each review wave:

1. Assign each raw candidate a temporary ID in the form `C<iteration>-<shard>-<number>`.
2. Send every proposed `HIGH` and `MEDIUM` candidate to `deep-verifier` in `VERIFY` mode. Also send a `LOW` candidate when its stated impact fits the `MEDIUM` definition, or when it breaks the same rule as a `HIGH` or `MEDIUM` candidate.
3. Reject, downgrade, or confirm each candidate from fresh evidence.
4. For each confirmed or downgraded candidate, require the broken invariant and its `sites`: every place and trigger in the repository that breaks the invariant, not only the reported one. Rate the severity over all sites together.
5. Check the reason for each downgrade. Restore the severity when the reason is the size of the fix, a fix needed in another module, or a plan to track the rest separately.
6. When more than one candidate remains, send confirmed and downgraded candidates to `deep-verifier` in `DEDUPLICATE` mode.
7. Merge duplicate `LOW` candidates by root cause and affected contract.
8. Keep the highest supported severity, not the highest proposed severity.
9. Assign stable finding IDs in the form `I<iteration>-F<number>`. One invariant with all its sites is one finding.
10. Fix a `HIGH` or `MEDIUM` finding only with a `CONFIRMED` or `DOWNGRADED` verification decision. Before you fix a finding first reported as `LOW`, check its evidence in the source yourself.

For a large candidate set, partition verification by module. Dispatch at most six independent `deep-verifier` tasks in one batch.

A changed path invalidates only findings and clean-review evidence that depend on that path or its contract closure.

## Repair loop

An iteration uses one confirmed review state, one fix wave, one verification step, one post-fix review, and, when no `HIGH` or `MEDIUM` finding remains, one closing review.

Build the initial confirmed review state before the first iteration. A later iteration MUST reuse the review state at the end of the prior iteration.

Run this loop:

1. Use the current confirmed review state.
2. If no `HIGH` or `MEDIUM` finding remains, report the iteration and stop.
3. Group confirmed `HIGH` and `MEDIUM` findings by file ownership and dependency order.
4. Dispatch `fixer` agents for disjoint path groups in one `task` batch.
5. Serialize fixes that touch the same file or public contract. When the sites of one finding are in several modules, give all of them to one fixer, or serialize the fixers.
6. A fixer MUST address the root cause at every listed site and preserve unrelated user changes. A finding with an open site stays open.
7. A fixer MUST update affected callers, tests, schemas, and documentation when the contract requires it.
8. A fixer MUST NOT run project-wide validation while sibling fixers are active.
9. Fix a `LOW` finding only when the fix is local, safe, and requires no extra dependency or public behavior change.
10. Recheck every fixer rejection with `deep-verifier`. Remove the finding only when fresh evidence disproves it.
11. If a fixer needs an obtainable in-scope path, expand exclusive ownership and redispatch the finding in this iteration.
12. If a fixer needs unavailable information or access, keep the finding open. Complete steps 13 through 18 for the other findings, report the iteration, then stop with `BLOCKED`.
13. Ensure that every dispatched finding has one applied, verified-rejected, or blocked outcome.
14. Run the narrowest existing formatter and focused verification command for each changed contract. For a `HIGH` or `MEDIUM` finding, that includes a check of each listed trigger that fails without the fix. When the project cannot test a trigger, record the reason.
15. Track verification as `PASS`, `FAIL`, or `N/A` for each finding. A finding with an unchecked trigger and no reason is not `PASS`.
16. Keep an original finding open until its verification is `PASS` or justified `N/A`.
17. Re-review every changed path and its direct contract closure with the matching review specialist. Give the reviewer each fixed invariant and its sites, and ask for a trigger or place that still breaks it. Verify new candidates as in [Evidence and deduplication](#evidence-and-deduplication).
18. Merge the post-fix results with unchanged clean-shard evidence and unchanged open findings. Count a finding as fixed only when verification passed or is justified `N/A`, and post-fix review no longer reproduces it.
19. If no `HIGH` or `MEDIUM` finding remains, run the closing review: one pass over the full resolved scope with fresh reviewers and shards that differ from the earlier passes. Different shards change how the scope is divided, not the topic or the scope. Verify its candidates and add them to the review state.
20. Report the iteration.
21. If `HIGH` or `MEDIUM` findings remain and the iteration count is below `--max`, start the next iteration from this review state.

When verification fails, keep each affected original finding open. Add a separate finding only when evidence proves a distinct defect and its severity. Use `BLOCKED` for an unavailable tool, environment, permission, or required oracle.

## Stop rules

Stop with one status:

- `CLEAN`: The current review state has no findings.
- `LOW_ONLY`: The current review state has only `LOW` findings.
- `LIMIT_REACHED`: `--max` repair iterations completed and `HIGH` or `MEDIUM` findings remain, including findings from the last closing review.
- `BLOCKED`: A required review, fix, or verification step needs information or access that tools cannot obtain.
- `USAGE`: The invocation is invalid.

`LOW` findings never start another iteration. Report them as optional work.

Do not claim `CLEAN` or `LOW_ONLY` from agent consensus alone. The resolved scope MUST have complete topic coverage. Every path changed by a fixer MUST have post-fix review coverage. After any fix, the last closing review MUST have found no verified `HIGH` or `MEDIUM` finding.

## Iteration report

After every iteration, print exactly one brief report before any next iteration:

```text
Iteration <n>/<max>: found HIGH <n>, MEDIUM <n>, LOW <n>; fixed HIGH <n>, MEDIUM <n>, LOW <n>; remaining HIGH <n>, MEDIUM <n>, LOW <n>; verification <PASS|FAIL|N/A>.
```

Counts are finding counts, not patch or file counts.

## Final report

Return:

```text
Status: <CLEAN|LOW_ONLY|LIMIT_REACHED|BLOCKED|USAGE>
Topic: <topic>
Scope: <brief resolved scope>
Iterations: <used>/<max>
Fixed: HIGH <n>, MEDIUM <n>, LOW <n>
Remaining: HIGH <n>, MEDIUM <n>, LOW <n>
Closing review: <new HIGH <n>, MEDIUM <n>, LOW <n>, or NOT RUN with reason>
Verification: <commands and results, or N/A with reason>
```

List remaining findings after the record. Keep each finding to one line with ID, severity, path, line, and title. Then list each in-scope path that could not be reviewed, with the reason.
