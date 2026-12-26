# Claude Fable 5.2

Checked 2026-12-26 against the pages under Sources. Built for demanding reasoning, long-horizon agentic work, and leading other agents.

## Limits and price

| Item | Value |
| --- | --- |
| Model ID | `claude-fable-5-2` (released 2026-11-09) |
| Context / max output | 1M / 128K tokens; no 300K batch output |
| Price per MTok | $8 input, $40 output, $0.20 cache read, $10 / $16 cache write (5 min / 1 h); fast mode $16 / $80 |
| Minimum cacheable prompt | 512 tokens |
| Reliable knowledge | June 2026 |
| Effort | `low` to `max`, default `high` |
| Data retention | 30 days required |

## Request rules (a violation returns a 400 error)

- `thinking`: omit it or send `{"type": "adaptive"}`. `disabled` and `enabled` with `budget_tokens` fail.
- `tool_choice`: only `auto` or `none`. For schema-valid JSON use `strict: true` or `output_config.format`.
- No `temperature`, `top_p`, or `top_k`. No prefilled final assistant turn.
- When thinking blocks are sent back, `system`, `tools`, and earlier messages must be unchanged. Append new instructions in the newest turn.
- Computer use: `computer_toolset_20260801`; the older `computer_20251124` works only on Amazon Bedrock.
- At most 20 strict tools. An advisor must be Fable 5.2 or Mythos 5.2.
- `fallbacks`: `"default"` (beta; the refusal category picks the model) or a list from `claude-fable-5-1`, `claude-opus-5`, `claude-opus-4-8`. Handle `stop_reason: "refusal"`.

Not an error, but handle it: text between tool calls arrives in `thinking` blocks, which are empty at the default `display: "omitted"`. To show progress, send `thinking: {"type": "adaptive", "display": "updates"}` (beta) or `"summarized"`.

## Effort

- Start at `high`. Use `medium` for interactive coding and everyday work, `low` for well-specified or high-volume tasks.
- `xhigh` only with a measured gain; `max` for measuring the ceiling. Rerun the sweep instead of carrying a level over.
- Thinking counts toward `max_tokens`; set it large at `high` and above. Effort barely changes reply length, so prompt for length.

## What to change

| In the file | Problem | Fix |
| --- | --- | --- |
| "Answer directly", "don't deliberate" | Does not stop thinking at `medium` and above | Delete; lower the effort |
| Standing orders to delegate | It already delegates readily where prompts invite it; subagents can dominate cost | Delete, or say when delegation is worth its cost and how to brief a subagent |
| A large token budget shown in the prompt | Raises spend with equal results | Delete and test without it |
| "Never retry", "stop at the first error", old cautions | Followed literally; blocks autonomous work | Delete if the reason is gone; otherwise state scope, reason, and exception |
| Vague approval rules such as "before sending messages to people outside this conversation" | Held back about half of routine requests in testing | Name the exact risky actions, and the routine steps that need no approval |
| `never` where a person can approve it | Read as absolute | "Ask for approval before ..." |
| Hard sentence limits ("20 words or fewer") | Followed closely; choppy prose | Delete, or ask for plain full sentences |
| "Treat that answer as done" | It stops pointing out its own earlier mistakes | Delete where re-examination matters |
| Requests to write out reasoning | `reasoning_extraction` refusal | Ask for a short explanation or evidence |

## Add only when the behavior was observed

- **Stops with work left** (more common at `low` and `medium`): "Avoid stopping while you still owe work the user asked for. Diagnose ordinary obstacles such as errors, timeouts, and failing tools, and work through them. Leave deliberate blockers alone and report them. This does not override confirmation for risky or destructive actions." Costs about 30% more output.
- **Duplicates existing code**, and the agent may restructure: "You are the owner and long-term maintainer of this codebase, and its design is up to you." Costs 70 to 80% more output and brings unrequested changes. Leave it out where the user wants minimal diffs; a scope rule does not cancel it.
- **Silent during long turns** with a person watching: "Before you start, say in a line what you're about to do", plus "Every few tool calls, give the user a one-line update on where things stand." Also set `thinking.display` as described under Request rules.
- **Final reports are hard to follow**: ask for a self-contained report for a reader who has not seen the tool calls, key points first, no invented abbreviations.

## Do not flag

- Persistence text that names obstacles and real blockers, when early stops were observed.
- Specific approval rules for destructive or irreversible actions.
- Instructions to make the final report stand on its own.

## Sources

- https://platform.claude.com/docs/en/models/fable-5-2/overview
- https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2
- https://platform.claude.com/docs/en/models/fable-5-2/migration-guide
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2
- https://platform.claude.com/docs/en/build-with-claude/effort
