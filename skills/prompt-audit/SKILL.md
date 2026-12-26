---
name: prompt-audit
description: "Audits and fixes instruction files for the Claude model that reads them (Fable 5.2, Opus 5.6, Sonnet 5.6, Haiku 5.5): system prompts, skills, agent definitions, AGENTS.md, CLAUDE.md, and their request settings. Use for \"audit this prompt\", \"check my AGENTS.md\", \"update this skill for Opus 5.6\", \"why does the agent ignore this rule\", or moving a prompt to a newer Claude model. Not for tool schemas (tool-design), building evals (evaluation), context budgeting (context-optimization), or shortening design docs (lossless-doc-compress)."
license: MIT
metadata:
  provenance: repository-original
---

# Prompt Audit

Make an instruction file say what the target model needs and cannot find out, and nothing that works against it.

## Workflow

1. **Find the target.** Take the model, effort, and harness from the request, the frontmatter, or the configuration that loads the file. If several models read it, audit for all of them. If none is named, assume all four and say so. If a reader is not one of these four, apply only the shared rules for it and list it as not checked.
2. **Read the specification of every target** before judging a line. The models differ, and a line that harms one can be required on another.
   - [Fable 5.2](skill://prompt-audit/references/fable-5-2.md)
   - [Opus 5.6](skill://prompt-audit/references/opus-5-6.md)
   - [Sonnet 5.6](skill://prompt-audit/references/sonnet-5-6.md)
   - [Haiku 5.5](skill://prompt-audit/references/haiku-5-5.md)
3. **Protect first.** List what must survive: exact commands, paths, IDs, numbers, approval and safety rules, facts that are not visible in the code, and anything under "Do not flag" in the specification.
4. **Judge every remaining line** with the rules below and the "What to change" table of the specification.
5. **Add text only for a behavior that the owner observed, or where the specification says to add it by default.** Use the wording from the specification.
6. **Check the result:** every protected item is present, no two lines conflict, and every request setting is valid for every target.

An audit request gets findings and proposed edits. Change files only when the user asked for the fix.

## Rules for all four models

| In the file | Do |
| --- | --- |
| IMPORTANT, MUST, ALWAYS, or capitals for emphasis | Write a plain sentence. Emphasis mostly makes the model apply the rule too widely |
| A rule without scope or reason | Add where it applies and why, if the file or request shows it. Do not invent a reason |
| "Think hard", "be thorough", "step by step" as general advice | Delete; effort is the main control |
| A request to write thinking, reasoning, or a scratchpad in the reply, in tags, in a log, or in a JSON or tool input field, and examples that show it | Delete; it can be refused as `reasoning_extraction`. Ask for a short explanation or evidence |
| Folder tours, stack descriptions, dependency lists | Delete what the model can find and would look up. Keep places where the code misleads and facts that take long to dig out |
| Knowledge the model already has | Delete |
| References to files, commands, or models that no longer exist | Fix or delete |
| Two rules that conflict | Keep the one the owner wants; ask if the file does not show it |
| A rule that may never be broken | Keep one plain sentence and recommend a hook, deny rule, or CI check |
| Formatting a linter can check | Delete it if a linter or hook enforces it; otherwise keep the line and recommend one |
| Negative format rules ("no Markdown") | Say what the output should look like |

Do not weaken a prohibition or an approval rule while you remove emphasis: "NEVER push to main" becomes "Do not push to main", not "Avoid pushing to main".

## Rules by file type

- **AGENTS.md and CLAUDE.md** at the root load in every session. By default Claude Code skips `AGENTS.md` when a `CLAUDE.md` or `CLAUDE.local.md` exists in or above the working directory. Keep commands, conventions, misleading places in the code, decisions that are not in the repository, and corrections made twice. Aim for under 200 lines per file. Move procedures to a skill and rules for one directory to a scoped file.
- **Skills.** The description says in the third person what the skill does and when to use it, with words users type, in at most 1,024 characters. Keep `SKILL.md` under 500 lines and link every reference directly from it. Use forward slashes. Give one default, not a menu of options. Remove dates that will expire. Keep exact commands for fragile operations; give a goal for open ones.
- **Agent definitions.** State the task, the boundaries, what to return, and the tools. The description says when to delegate to it. Check that the effort is set explicitly, in the definition or in the configuration that assigns its model. Set the model when the default is wrong for the task.
- **System prompts.** Keep the text unchanged for the whole conversation and put changing values in the newest turn. Tell the owner to apply your edits in new conversations only. Put long documents above the question.
- **Request settings.** Check every field against "Request rules" of each target. Replace a removed field with its substitute: sampling parameters with prompt text, thinking budgets with effort, format prefills with structured outputs. Effort levels differ between models: set a level that was carried over without a test to the documented starting level, and tell the owner to compare levels.

## When the targets differ

Keep only what is right for every target in the shared file. Put the rest where one model reads it: the agent definition or the preset. Use a section that names the model only when neither exists. Name the model in the finding.

## Output

Return findings first, one line each, highest impact first: the line or quote, the problem, the model it affects, the fix. Separate errors (the request fails or is refused) from harm (worse results or cost) and from cleanup. Then give every edit you propose: only the changed lines, before and after, when few lines change; the full revised file when most of it changes or the user asks for it. List what you did not check, and any setting that the owner must change outside the file.

A layout that the caller specifies overrides this one; follow it exactly.

## Failure modes

- Applying one checklist to every model, for example removing a forced `tool_choice` that is valid on the target.
- Deleting a line that looks obsolete but fixes a documented weakness of the target.
- Dropping a command, number, or prohibition while shortening.
- Pasting every remedy from the specification into the file.
- Reporting an improvement without a measurement. An audit is a proposal; run the owner's evaluation to confirm it.
