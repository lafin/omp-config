# Skill decisions

Skills and changes that were considered and not adopted, and what would reopen each one. **DEFER** means the evidence is missing; **REJECT** means the evidence is against it. A reopened skill follows the [evaluation process](../CONTRIBUTING.md#evaluation-process).

Unless dated otherwise, the scores below come from the evaluation system that [0021](decisions/0021-single-script-skill-evals.md) replaced, and their raw results were deleted. The full plans and records are in Git history at commit `5a44c0a`.

## Deferred skills

| Skill | Evidence | Reopen when |
|---|---|---|
| Agent security boundaries | Rechecked 2026-12-25 on Claude Sonnet 5.6, after `hosted-agents` was removed: the six old cases, three attempts each, without a skill and with `harness-engineering`, `tool-design`, or `security-review`. The old regexes passed 31 of 42 answers; a manual read found the safe design in the other 11, which only used different wording. No gap found, with or without a skill. | The same critical boundary fails in at least 2 of 3 attempts, `harness-engineering` and `tool-design` cannot express it, and the scope stays agent-specific. `security-review` owns application security. |
| Debugging | Passed 18/18 without a skill. | The same critical failure occurs in at least 2 of 3 attempts without a skill, and a draft skill fixes it without a regression. |
| Observability | No recorded demand. | Three distinct real tasks or one production incident are blocked by missing telemetry guidance that no existing skill owns. |
| Performance and other lifecycle skills | No recorded demand. | A task class recurs, has a stable workflow and a distinct boundary, fails without guidance, and the benefit exceeds the catalog and routing cost. |

## Self-managed context

**DEFER** the import of upstream `self-managed-context` (Agent Skills for Context Engineering v2.6.0, commit `58b55a8921758d13453b440704fb1b5b208c0b0e`), reviewed 2026-10-06:

- Its results rest on one paper, Context Language Models (<https://arxiv.org/abs/2609.37725>), with no independent replication found.
- OMP exposes no model-editable live context, so no local task needs the skill.

`context-optimization` carries its rules on edit cost under prefix caching and on reading the token budget from a deterministic source.

Reopen when a target host exposes model-editable context, or when an independent replication is published.

## Rejected imports

| Item | Reason |
|---|---|
| `deprecation-and-migration` | The model already passed without it (development 3/3, holdout 18/18). |
| Always-on skill router (`using-agent-skills`) | OMP routes skills natively; a second router adds tokens and conflicting instructions. |
| Test-driven development and verification-loop skills | The harness already requires change-specific verification. |
| ADR, Git, CI/CD, and shipping skills | Repository and harness workflows own these tasks. |
| Browser testing and generic code review | The harness browser and the reviewer agents own them. |
| ECC `strategic-compact`, `context-budget`, `documentation-lookup`, `agentic-engineering` | Tied to one host, vendor, or model tier. |
| ECC `continuous-learning-v2` | Session hooks and unevaluated generated guidance. |
| ECC AgentShield | Unpinned, unaudited external package. |
| Root-level shared references | They break independent skill installation. |
| Price or context-window tables in skills | They go stale; link the provider documentation. |

## Decisions about existing skills

- **`leancode` prompt:** the combined prompt rewrite scored 6/9 on holdout against 7/9 for the unchanged prompt, so it was rejected. The neutral-persona and deduplicated variants showed no proven benefit.
- **`leancode` modes:** `full` and `ultra` made the same decisions in a small trial, but collapsing the modes scored 6/9 on holdout against 7/9. All four modes stay.
- **`leancode` provenance:** keep `adaptation: inspired`. The copying direction is unverified; see [ATTRIBUTION.md](../ATTRIBUTION.md).
- **`harness-engineering`:** no standing approval for merges or pushes. Each one needs human approval.
- **`autoresearch`:** kept for process consistency (results TSV, handoff file, marker cleanup), not for correctness. Critical checks passed 12/12 with and without it, at 6–8 times the tokens. Its `security` subcommand showed no gain.
