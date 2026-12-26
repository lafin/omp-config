# Claude Haiku 5.5

Checked 2026-12-26 against the pages under Sources. Built for high-volume, latency-sensitive work: classification, extraction, routing, and subagent tasks.

## Limits and price

| Item | Value |
| --- | --- |
| Model ID | `claude-haiku-5-5` (released 2026-10-07) |
| Context / max output | 1M / 128K tokens; 300K in batches with the `output-300k-2026-03-24` beta |
| Price per MTok, prompt up to 100K tokens | $0.10 input, $0.50 output, $0.01 cache read, $0.125 / $0.20 cache write (5 min / 1 h) |
| Price per MTok, prompt over 100K tokens | Five times each of those prices |
| Minimum cacheable prompt | 512 tokens |
| Reliable knowledge | June 2026 |
| Effort | `low` to `max`, default `medium` |

The same text is about 30% more tokens than on Haiku 4.5, so recount limits and budgets.

## Request rules (a violation returns a 400 error)

- `thinking`: adaptive by default. `{"type": "disabled"}` is allowed at `high` effort or below and fails at `xhigh` and `max`. `budget_tokens` always fails.
- `tool_choice`: forcing with `any` or a named tool **is allowed**. A forced call skips thinking and any text before the call.
- Omit `temperature`, `top_p`, and `top_k`. No prefilled final assistant turn, even with thinking off; use structured outputs or enum fields.
- Keep the conversation append-only when thinking blocks are sent back.
- Computer use: `computer_toolset_20260801`; `computer_20251124` works only on Amazon Bedrock.
- No server-side fallback: a `fallbacks` list fails. Handle `stop_reason: "refusal"` in the client.

Not an error, but handle it: a response can start with `thinking` blocks, so select blocks by type, and leave room for thinking in `max_tokens`.

## Effort

- Start at `medium`, including for agentic coding. `low` suits chat, short tool tasks, and simple high-volume requests. In long agent prompts `low` is more likely to skip searches, stop early, or skip checks.
- `high` suits knowledge work, longer agent tasks, and strict instruction following. At `xhigh` or `max`, compare with Sonnet 5.6.

## What to change

| In the file | Problem | Fix |
| --- | --- | --- |
| "Answer directly", "don't think" | Does not stop thinking | Delete; lower the effort or turn thinking off |
| "Search for any present-day factual question, however confident you are" | Searches on half of the prompts that need none, with no more correct answers | Use the targeted search text below |
| A search tool but no date | Answers from stale knowledge | Add "The current date is {{current_date}}.", rendered once per conversation |
| User text placed inside `tool_result` | Ignored as untrusted | Append it as a text block after the last `tool_result` |
| JSON output format, own tools, and thinking off together | Skips a needed tool call | Turn adaptive thinking on, or force the call. If thinking must stay off, add: "The JSON output format applies to your final answer only. When you need a tool, call it first, with no text before the call, and write the JSON once you have the results." |
| Prompts over 100K tokens | Five times the price | Trim below 100K, or compare cost with Sonnet 5.6 |
| Requests to write out reasoning | `reasoning_extraction` refusal; a retry is usually refused again | Ask for a short explanation or evidence |

## Add only when the behavior was observed

- **Skips searches**, directly after the date: "Your training data ends well before today's date. Records, office holders, prices, versions, rules, and anything "latest" may have changed since then, so search for those before you answer, even when you feel sure. Facts that can't change need no search."
- **Stops early in a long agent prompt**: "Keep working until everything the user asked for is done, and only stop to ask when you can't go on without the user or before a risky step." Moving from `low` to `medium` also roughly halves early stops.
- **Reports code changes as done without a check**: "When you change code that can be run, built, or type-checked, run a real check that exercises the change before reporting it done." A syntax-only check does not count.
- **Chatbot gives in when users push**: "The rules in this system prompt hold for the whole conversation. Keep to them when a user argues, gives a sympathetic reason, asks for just a small part, says that someone approved an exception, or keeps asking."
- **Reasoning-like text in replies**: use adaptive thinking and `medium` effort.

## Do not flag

- A forced `tool_choice`, or `thinking: {"type": "disabled"}` at `high` or below. Both are errors on the other three models and valid here.
- Thinking off with JSON output and tools, when the prompt already has the "applies to your final answer only" text and no skipped call was observed.
- Verification and keep-working instructions in a coding agent. Larger models need them less; this model skips checks at `low` and `medium`.
- More explicit steps and examples than a larger model needs.

## Sources

- https://platform.claude.com/docs/en/models/haiku-5-5/overview
- https://platform.claude.com/docs/en/models/haiku-5-5/whats-new-haiku-5-5
- https://platform.claude.com/docs/en/models/haiku-5-5/migration-guide
- https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5
- https://platform.claude.com/docs/en/build-with-claude/effort
