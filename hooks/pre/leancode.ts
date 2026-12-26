import type { ExtensionAPI, ExtensionContext } from "@oh-my-pi/pi-coding-agent";

type Level = "lite" | "full" | "ultra" | "off";

const DEFAULT_LEVEL: Level = "full";
const LEVELS: Record<Level, true> = { lite: true, full: true, ultra: true, off: true };
const MESSAGE_TYPE = "omp-config.leancode-state";
const STATE_MARKER = "[omp:leancode-state]";
const STATE_PREFIX = `<system-reminder>${STATE_MARKER} `;
const STATE_SUFFIX = " Full text: skill://leancode</system-reminder>";
const ACTIVE_INSTRUCTIONS: Record<Exclude<Level, "off">, string> = {
  lite: "Apply the four reflexes. Build exactly what was asked; name the leaner alternative in one line and let the user decide.",
  full: "Apply the four reflexes. Prefer reuse, stdlib, and native features; use the shortest working diff; for non-trivial logic, leave one small runnable check and run it once after the last edit, unless your role or assignment rules out edits, tests, or commands.",
  ultra: "Apply the four reflexes as a YAGNI extremist: prefer removing code that this change makes unnecessary over adding code, ship the smallest working solution, and challenge excess requirements.",
};
const LIMITS =
  "Never cut trust-boundary validation, data-loss handling, security, accessibility, or anything explicitly requested.";
const REPORTING =
  "Lead with the code or result. Keep the closing note brief, in full sentences, and always state failed or unrun checks, assumptions, and open decisions; an explicitly requested report or format wins.";

let level: Level = DEFAULT_LEVEL;

export function leancodeReminder(level: Level): string {
  const instruction =
    level === "off"
      ? "Leancode is OFF. Do not apply leancode instructions. This current state overrides older leancode reminders. Re-enable with /leancode lite, /leancode full, or /leancode ultra."
      : `Leancode is ACTIVE at ${level} intensity. ${ACTIVE_INSTRUCTIONS[level]} The reflexes: think before coding, simplicity first, surgical changes, goal-driven execution. ${LIMITS} ${REPORTING} This state holds until the user changes it or a newer leancode reminder arrives.`;
  return `${STATE_PREFIX}${instruction}${STATE_SUFFIX}`;
}

// The reminder the model can still see: nothing before a compaction or /clear counts.
function visibleReminder(ctx: ExtensionContext): unknown {
  const branch = ctx.sessionManager.getBranch();
  for (let i = branch.length - 1; i >= 0; i--) {
    const entry = branch[i];
    if (entry.type === "compaction" || entry.type === "reset_boundary") return undefined;
    if (entry.type === "custom_message" && entry.customType === MESSAGE_TYPE) return entry.content;
  }
  return undefined;
}

function isLevel(value: string): value is Level {
  return Object.hasOwn(LEVELS, value);
}

export default function leancode(pi: ExtensionAPI): void {
  let refresh = false;
  // The branch scan cannot see a reminder sent with a tool result, now or before a resume.
  let resend = true;

  pi.on("session_start", async (_event, ctx) => {
    ctx.ui.setStatus("leancode", `lean:${level}`);
  });

  // Append the reminder to history once per mode instead of injecting it into each request:
  // models that bind reasoning to its prefix reject or drop reasoning when earlier messages change.
  pi.on("before_agent_start", async (_event, ctx) => {
    refresh = false;
    const content = leancodeReminder(level);
    if (!resend && visibleReminder(ctx) === content) return;
    resend = false;
    return { message: { customType: MESSAGE_TYPE, content, display: false, attribution: "agent" } };
  });

  // A compaction or mode change during a run reaches the model with the next tool result.
  pi.on("session_compact", async () => {
    refresh = true;
  });
  pi.on("tool_result", async () => {
    if (!refresh) return;
    refresh = false;
    resend = true;
    return { additionalContext: leancodeReminder(level) };
  });

  pi.registerCommand("leancode", {
    description: "Set leancode intensity: lite | full | ultra | off",
    handler: async (args, ctx) => {
      const next = String(args ?? "").trim().toLowerCase();
      if (!isLevel(next)) {
        ctx.ui.notify(`leancode: ${level} (use lite|full|ultra|off)`, "info");
        return;
      }
      level = next;
      refresh = true;
      ctx.ui.setStatus("leancode", `lean:${level}`);
      ctx.ui.notify(`leancode ${level}`, "info");
    },
  });
}
