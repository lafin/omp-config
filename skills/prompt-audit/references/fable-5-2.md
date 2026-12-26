# Claude Fable 5.2

Checked 2026-12-26 against the pages under Sources. Built for demanding reasoning and long-horizon agentic work. Early testers had good results with it as an orchestrator of other models.

## Limits and price

| Item | Value |
| --- | --- |
| Model ID | `claude-fable-5-2` (released 2026-11-09) |
| Context / max output | 1M / 128K tokens; no 300K batch output |
| Price per MTok | $8 input, $40 output, $0.20 cache read, $10 / $16 cache write (5 min / 1 h); fast mode $16 / $80 |
| Minimum cacheable prompt | 512 tokens |
| Reliable knowledge | June 2026 |
| Effort | `low` to `max`, default `high` |
| Data retention | 30 days required, unless Anthropic expressly authorizes an exception |

## Request rules (a violation can return a 400 error)

- `thinking`: omit it or send `{"type": "adaptive"}`. `disabled` and `enabled` with `budget_tokens` fail.
- `tool_choice`: only `auto` or `none`. For schema-valid JSON use `strict: true` or `output_config.format`; with customer-managed encryption keys neither is available, so validate in code.
- No `temperature`, `top_p`, or `top_k`. No prefilled final assistant turn.
- When thinking blocks are sent back, `system`, `tools`, and earlier messages must be unchanged. Append new instructions in the newest turn. To shorten the history, use context editing, or compaction that keeps no earlier turns after the summary.
- Computer use: `computer_toolset_20260801`; the older `computer_20251124` works only on Amazon Bedrock.
- Schemas: `oneOf`, `not`, `minimum`, and recursive schemas fail. At most 20 strict tools, 24 optional parameters, and 16 union-type parameters. An advisor must be Fable 5.2 or Mythos 5.2.
- `fallbacks` (beta header `server-side-fallback-2026-07-01`): `"default"`, where the refusal category picks the model and some categories have none, or a list from `claude-fable-5-1`, `claude-opus-5`, `claude-opus-4-8`. Handle `stop_reason: "refusal"`.

Not an error, but handle it: text between tool calls arrives in `thinking` blocks, which are empty at the default `display: "omitted"`. To show progress, send `thinking: {"type": "adaptive", "display": "updates"}` with the `thinking-display-updates-2026-08-18` beta, or `"summarized"`.

## Effort

- Start at `high`. Use `medium` for interactive coding and everyday work, `low` for well-specified or high-volume tasks.
- `xhigh` only with a measured gain; `max` for measuring the ceiling, or for a rare open-ended problem where time and tokens don't matter. Rerun the sweep instead of carrying a level over.
- Thinking counts toward `max_tokens`; set it large at `high` and above. Effort barely changes reply length, so prompt for length.

## What to change

| In the file | Problem | Fix |
| --- | --- | --- |
| "Answer directly", "don't deliberate", when used to reduce thinking | Does not stop thinking at `medium` and above | Delete; lower the effort |
| Standing orders to delegate | It already delegates readily where prompts invite it; subagents can be a large part of the cost | If it delegates too much, delete the lines, or say when delegation is worth its cost and how to brief a subagent |
| A large token budget shown in the prompt | In coding tests at `high` and `xhigh`, removing it lowered cost with equivalent performance | Delete and test without it. This does not cover the API's task budgets |
| "Never retry", "stop at the first error", old cautions | Followed literally; blocks autonomous work | Delete if the reason is gone; otherwise state scope, reason, and exception |
| Vague approval rules such as "before sending messages to people outside this conversation" | In simulated tasks with nobody there to approve, held back about half of routine requests to colleagues | Name the exact risky actions, and the routine steps that need no approval |
| `never`, when the file or the owner shows that a person may approve the action | Read as absolute | "Ask for approval before ..."; otherwise keep the prohibition and ask the owner |
| Hard sentence limits ("20 words or fewer") | Followed closely; choppy prose | Delete, or ask for plain full sentences |
| "Treat that answer as done" | At `high`, it became far less likely to point out its own earlier mistakes | Delete where re-examination matters; elsewhere, test before keeping it |
| Requests to write out reasoning | Can cause a `reasoning_extraction` refusal | Ask for a short explanation or evidence |

## Add only when the behavior was observed

- **Stops with work left**, and by default for agentic work at `low` or `medium`: "Avoid stopping while you still owe work the user asked for. Carry on with work that does not depend on the user's answer. Diagnose ordinary obstacles such as errors, timeouts, and failing tools first, and when they are not real blockers, work through them with the access you have. If someone clearly decided something is a hard blocker, such as a file marked not to be touched, withheld access, or a safety guardrail, leave it alone, say plainly what you found, and look for another safe way to finish. This does not override the need for confirmation on risky or destructive actions." At `medium`, a version of the full documented text raised output by about 30%.
- **Duplicates existing code**, and the agent may restructure: "You are the owner and long-term maintainer of this codebase, and its design is up to you." Costs 70 to 80% more output and brings unrequested changes, sometimes to existing behavior, so the diff needs review. Leave it out where the user wants minimal diffs; a scope rule does not cancel it.
- **Silent during long turns** with a person watching: let the harness append a system message after several silent tool steps: "The user hasn't heard from you in a while: say in a few words what you're doing, then continue." Leave each reminder in the history. If the harness cannot do this: "Before you start, say in a line what you're about to do", plus "Every few tool calls, give the user a one-line update on where things stand." Also set `thinking.display` as described under Request rules.
- **Final reports are hard to follow**: ask for a self-contained report for a reader who has not seen the tool calls, key points first, no invented abbreviations.

## Do not flag

- Persistence text that names obstacles and real blockers, in agentic work at `low` or `medium` or where early stops were observed.
- Specific approval rules for destructive or irreversible actions.
- Instructions to make the final report stand on its own.

## Sources

- https://platform.claude.com/docs/en/models/fable-5-2/overview
- https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2
- https://platform.claude.com/docs/en/models/fable-5-2/migration-guide
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2
- https://platform.claude.com/docs/en/build-with-claude/effort
- https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/reference/fallback-models
- https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules
- https://platform.claude.com/docs/en/build-with-claude/structured-outputs/earlier-models
