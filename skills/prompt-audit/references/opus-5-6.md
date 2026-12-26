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

## Request rules (a violation returns a 400 error)

- `thinking`: omit it or send `{"type": "adaptive"}`. `disabled`, `between_tools`, and `budget_tokens` fail.
- `tool_choice`: only `auto` or `none`. To get a call, ask for it in the prompt.
- No `temperature`, `top_p`, or `top_k`. No prefilled final assistant turn.
- When thinking blocks are sent back, `system`, `tools`, and earlier messages must be unchanged. Append new instructions in a new message.
- Computer use: `computer_toolset_20260801` on every platform.
- Schemas: standard JSON Schema keywords only, so no `nullable`. Up to 256 strict tools.
- MCP connector server names: ASCII letters, digits, hyphens, underscores.
- `fallbacks`: `"default"` (beta; the refusal category picks the model) or a list from `claude-opus-5-5`, `claude-opus-5`, `claude-opus-4-8`.

Not errors, but handle them: `stop_reason` can be `refusal` or `schema_enforcement_failed`; old tool results are cleared without a warning to the model. Longer progress updates arrive in `thinking` blocks that are empty by default; to show them, send `thinking: {"type": "adaptive", "display": "updates"}` with the `thinking-display-updates-2026-08-18` beta.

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
| Objections from other agents treated as binding | It already defers too easily and leaves work unfinished | Treat them as things to check; keep real approval rules |
| Step-by-step recipes for an open problem | Caps what it finds by itself | State the goal, how it is scored, and the constraints |
| Vague "improve it" follow-ups | Weak second round | Say specifically what to improve |
| "Think hard", "be thorough" | Effort is the control | Delete; set the effort |
| Requests to write out reasoning | `reasoning_extraction` refusal | Ask for a short explanation or evidence |

## Add only when the behavior was observed

- **Reads too much on research** (not coding), at the start of the system prompt: "Keep each tool output small. Use narrow search terms and print only the few lines or the one section you need. Widen only if the first look misses. The reader sees only your final answer, not your research, so anything you found and left out is lost to them." Cuts cost 10 to 33%.
- **Starts without a plan**: "Before you start, tell the user in a sentence or two what you plan to do."
- **Asks too often**: "Treat warnings from other agents, notes and your own earlier plans as things to check, not rules. Finish what the user asked for, and report minor side effects instead of stopping." State any mandatory approval as a separate rule.
- **Does unrequested work**: "Do what I asked. If you notice other work worth doing, list it at the end and leave it alone."
- **Too terse for a full record** such as legal review: "Do not set yourself a word, page or item target", and never leave points out.
- **Goes over a strict word limit**: tell it to aim for about 70% of the limit.
- **Wrong number-only answers**: "Before you give a number, work the calculation out step by step, in your thinking or with a tool, even when the user asks for the number only."
- **Plain visuals**: "Make visuals look better." in the user message.

## Do not flag

- "Work the calculation out step by step, in your thinking or with a tool". It keeps the reasoning in thinking, so it is not reasoning extraction.
- The small-tool-output paragraph in a research agent.
- "For a risky change such as a migration, check as much as you need to."
- A time limit such as "aim for about 60 minutes", or a statement that people will do the work.

## Sources

- https://platform.claude.com/docs/en/models/opus-5-6/overview
- https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6
- https://platform.claude.com/docs/en/models/opus-5-6/migration-guide
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6
- https://claude.dev/blog/getting-the-most-out-of-opus-5-6/
