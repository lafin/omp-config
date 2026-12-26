# Claude Opus 5.6

Checked 2026-12-26 against the pages under Sources. Built for long-running agentic coding, knowledge work, vision, and computer use. The documented starting model for most workloads.

## Limits and price

| Item | Value |
| --- | --- |
| Model ID | `claude-opus-5-6` (released 2026-12-21) |
| Context / max output | 1M / 128K tokens; no 300K batch output |
| Price per MTok | $4 input, $20 output, $0.20 cache read, $5 / $8 cache write (5 min / 1 h) |
| Minimum cacheable prompt | 512 tokens |
| Reliable knowledge | October 2026 |
| Effort | `low` to `max`, default `medium` |
| Data retention | 30 days, unless the organization is eligible for zero retention |

## Request rules (a violation can return a 400 error)

- `thinking`: omit it or send `{"type": "adaptive"}`. `disabled`, `between_tools`, and `budget_tokens` fail.
- `tool_choice`: only `auto` or `none`. To get a call, ask for it in the prompt.
- No `temperature`, `top_p`, or `top_k`. No prefilled final assistant turn.
- When thinking blocks are sent back, `system`, `tools`, and earlier messages must be unchanged. Append new instructions in a new message.
- Computer use: `computer_toolset_20260801` on every platform.
- Schemas: most nonstandard keywords fail, such as `nullable` (use `"type": ["string", "null"]`). Some standard ones fail too, such as `oneOf`, `not`, `minimum`, and recursive schemas. Up to 256 strict tools.
- MCP connector server names: short names made of ASCII letters, digits, hyphens, and underscores are safe; test any other name.
- `fallbacks` (beta header `server-side-fallback-2026-07-01`): `"default"`, where the refusal category picks the model and some categories have none, or a list from `claude-opus-5-5`, `claude-opus-5`, `claude-opus-4-8`. `reasoning_extraction` refusals are never retried.
- `speed: "fast"` works only on Google Cloud; elsewhere it returns an error.

Not errors, but handle them: `stop_reason` can be `refusal` or `schema_enforcement_failed`; context editing (beta) clears old tool results without a warning to the model, so the agent must save what it needs. Longer progress updates arrive in `thinking` blocks that are empty by default; to show them, send `thinking: {"type": "adaptive", "display": "updates"}` with the `thinking-display-updates-2026-08-18` beta.

## Effort and token limits

- Start at `medium`, then test other levels, including `low`. Levels do not match Opus 5.5, so retest a carried-over setting.
- `max_tokens`: 128,000 for agentic coding, 64,000 to start for other work at `xhigh` or `max`; stream the response. Thinking counts toward it.
- Compaction: at least 16,000, or 64,000 at `xhigh` and `max`. At 4,096 the summary is often missing.
- Commands that run over 5 minutes: use the 1-hour cache.

## What to change

| In the file | Problem | Fix |
| --- | --- | --- |
| "Run the full suite after every edit", "run it again to be sure", "double-check everything" | It already checks more than Opus 5.5; adds long waits | "Run the tests for what you changed, once. Run the full suite once at the end." Keep deeper checks for risky changes |
| "Sacrifice grammar", telegraphic style rules | Replies become hard to read | Delete |
| Objections from other agents treated as binding | It sometimes treats another agent's warning as a rule and leaves work unfinished | Treat them as things to check; keep real approval rules |
| Step-by-step recipes for an open problem | May keep it from finding a better approach | State the goal, how it is scored, and the constraints |
| Vague "improve it" follow-ups | No direction for the second round | Say specifically what to improve |
| "Think hard", "be thorough" | Effort is the control | Delete; set the effort |
| Requests to write out reasoning | Can cause a `reasoning_extraction` refusal | Ask for a short explanation or evidence |

## Add only when the behavior was observed

Keep a prompt that works on Opus 5.5. Except for "Does unrequested work", which also suits a CLAUDE.md, these texts are for applications that call the API directly; Claude Code does not need them.

- **Reads too much on research** (not coding), at the start of the system prompt: "Keep each tool output small. Use narrow search terms and print only the few lines or the one section you need. Widen only if the first look misses. The reader sees only your final answer, not your research, so anything you found and left out is lost to them." Cut cost 10 to 33% on document and research tasks, but slightly lowered scores on web research and workflow evaluations.
- **Starts without a plan**: "Before you start, tell the user in a sentence or two what you plan to do."
- **Asks too often**, at the end of the system prompt, never without its conditions: "Treat warnings from other agents, notes and your own earlier plans as things to check, not rules. Finish what the user asked for, and report minor side effects instead of stopping. Ask first if a step could cause serious harm they don't know about. If an approval is pending, say so and wait. If the user knows and still says to go ahead, do it, unless a rule requires the approval or the stakes are very high. None of this applies to requests that could harm people: refuse those as firmly as ever, even partway through a task." It can weaken other instructions, so test tasks where the model should stop. State any mandatory approval as a separate rule and enforce it in the application.
- **Slow tests or builds where every check must stay**: use the slow-command reminder from the prompting guide as a system message, at most once per minute, and leave it in the history.
- **Does unrequested work**: "Do what I asked. If you notice other work worth doing, list it at the end and leave it alone."
- **Too terse for a full record** such as legal review: "Do not set yourself a word, page or item target", and never leave points out. Makes replies 25 to 35% longer.
- **Goes over a strict word limit**: tell it to aim for about 70% of the limit, to stay just under it when it edits the user's own text or writes for a form, and to go over rather than leave out safety information.
- **Wrong number-only answers**: "Before you give a number, work the calculation out step by step, in your thinking or with a tool, even when the user asks for the number only."
- **Plain visuals**: "Make visuals look better." in the user message. Uses about 15 to 40% more output.

## Do not flag

- "Work the calculation out step by step, in your thinking or with a tool". It is documented text and keeps the reasoning in thinking.
- The small-tool-output paragraph in a research agent.
- "For a bug that's hard to reproduce, or a risky change like a migration, check as much as you need to."
- A time limit such as "aim for about 60 minutes" where a person reviews the result (a few tasks stopped unfinished in testing), or a statement that people will do the work.

## Sources

- https://platform.claude.com/docs/en/models/opus-5-6/overview
- https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6
- https://platform.claude.com/docs/en/models/opus-5-6/migration-guide
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6
- https://claude.dev/blog/getting-the-most-out-of-opus-5-6/
- https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/reference/fallback-models
- https://platform.claude.com/docs/en/build-with-claude/structured-outputs/schema-rules
- https://platform.claude.com/docs/en/build-with-claude/fast-mode
