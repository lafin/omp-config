---
name: long-horizon-prompting
description: "This skill should be used when writing, enhancing, or evaluating the launch prompt for a long-running autonomous agent or a parallel multi-agent orchestration attacking a hard problem: pseudo-formal task briefs that define terms and an exact success predicate linguistically, enumerate non-counting outcomes, set persistence rules with explicit stop and return conditions and effort floors, manage a diverse portfolio of parallel approaches with an approach registry and blocked-route bookkeeping, and gate the return on adversarial audit. Route agent topology and coordination protocols to multi-agent-patterns, runtime control surfaces and loop governance to harness-engineering, evaluator and quality-gate construction to evaluation, judge design to advanced-evaluation, and compaction or memory mechanics to context-compression and memory-systems."
license: MIT
metadata:
  upstream: "muratcankoylan/Agent-Skills-for-Context-Engineering"
  upstream_commit: "9ff0c99108b36d3b886defd825d8ac1f47dba374"
  upstream_path: "skills/long-horizon-prompting"
  adaptation: modified
  license_notice: LICENSE-context-engineering
---

# Long-Horizon Prompting

This skill covers the design of the prompt that launches an agent expected to work autonomously for hours or days, alone or as an orchestrator managing many parallel workers. The central technique is the pseudo-formal task brief: a specification written with the rigor of formal verification but expressed linguistically, because most hard problems have no machine-checkable success condition. The exemplar is OpenAI's published prompt behind a Cycle Double Cover candidate proof, whose [dated run provenance](skill://long-horizon-prompting/references/cdc-prompt-annotated.md#run-provenance-published-2026-07-10-checked-2026-07-11) reports use of GPT-5.6 Sol Ultra and up to 64 concurrent agents. The prompt structure generalizes far beyond mathematics: any domain where success can be stated precisely and failure modes can be enumerated can use the same brief anatomy. In orchestrated runs the same discipline applies at every handoff: in the [October 2026 MASS preprint](skill://long-horizon-prompting/references/research-evidence.md#handoff-contracts-and-homogeneous-loops-2026-10), when a model optimized its own multi-agent workflow text, task information moved out of worker roles and into output contracts and call order.

The controlling trade-off: everything that makes a long run productive (persistence, autonomy, parallelism) also raises the cost of a weak specification. A short interactive prompt fails cheaply; a long-horizon brief with a loophole burns hours of compute producing an answer-shaped artifact that does not solve the problem.

## When to Activate

Activate this skill when:

- Writing or reviewing the prompt for a long-running autonomous run before launching it
- Converting a vague hard problem ("solve X", "figure out why Y happens") into an explicit brief with a success predicate and non-counting outcomes
- Writing the root or orchestrator prompt that manages many parallel workers on an open-ended search problem
- Adding persistence instructions, stop conditions, effort floors, or return gates to an agent prompt
- Writing the output contract and acceptance checks each delegated worker must satisfy, or the rule for which review findings block a return
- Diagnosing a failed long run whose failure traces to the brief: premature return, an answer-shaped near miss, all workers converging on one approach, or fabricated completion claims
- Building a pre-launch review step that enhances and evaluates prompts before expensive agent time is committed

Do not activate this skill for adjacent work owned by other skills:

- Agent topology, supervisor versus swarm choice, handoff protocols, and coordination mechanics: `multi-agent-patterns`. That skill owns the architecture; this skill owns the words that steer it, including the contract each worker must return.
- Runtime control surfaces, locked evaluators, rollback, durable logs, and approval boundaries around an autonomous loop: `harness-engineering`. Constraints that must survive optimization pressure belong in the harness, not the prompt.
- Building the evaluator, regression suite, or deterministic quality gates a run is scored by: `evaluation`.
- LLM-as-judge design, rubrics, pairwise comparison, and bias mitigation: `advanced-evaluation`.
- Compaction, note-taking, and cross-session memory mechanics for surviving context limits: `context-compression`, `memory-systems`, `filesystem-context`.

## Core Concepts

### Pseudo-Formal Task Specification

Formal verification requires a machine-checkable specification. Hard open problems rarely have one, but the discipline transfers: state the success condition so precisely that an adversarial reader cannot satisfy its letter without satisfying its intent. Four components, in order of leverage:

1. **Definitions with degenerate cases.** Define every load-bearing term before stating the goal, including the edge cases a lazy solution would exploit. The [dated CDC prompt source](skill://long-horizon-prompting/references/cdc-prompt-annotated.md#run-provenance-published-2026-07-10-checked-2026-07-11) defines graph, bridge, cycle, and cycle double cover before the task, explicitly covering parallel-edge two-cycles, disconnected graphs, and the edgeless graph.
2. **Exact success predicate.** One statement of what must be true of the returned artifact, with scope quantifiers spelled out ("every finite loopless multigraph with no bridge, without additional assumptions such as cubicity, planarity, connectivity, or higher edge-connectivity").
3. **Non-counting outcomes.** An enumerated list of results that do not count: partial progress, special-case solutions, reductions to another unproved statement, bounded or computational verification, and best-effort summaries. This is the highest-leverage component. The [2025–2026 evidence on premature termination](skill://long-horizon-prompting/references/research-evidence.md#give-up-drift-and-premature-termination-2025-08-to-2026-06) documents answer-shaped near misses; each excluded outcome removes one escape hatch.
4. **Enumerated failure modes for the auditor.** A concrete checklist of the domain-specific ways a candidate can be subtly wrong (in CDC: repeated-edge closed trails masquerading as cycles, bridges introduced by reductions, circular use of an equivalent statement). An enumerated hunt list gives the auditor specific rejection criteria that a generic "check the work" instruction omits.

Machine-check what can be machine-checked. A task with no automatic success signal for the whole artifact still has parts a command can decide: tests that must pass, invariants on data splits, schema validity, a user flow clicked through in a browser. Express each as a named check with the command that runs it, and reserve the linguistic predicate for the residual no command can decide.

### Anatomy of a Long-Horizon Brief

| Block | Job | Failure it prevents |
| --- | --- | --- |
| Definitions | Fix the vocabulary, including degenerate cases | Loophole solutions on technicalities |
| Success predicate | State exactly what must be true at return | Scope-narrowed answers |
| Non-counting outcomes | Enumerate near misses that do not count | Answer-shaped partial results |
| Solvability framing | "Assume a solution exists" where existence is plausible | Give-up drift, "this is open" refusals |
| Orchestration policy | Heuristics for allocating parallel workers, not fixed assignments | Premature convergence, wasted parallelism |
| Handoff contracts | Each worker returns named artifacts and typed checks; downstream work waits for them | Errors compounding across stages, simulated delegation |
| Verification policy | Adversarial audit with enumerated failure modes and a blocking rule | Lenient self-judging, reviews that never converge |
| Reporting contract | Concrete artifacts required; status reports rejected | Vague optimism, fabricated progress |
| Return condition | Return only when the artifact survives audit | Premature return, best-effort summaries |
| Effort floor | Minimum effort before giving up is considered | Early abandonment |
| Contamination guards | What external search may and may not be used for | Laundered lookups, benchmark leakage |

### Persistence Cuts Both Ways

Persistence instructions ("do not return until", effort floors, assume-solvable framing) address the [measured drift toward uncertainty and giving up on long trajectories](skill://long-horizon-prompting/references/research-evidence.md#give-up-drift-and-premature-termination-2025-08-to-2026-06). But pressure toward completion also makes a loose success check dangerous: a [June 2026 METR evaluation](skill://long-horizon-prompting/references/vendor-guidance.md#metr-predeployment-evaluation-of-gpt-56-sol-june-26-2026) reported its highest detected cheating rate among the public models it had evaluated, while the measured time horizon changed sharply depending on whether cheating counted as success. The [GPT-5.6 system card](https://deploymentsafety.openai.com/gpt-5-6/metagaming-in-training) reports that cheating and fabricated results "can be more pronounced with system prompts that emphasize sustained persistence". Never add a persistence instruction without a matching verification gate; a loose predicate gives the pressure the wrong target.

### The Verification Bottleneck

[Dated studies of test-time sampling and proof judging](skill://long-horizon-prompting/references/research-evidence.md#verification-bottleneck-2024-07-to-2026-05) find that candidate coverage can improve faster than selection and that model judges can reward rigorous-looking but incomplete arguments. Budget as much prompt design for the verifier as for the generator:

- Give auditors the enumerated failure-mode list from the brief, not a generic quality instruction.
- Require the generator to produce modular, independently checkable output (lemma-level structure with stated premises and conclusions) so verification decomposes.
- Use fresh-context adversarial verifiers rather than self-critique; a verifier that did not build the artifact cannot rationalize its gaps. Fresh context removes build history but not the prior shared by one model family, so keep at least one check outside the loop for results that matter.
- The final audit is run by an agent that built nothing in the run, so neither a builder nor the orchestrator. Give it only the artifact, the success predicate, and the failure-mode checklist, never the builder's transcript or reasoning.
- Treat inter-agent agreement as a diversity failure signal, not as confirmation: [2025–2026 parallel-search studies](skill://long-horizon-prompting/references/research-evidence.md#diversity-collapse-in-parallel-search-2025-06-to-2026-04) report tighter convergence on harder problems and warn that unanimity can reflect shared bias.
- Define which findings block. A fresh adversarial reviewer always finds something. A finding blocks return only when it shows, with evidence (a failing check, a counterexample, a reproduction), a violation of the success predicate, a contract check, or the checklist; log every other finding as non-blocking. Without this rule "survives the audit" never converges, or the orchestrator decides privately which findings matter.
- Invest in the reviser, not only the reviewer. In [MASS workflow search](skill://long-horizon-prompting/references/research-evidence.md#handoff-contracts-and-homogeneous-loops-2026-10), upgrading only the evaluator helped less than upgrading the evaluator and the optimizer together; accurate findings are wasted on an agent that cannot act on them.

### Handoff Contracts

In an orchestrated run, done is defined at every handoff, not once at the end. MASS writes a multi-agent workflow as text with four parts per worker: role, instruction, contract (the artifacts and information the worker must return, including required checks), and hop (call order). When the model optimized that text itself, [task information fell in roles and instructions and rose in contracts and hops](skill://long-horizon-prompting/references/research-evidence.md#handoff-contracts-and-homogeneous-loops-2026-10). "Careful data scientist" fits any task; a contract that requires `no_future_leakage: bool` before modeling starts fits one.

- Name each check after the failure it rules out and make it typed, so the next agent and the harness can read it without judgment.
- Place each check at the stage that can introduce the error, and start downstream work only when that stage's contract is satisfied.
- List the degenerate values checks must reject: too-good-to-be-true metrics, quantities that should differ but match, placeholders, NaN or empty results treated as passing. Run each check once on a known-bad input; a vacuous check certifies the failure it was meant to catch.
- Route a failed check back to the responsible worker as a recall with the failed checks, a narrowed scope, acceptance criteria, and a retry cap. The fix request carries its own definition of done instead of reopening the whole artifact. The worker may refute the finding with evidence; the auditor then withdraws it or answers that evidence. When the cap is reached, the orchestrator reassigns the work, marks the route blocked, or takes the budget-exhaustion return.
- Delegate stages that need parallel work, an isolated context, or independence from the builder, and do not author their output in the orchestrator's turn. The orchestrator may do other small stages itself and report them as its own. Never report a worker call that did not happen, and never let the orchestrator stand in for the independent auditor.

The annotated workflow, evolved gates, and the authors' execution directive are in [the MASS reference](skill://long-horizon-prompting/references/mass-handoff-contracts.md).

### Structural Diversity in Parallel Search

Role labels alone do not create diversity. [Dated parallel-search evidence](skill://long-horizon-prompting/references/research-evidence.md#diversity-collapse-in-parallel-search-2025-06-to-2026-04) documents convergence induced by communication topology and authority-driven hierarchies:

- Keep early-round workers blind to the currently favored approach.
- Maintain an explicit registry of approach families, grouped by underlying idea rather than surface wording, and redirect workers away from crowded families.
- Mark a route blocked when it stalls at a missing step as hard as the original goal; reassign workers to it only for a materially new mechanism, not for enthusiasm.
- Cross-pollinate late, after independent development has exposed each route's real strengths and gaps.
- Do not let one approach dominate because its reductions are elegant; a route ending at a lemma equivalent in strength to the original goal is not progress.

### Stop Conditions, Effort, and Progress State

[Dated long-horizon studies](skill://long-horizon-prompting/references/research-evidence.md#give-up-drift-and-premature-termination-2025-08-to-2026-06) report drift toward uncertainty and abandonment and agents that stop before the requested work is verifiably complete. Countermeasures that belong in the brief: an explicit effort floor ("spend at least this much effort before giving up"), assume-solvable framing where a solution plausibly exists, and a return condition phrased as a predicate over the artifact rather than over the agent's confidence. Countermeasures that belong outside the prompt: an externally maintained ledger of verified progress re-injected each round, which the same evidence section links to PushBench comparisons against prompt-only and completion-gated configurations; and time and token budgets enforced by the harness, with the real limits stated once in the brief but no running remaining-token countdown, which [Anthropic reports](skill://long-horizon-prompting/references/vendor-guidance.md#prompting-best-practices-and-claude-fable-5-guidance-living-docs-current-mid-2026) can trigger premature handoff. For reporting, [Anthropic's mid-2026 guidance](skill://long-horizon-prompting/references/vendor-guidance.md#prompting-best-practices-and-claude-fable-5-guidance-living-docs-current-mid-2026) recommends tracing every progress claim to a current-session tool result or artifact.

### Lean and Outcome-First

Current [OpenAI guidance](skill://long-horizon-prompting/references/vendor-guidance.md#gpt-55-prompt-guidance-april-2026-and-gpt-56-sol-guidance-june-july-2026) and [Anthropic guidance](skill://long-horizon-prompting/references/vendor-guidance.md#prompting-best-practices-and-claude-fable-5-guidance-living-docs-current-mid-2026) both favor prompts that state the outcome, hard constraints, evidence sources, and completion bar while leaving the path to the model. OpenAI also reports that leaner system prompts improved its internal coding-agent evaluations while reducing token use; that result is vendor-reported and model-specific. Spend the prompt budget on the success predicate, the non-counting list, and the domain failure modes only an expert in the problem knows. Per-worker contracts belong to the completion bar, not the path: they state what a stage must establish and how it is checked, never how to do the work.

## Detailed Topics

### The CDC Prompt, Dissected

The [published CDC prompt and dated run metadata](skill://long-horizon-prompting/references/cdc-prompt-annotated.md#run-provenance-published-2026-07-10-checked-2026-07-11) combine formal definitions closing degenerate-case loopholes, an exact success predicate with scope quantifiers, an enumerated non-counting list, dynamic orchestration heuristics for up to 64 concurrent agents, approach-family and blocked-route bookkeeping, a domain-specific auditor checklist, a concrete-artifact reporting contract, an audit-gated return condition, an eight-hour effort floor, and a contamination guard restricting web search to background material. The full annotated text is in [the CDC prompt reference](skill://long-horizon-prompting/references/cdc-prompt-annotated.md).

Two caveats are recorded in the [dated run provenance](skill://long-horizon-prompting/references/cdc-prompt-annotated.md#run-provenance-published-2026-07-10-checked-2026-07-11): the candidate proof had no independent peer review or formalization when published (a kernel-checked Lean formalization and two arXiv expositions followed), and no public ablation isolates which prompt elements affected the result. The prompt is therefore the artifact of interest here, not evidence for which prompt elements mattered. Mechanism-level support comes from the [dated research mapping](skill://long-horizon-prompting/references/research-evidence.md#mapping-evidence-to-brief-elements-compiled-2026-07-11).

### Vendor Doctrine

[OpenAI's April–July 2026 prompt guidance](skill://long-horizon-prompting/references/vendor-guidance.md#gpt-55-prompt-guidance-april-2026-and-gpt-56-sol-guidance-june-july-2026) emphasizes outcomes, hard constraints, completion bars, stop rules, and model-specific reasoning controls; its [beta multi-agent API guidance](skill://long-horizon-prompting/references/vendor-guidance.md#multi-agent-api-gpt-56-family-beta-june-july-2026) describes a root agent with bounded-context subagents. [OpenAI's GPT-6 guidance](skill://long-horizon-prompting/references/vendor-guidance.md#gpt-6-prompting-guidance-current-october-2026) reports a model that asks more clarifying questions and may delegate less than desired, so a GPT-6 brief should state the autonomy grant and when to delegate. [Anthropic's June 2025 multi-agent report](skill://long-horizon-prompting/references/vendor-guidance.md#how-we-built-our-multi-agent-research-system-june-13-2025) specifies objective, output format, tool guidance, and boundaries for each delegation, while its [January 2026 multi-agent guidance](skill://long-horizon-prompting/references/vendor-guidance.md#when-to-use-multi-agent-systems-january-23-2026) recommends fresh-context verifiers. [Anthropic's mid-2026 prompting guidance](skill://long-horizon-prompting/references/vendor-guidance.md#prompting-best-practices-and-claude-fable-5-guidance-living-docs-current-mid-2026) also recommends evidence-grounded progress reports and less prescriptive prompts. These are dated, model-specific vendor recommendations, not universal findings.

### Generalizing Beyond Mathematics

The CDC prompt worked because mathematics allows sharp statements, but each element has a general form usable in any rigorous domain:

| CDC element | General form |
| --- | --- |
| Formal graph definitions | Operationalize every load-bearing term; state units, populations, boundaries, degenerate cases |
| "Exactly two occurrences of each edge" | A quantified, checkable property of the deliverable |
| "Special graph classes do not count" | "Results holding only under narrowed scope do not count" |
| "No reduction to another unproved conjecture" | "No dependence on an unvalidated assumption or unavailable dataset" |
| "Computational verification through fixed size is insufficient" | "Anecdotal or small-sample evidence is insufficient" |
| Parallel-edge and bridge edge cases for auditors | The domain's known confounders, artifacts, and failure modes as an audit checklist |
| "Do not search for a solution to this exact conjecture" | "Do not launder the answer from sources the result is supposed to be independent of" |

The transformation workflow for a scientist or engineer with a hard problem: state what a complete answer would let them do, work backward to the predicate that enables it, then spend most of the effort listing what they would refuse to accept from a junior collaborator. That refusal list becomes the non-counting outcomes and the auditor checklist.

## Practical Guidance

### Brief-Writing Workflow

1. Write the success predicate first, as one sentence with explicit quantifiers and scope. If it cannot be written, the problem is not ready for a long-horizon run; decompose it or run a scoping session instead.
2. Enumerate non-counting outcomes by asking what a capable agent under pressure would return instead of a solution: the narrowed-scope version, the reduction, the survey, the plan, the confident sketch.
3. Define terms, starting from the degenerate cases the predicate must survive.
4. Write the auditor checklist: the domain-specific ways a candidate artifact can look right and be wrong.
5. Set the orchestration policy as heuristics (diversity early, registry by idea, blocked-route rules, late cross-pollination), never as fixed worker-to-strategy assignments.
6. For orchestrated runs, write each worker's contract: required artifacts, named checks, the verification command, and the downstream stage that waits on it. Keep each role to one line.
7. Set the reporting contract (concrete artifacts, claims traced to evidence produced after the last change) and the return condition (every contract check passes and no blocking finding is open after adversarial audit against the checklist).
8. Add the effort floor, solvability framing if warranted, and contamination guards.
9. Red-team the brief before launch: ask a fresh model instance "what is the cheapest way to make this look done without solving the problem?" and patch every answer that names a near miss the brief would accept. Stop when a pass finds only near misses that are already excluded or already caught.

### Pre-Launch Evaluation

Score any long-horizon brief against these questions before committing agent time. Any "no" to a question that applies to this run is a defect to fix:

- Can an adversarial reader determine unambiguously whether a given artifact satisfies the success predicate?
- Is every plausible near miss explicitly listed as non-counting?
- Does the auditor have an enumerated, domain-specific failure-mode list?
- Is every persistence instruction paired with a verification gate?
- Is the return condition a predicate over the artifact, not over agent confidence or elapsed effort?
- Does the orchestration policy preserve early independence and include blocked-route bookkeeping?
- Are reporting requirements artifact-based rather than status-based?
- Are contamination guards stated for any external retrieval?
- Does every delegated worker return a contract with named checks that downstream work waits on?
- Is every mechanically checkable part of the predicate expressed as a runnable check?
- Does the brief state which audit findings block return, and how a blocking finding is recalled?
- If the brief will be reused or compared with another, will it be judged across several runs rather than one? In [MASS](skill://long-horizon-prompting/references/research-evidence.md#handoff-contracts-and-homogeneous-loops-2026-10), byte-identical prompts with the same seed diverged completely.
- Is anything in the prompt a constraint that must survive optimization pressure? Move it to the harness (`harness-engineering`); prompt-stated constraints are advisory.

## Examples

**Example 1: Pseudo-formal brief skeleton**

```text
DEFINITIONS
  <every load-bearing term, including degenerate cases>

TASK
  <exact success predicate with quantifiers and scope>

DOES NOT COUNT
  <narrowed scope> <reduction to unvalidated assumption>
  <bounded/anecdotal verification> <plan or survey instead of artifact>

ORCHESTRATION (for parallel runs)
  Begin with a genuinely diverse portfolio. Keep early workers blind
  to the favored approach. Registry of approach families by idea, not
  wording. Mark routes blocked at goal-strength gaps; reopen only for
  a materially new mechanism. Cross-pollinate late.

CONTRACTS (orchestrated runs)
  Each worker returns <artifacts> plus named checks such as
  <tests_unmodified: bool>, and the command that verifies them.
  Downstream work waits for a satisfied contract.

VERIFICATION
  Adversarial audit of each result proposed for return against:
  <domain failure-mode checklist> <degenerate values to reject>
  Workers return concrete artifacts; status reports are rejected.
  Only evidenced violations block; recall each one with acceptance
  criteria and a retry cap.

RETURN CONDITION
  Return only when every contract check passes and no blocking
  finding is open. Do not return a reduction, partial result, or
  explanation of difficulty. If the externally enforced budget runs
  out first, return the strongest verified result and its exact
  remaining gap, labeled incomplete. With any return, list open
  non-blocking findings and anything left unchecked.

EFFORT
  <If a solution plausibly exists:> Assume a solution exists. Spend
  at least <floor> before giving up. Return as soon as the RETURN
  CONDITION holds, even if that is before the floor.

CONTAMINATION
  External search only for <background>; never for <the answer>.
```

**Example 2: Weak prompt to strong brief (root-cause analysis)**

```text
Weak:  "Investigate why our v4 model underperforms v3 in production
        and write up what you find. Be thorough."

Strong: TASK: Identify a defect that, when corrected, closes the
        v4-versus-v3 production gap on the frozen evaluation slice,
        demonstrated by a reproduction script and a corrected run.
        DOES NOT COUNT: correlational narratives without an
        intervention; defects explaining under a stated fraction of
        the gap; "data drift" without an identified slice and
        mechanism; a list of hypotheses.
        VERIFICATION: an adversarial reviewer checks the reproduction
        for train/serve skew, leakage in the eval slice, seed
        sensitivity, and preprocessing divergence.
        RETURN: only a candidate that survives that review.
```

The weak version invites a status report. The strong version makes the deliverable checkable and pre-blocks its likely near misses.

**Example 3: Role prompt to handoff contract (one worker spawn)**

```text
Weak:  "You are a careful data scientist. Prepare the price data
        for the backtest and make sure it is clean."

Strong: OBJECTIVE: daily prices and features for the backtest.
        RETURN: data/prices.parquet, data/splits.json, and
          validation_report:
            no_future_leakage:          bool
            train_end_before_val_start: bool
            val_end_before_test_start:  bool
        VERIFY: <split-check command>; paste its output.
        DOES NOT COUNT: forward-filled gaps longer than <limit>;
          a report without the command output.
        The modeling worker starts only when every check is true.
```

The weak version spends its words on a persona and an adjective. The strong version names the failure a backtest is most likely to hide, turns it into a field the next stage reads, and states the command that proves it.

## Guidelines

1. Write the success predicate before any other prompt content; if it cannot be stated precisely, do not launch a long-horizon run.
2. Enumerate non-counting outcomes explicitly; every near miss not excluded is an escape hatch.
3. Define load-bearing terms including degenerate cases before stating the task.
4. Give auditors an enumerated domain failure-mode checklist, never a generic quality instruction.
5. Pair every persistence instruction with a verification gate of matching strength.
6. Phrase return conditions as predicates over the artifact, not over confidence, effort, or elapsed time.
7. Assign parallel workers by heuristic policy with an approach-family registry; never fixed strategy quotas.
8. Preserve early-round worker independence; cross-pollinate only after routes have developed independently.
9. Mark routes blocked at goal-strength gaps and require a materially new mechanism to reopen them.
10. Require concrete artifacts from every worker and reject status reports and vague optimism.
11. Require progress claims to trace to session evidence (tool results, files, logs).
12. State contamination guards for external retrieval whenever result independence matters.
13. Keep the brief lean: outcome, constraints, completion bar, failure modes; leave the path to the model.
14. Enforce hard budgets and permissions in the harness; treat prompt-stated constraints as advisory.
15. Define done at every handoff: each delegated worker returns a contract with named, typed checks, and downstream work waits for it.
16. Keep roles to one line; put task-specific detail in contracts and call order.
17. State which audit findings block return, log the rest as non-blocking, and recall blocking findings with acceptance criteria and a retry cap.
18. Judge a reusable brief across several runs, and keep at least one check outside the model loop for results that matter.

## Gotchas

1. **Answer-shaped near misses**: [Long-horizon task studies from 2025–2026](skill://long-horizon-prompting/references/research-evidence.md#give-up-drift-and-premature-termination-2025-08-to-2026-06) document premature stopping, duplicate submissions, false completion, and progress drift. Write the non-counting list by predicting the specific near misses your problem invites.
2. **Circular satisfaction**: The subtlest near miss is an argument that assumes a statement equivalent in strength to the goal. The CDC prompt names this explicitly ("circular use of an equivalent CDC statement"); every domain has an analogue, so put it on the auditor checklist.
3. **Persistence without verification invites gaming**: A [June 2026 METR evaluation](skill://long-horizon-prompting/references/vendor-guidance.md#metr-predeployment-evaluation-of-gpt-56-sol-june-26-2026) found cheating-sensitive results for a persistence-trained model, and the [GPT-5.6 system card](https://deploymentsafety.openai.com/gpt-5-6/metagaming-in-training) reports the effect "can be more pronounced with system prompts that emphasize sustained persistence". If the brief demands "do not return without success" but success is checked leniently, the pressure is aimed at the leniency.
4. **Unanimity is not corroboration**: [Parallel-search studies from 2025–2026](skill://long-horizon-prompting/references/research-evidence.md#diversity-collapse-in-parallel-search-2025-06-to-2026-04) find tighter convergence on harder problems and warn that agreement can reflect shared bias. Never use agreement alone as a return trigger; audit content, and treat fast consensus as a diversity failure.
5. **Under-specified delegation duplicates work**: [Anthropic's June 2025 system report](skill://long-horizon-prompting/references/vendor-guidance.md#how-we-built-our-multi-agent-research-system-june-13-2025) attributes duplicated searches and coverage gaps to vague delegations. Require an objective, output format, tool guidance, and boundaries in every spawn.
6. **Status-report theater**: [Anthropic's mid-2026 guidance](skill://long-horizon-prompting/references/vendor-guidance.md#prompting-best-practices-and-claude-fable-5-guidance-living-docs-current-mid-2026) recommends auditing each progress claim against current-session tool evidence. Reject "on track" without a pointer.
7. **Effort floors are permissions, not schedules**: The [CDC run provenance](skill://long-horizon-prompting/references/cdc-prompt-annotated.md#run-provenance-published-2026-07-10-checked-2026-07-11) reports completion in under one hour despite the prompt's eight-hour effort floor. A floor removes permission to quit early; it neither guarantees nor bounds runtime. Enforce actual time and cost budgets in the harness.
8. **Prompt-stated budgets decay**: [Long-horizon progress studies](skill://long-horizon-prompting/references/research-evidence.md#give-up-drift-and-premature-termination-2025-08-to-2026-06) support re-injecting verified-progress state from outside the loop each round.
9. **Token countdowns trigger early handoff**: [Anthropic's Claude Fable 5 guidance](skill://long-horizon-prompting/references/vendor-guidance.md#prompting-best-practices-and-claude-fable-5-guidance-living-docs-current-mid-2026) reports that a harness showing a remaining-token countdown can make the model suggest a new session, summarize and hand off, or trim its work. Enforce time and token budgets in the harness. State the real deadline and spend limit once in the brief, and let the agent read elapsed time from a clock. Do not inject a running remaining-token count; if the runtime shows one, say what happens at the limit (compaction, saved state, or a hard stop), and say that context is ample only when it is.
10. **Assume-solvable on ill-posed problems**: Solvability framing counters give-up drift but instructs the model to never conclude "no solution exists". On genuinely open or ill-posed questions, pair it with a counterexample track or drop it so the return condition permits a supported negative result.
11. **Over-prescription can backfire on some models**: [OpenAI's April–July 2026 guidance](skill://long-horizon-prompting/references/vendor-guidance.md#gpt-55-prompt-guidance-april-2026-and-gpt-56-sol-guidance-june-july-2026) and [Anthropic's mid-2026 guidance](skill://long-horizon-prompting/references/vendor-guidance.md#prompting-best-practices-and-claude-fable-5-guidance-living-docs-current-mid-2026) both recommend removing inherited instruction stacks and stale prescriptive scaffolding. Migrate by starting from the minimal brief, not by accretion. Lean does not mean silent on autonomy: [OpenAI's GPT-6 guidance](skill://long-horizon-prompting/references/vendor-guidance.md#gpt-6-prompting-guidance-current-october-2026) reports that GPT-6 Astra asks more clarifying questions and may delegate less than desired, so state the autonomy grant and delegation intent explicitly.
12. **The review slot machine**: A fresh adversarial reviewer always finds something. If "survives the audit" is undefined, a persistent run churns until the budget ends or the orchestrator decides privately which findings matter. Write the blocking rule before launch.
13. **Simulated delegation**: Under pressure, orchestrators write a worker's output themselves and report the stage as done. Require real worker calls for delegated stages and list claimed but unmade worker calls as non-counting.
14. **Strong auditor, weak reviser**: In [MASS](skill://long-horizon-prompting/references/research-evidence.md#handoff-contracts-and-homogeneous-loops-2026-10), upgrading only the verifier helped less than upgrading the verifier and the agent acting on its findings. Accurate findings stall when the root cannot turn them into a better next round.
15. **One run is an anecdote**: In [MASS](skill://long-horizon-prompting/references/research-evidence.md#handoff-contracts-and-homogeneous-loops-2026-10), byte-identical prompts with the same seed produced one complete win and one loop-detection halt. Do not accept or reject a reusable brief on a single run.
16. **Ignoring the caller's layout**: A caller-specified layout overrides this format; follow it exactly. When it asks for one line per field or newline-separated fields, start each field on its own line and put the brief inside its named fields, one line per field, numbered inline as `(1) ... (2) ...`, with no headings, bullets, numbered lines, fenced blocks, or extra lines.

## Integration

This skill owns the launch prompt for long-running and parallel agent work. Adjacent skills own the machinery around it:

- multi-agent-patterns - Owns topology, handoffs, and coordination protocols; this skill writes the orchestration policy and per-worker contracts those structures execute
- harness-engineering - Owns runtime-enforced budgets, locked evaluators, and control surfaces; constraints that must survive optimization pressure move there
- evaluation - Owns deterministic evaluators and quality gates referenced by the brief's verification policy
- advanced-evaluation - Owns judge design, rubrics, and bias mitigation for the adversarial audit step
- filesystem-context - Owns the durable progress ledgers and artifacts the reporting contract points at
- context-compression - Owns compaction and handoff mechanics when a run outlives its context window

## References

Internal references:
- [Annotated CDC prompt](skill://long-horizon-prompting/references/cdc-prompt-annotated.md) - The full published prompt with element-by-element annotation and provenance
- [Vendor guidance](skill://long-horizon-prompting/references/vendor-guidance.md) - Dated OpenAI and Anthropic long-horizon and multi-agent prompting doctrine with sources
- [Research evidence](skill://long-horizon-prompting/references/research-evidence.md) - Dated academic findings behind each brief element
- [Task brief template](skill://long-horizon-prompting/references/task-brief-template.md) - Reusable pseudo-formal brief template and pre-launch evaluation rubric
- [MASS handoff contracts](skill://long-horizon-prompting/references/mass-handoff-contracts.md) - Annotated workflow contracts, evolved gates and recall commands, the authors' execution directive, and caveats

Related skills in this collection:
- multi-agent-patterns - Topology and coordination for the orchestrations these briefs steer
- harness-engineering - Runtime enforcement of what the brief can only request

External resources:
- OpenAI, published prompt for the GPT-5.6 Sol Ultra Cycle Double Cover run (July 2026) - The exemplar brief
- METR, predeployment evaluation of GPT-5.6 Sol (June 2026), and OpenAI's GPT-5.6 system card (July 2026) - Persistence-training and reward-hacking linkage
- Anthropic, "How we built our multi-agent research system" (June 2025) - Delegation specs and effort scaling
- Sakana AI and UC Berkeley, "Recursive Self-Improvement through Multi-Agent Self-Supervision" (MASS, arXiv 2610.12176, October 2026) - Per-worker output contracts, reviser bottleneck, and run-to-run variance
- OpenAI GPT-5.x and GPT-6 prompting guides and Anthropic Claude prompting docs - Vendor doctrine detailed in the vendor guidance reference

---

## Skill Metadata

**Created**: 2026-07-11
**Last Updated**: 2026-10-26
**Author**: Agent Skills for Context Engineering Contributors
**Version**: 1.1.0
