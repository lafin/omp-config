# omp-config

Canonical [OMP](https://github.com/can1357/oh-my-pi) configuration: skills, task agents,
slash commands, hooks, extensions, and model presets. The repository is an OMP
extension package; files here are the source of truth.

| Path | Contents |
|---|---|
| `skills/<name>/SKILL.md` | Skills, loaded on demand via `skill://<name>` |
| `agents/*.md` | Task agents (`deep-verifier`, `fixer`, `designer`, `cad-engineer`; the last two run on the `designer` and `cad` roles) |
| `commands/*.md` | Slash commands (`/review-and-fix`). Start autoresearch with `/skill:autoresearch [<subcommand>] ...`; omp's built-in `/autoresearch` is a different loop |
| `hooks/pre/*.ts` | Hooks (`leancode`, `autoresearch`) |
| `extensions/*.ts` | Extensions listed in `package.json#omp.extensions` (`dir-context`, `kessel-refusal`, `agterm-status`) |
| `presets/*.yml` | `--config` overlays (`kessel-claude-home`, `kessel-claude-work`) |

## OMP

Load the package from each profile's `config.yml`
(`~/.omp/profiles/<profile>/agent/config.yml` or `~/.omp/agent/config.yml`):

```yaml
extensions:
  - /<path>/omp-config
skills:
  enableSkillCommands: true
```

OMP discovers `skills/`, `agents/`, `commands/`, and `hooks/pre/` next to
`package.json`, and imports the extensions it lists. Restart omp after changing
the configuration or any file. With `enableSkillCommands`, each skill is also
invocable as `/skill:<name>`.

For skills only (for example, an isolated evaluation profile), register the
directory instead of the package:

```yaml
skills:
  customDirectories:
    - /<path>/omp-config/skills
```

Presets overlay a package-loading profile:
`omp --profile home --config /<path>/omp-config/presets/kessel-claude-home.yml`.

`hooks/pre/leancode.ts` keeps leancode active by appending its state to the
session once per mode change, and again after a compaction or `/clear`. It registers
`/leancode lite|full|ultra|off`. The selected mode persists for the current OMP
process; a new process starts in `full`. Outside a package-loading profile, pass
it with `--extension <path>/hooks/pre/leancode.ts`.

`extensions/kessel-refusal.ts` reports Kessel redirect and Anthropic server-side
fallback response signals immediately, plus terminal assistant safety refusals.
These are manual-only notices, not automatic recovery or evidence of a completed
answer. Cache warming, subagents, and side requests can emit the same signals;
notices can repeat for each provider response. Headerless retries and later runs
do not inherit earlier signals. The extension sends no requests, changes no
messages, writes no session state, and never navigates the transcript.

Use `/tree` to rewind for manual rephrasing or `/compact` to potentially release
an existing redirect. Neither guarantees that the requested model answers;
rewinding does not undo file or command side effects. To disable the notices in
a profile using normal package discovery, set
`disabledExtensions: [extension-module:kessel-refusal]`. Explicit CLI
`-e extensions/kessel-refusal.ts` loading overrides that disablement in omp 18.20.0.

`extensions/agterm-status.ts` reports the session's state on its
[agterm](https://agterm.com/) sidebar row through `agtermctl`: active while the
agent works, blocked on `ask`, tool approvals, plan reviews and errored turns,
completed (auto-reset) when the turn settles, idle on exit. Subagents and non-TUI
runs never write, and it does nothing outside agterm or in an omp started from an
agent's tool shell. Once the transcript exists it pins
`omp <profile/config/model flags> --restore <session file>` as the pane's restore
command, so agterm's **Re-run commands** restore mode (`agtermctl restore mode
rerun`) reopens each pane's own conversation and continues an interrupted turn;
`/exit` clears the pin. Under the row it keeps the repo's git state as the session
info line (`🌿 main ● 3 ↑2`, agterm's `claude-git-info` recipe format), refreshed
each turn and cleared on exit. Requires `agtermctl` on `PATH`.

## Validation

```sh
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-validation.txt
python3 scripts/validate_skills.py
python3 evals/run.py --check
python3 -m unittest discover -s tests
python3 -m unittest discover -s skills/autoresearch/tests
bun test tests/leancode_hook.test.ts tests/autoresearch_hook.test.ts tests/dir_context.test.ts tests/kessel_refusal.test.ts tests/agterm_status.test.ts
```

The validators check skill metadata, provenance, links, license notices, Python
dependencies, and evaluation cases. The focused tests exercise validator defects,
script contracts, stable example output, and the evaluation runner. See [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution process,
[Skill anatomy](docs/skill-anatomy.md) for the flexible content contract, and
[evals/README.md](evals/README.md) for measuring whether a skill helps.

## Leancode

- `leancode` — implement the smallest verified solution.
- `leancode-review` — review a diff or a whole repository for unnecessary complexity.

## Context engineering

- `context-optimization` — cut token cost with prefix caching, observation masking, compaction, and partitioning.
- `tool-design` — design agent tool descriptions, schemas, responses, and errors.
- `harness-engineering` — design autonomous agent loops: locked surfaces, logs, rollback, and approvals.
- `evaluation` — build agent evaluations, regression suites, and quality gates.
- `prompt-audit` — audit prompts, skills, agent definitions, and AGENTS.md files for Claude Fable 5.2, Opus 5.6, Sonnet 5.6, and Haiku 5.5.

## Writing

- `simplified-engineering-english` — write and review consequential software-engineering prose while preserving technical meaning and reducing ambiguity; adapts selected ASD-STE100 mechanisms.
- `lossless-doc-compress` — compress and de-slop design docs, PRDs, and RFCs without losing facts, numbers, decisions, or caveats.

## Reviews

- `api-and-interface-design` — design public interfaces: REST/GraphQL/module contracts, errors, idempotency, and compatible evolution.
- `source-driven-development` — implement against the pinned version of an external package or API using version-matched primary sources.
- `security-review` — find and fix exploitable defects at application trust boundaries.
- `ui-craft` — build or review web UI details: radii, alignment, shadows, motion, typography, color tokens, accessibility basics, spacing, and microcopy.

## Languages and storage

- `rust` — write and review Rust: ownership, typed errors, bounds, async cancellation, determinism, lints, and dependencies.
- `sqlite` — write and review SQLite access: connection settings, locking, transactions, schema, migrations, error codes, and backups.

## 3D printing

- `makerworld-marketing` — research MakerWorld keywords and competitors, then write a model's title, tags, description, and photo brief.

## Iteration loops

- `autoresearch` — run bounded modify → verify → keep/revert loops toward a mechanical metric, plus the plan, debug, fix, security, ship, scenario, predict, learn, reason, probe, evals, improve, and regression subcommands.


## Credentials

- The Context Engineering skills are derived from [Agent Skills for Context Engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering) at commit `58b55a8921758d13453b440704fb1b5b208c0b0e`, © 2025 Context Engineering Agent Skills Contributors, under the MIT License. See [ATTRIBUTION.md](ATTRIBUTION.md) and [LICENSE-context-engineering](LICENSE-context-engineering).
- `lossless-doc-compress` contains adapted material from [MLSystemDesign](https://github.com/ML-SystemDesign/MLSystemDesign). See [ATTRIBUTION.md](ATTRIBUTION.md) for exact commits and scopes and [LICENSE-ml-system-design](LICENSE-ml-system-design) for the required notice.
- The `leancode` lineage is recorded against the observed external comparison commit without inferring copying direction. See [ATTRIBUTION.md](ATTRIBUTION.md).
- The root [LICENSE](LICENSE) covers repository-original material only; upstream notices continue to apply to imported material.
