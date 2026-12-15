// agterm-status — puts omp's run state on its agterm sidebar row and pins
// `omp … --restore <session>` as the pane's command for agterm's Re-run restore mode.
//
// Inert outside agterm (no AGTERM_SESSION_ID) and in an omp started from another
// agent's tool shell (OMPCODE), so a nested worker never repaints its parent's row.
// Disable per profile with `disabledExtensions: [extension-module:agterm-status]`.

import { existsSync } from "node:fs";

import type { ExtensionAPI, ExtensionContext } from "@oh-my-pi/pi-coding-agent";

// Launch flags carried into the restart command; prompts and session selectors are dropped.
const KEEP: Record<string, true> = { "--profile": true, "--config": true, "--model": true, "--thinking": true, "-e": true, "--extension": true };
const quote = (s: string) => (/^[\w@%+=:,./-]+$/.test(s) ? s : `'${s.replaceAll("'", `'\\''`)}'`);

export function restoreCommand(argv: string[], file: string): string {
  const out = ["omp"];
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (!KEEP[arg.split("=", 1)[0]]) continue;
    if (arg.includes("=")) out.push(quote(arg));
    else if (i + 1 < argv.length) out.push(quote(arg), quote(argv[++i]));
  }
  return [...out, "--restore", quote(file)].join(" ");
}

// The sidebar info line under the row, ported from agterm's cookbook/claude-git-info:
// `🌿 branch ● 3 ↑2 ↓1`, `🌱 spike ✓ clean local only`, `📍 b64de22 detached`. Undefined outside git.
export function gitLine(porcelain: string): string | undefined {
  let head = "", oid = "", up = false, ahead = 0, behind = 0, changed = 0;
  for (const l of porcelain.split("\n")) {
    if (l.startsWith("# branch.oid ")) oid = l.slice(13, 20);
    else if (l.startsWith("# branch.head ")) head = l.slice(14);
    else if (l.startsWith("# branch.upstream ")) up = true;
    else if (l.startsWith("# branch.ab ")) [ahead, behind] = l.slice(12).split(" ").map(n => Math.abs(Number(n)));
    else if (/^[12u?] /.test(l)) changed++;
  }
  if (!head) return undefined;
  const detached = head === "(detached)";
  let name = detached ? oid : head;
  if (name.length > 60) name = `${name.slice(0, 59)}…`;
  const parts = [`${detached ? "📍" : up ? "🌿" : "🌱"} **${name.replace(/[[\]\\`*_{}()<>#+!|~^&.-]/g, "\\$&")}**`];
  if (detached) parts.push("^[detached](dim: true)");
  parts.push(changed ? `^[● ${changed}](color: "orange")` : `^[✓ clean](color: "green")`);
  if (ahead) parts.push(`^[↑${ahead}](color: "blue")`);
  if (behind) parts.push(`^[↓${behind}](color: "purple")`);
  if (!up && !detached) parts.push("^[local only](dim: true)");
  return parts.join(" ");
}

export default function (pi: ExtensionAPI) {
  const { AGTERM_SESSION_ID: target, AGTERM_SOCKET: socket, AGTERM_PANE: pane, AGTERM_PANE_ID: paneId, OMPCODE } = process.env;
  if (!target || OMPCODE) return;
  pi.setLabel("agterm status");

  const self = ["--target", target];
  if (socket) self.push("--socket", socket);
  const where = [...self];
  // --pane is agterm's fallback when the --pane-id token no longer resolves.
  if (pane) where.push("--pane", pane);
  if (paneId) where.push("--pane-id", paneId);

  // Serialized so writes land in order, but never awaited by the agent loop; failures are advisory.
  let queue: Promise<void> = Promise.resolve();
  const run = (job: () => Promise<unknown>) => (queue = queue.then(job).then(() => {}, () => {}));
  const exec = (command: string, args: string[]) => pi.exec(command, args, { timeout: 2000 });
  const ctl = (...args: string[]) => run(() => exec("agtermctl", ["session", ...args, ...where]));

  // Subagents, the advisor, and RPC/print runs share the pane but are not its agent.
  const main = (ctx: ExtensionContext) => ctx.mode === "tui" && ctx.agent.kind === "main";
  const status = (state: string, ...flags: string[]) => (_event: unknown, ctx: ExtensionContext) => {
    if (main(ctx)) ctl("status", state, ...flags);
  };
  const onAsk = (state: string) => (event: { toolName: string }, ctx: ExtensionContext) => {
    if (event.toolName === "ask") status(state)(event, ctx);
  };

  let pinned: string | undefined;

  // `session info` takes no pane flags; the line is per row. Written only when it changes.
  let shown: string | undefined;
  const setInfo = (line: string | undefined) => {
    if (line === shown) return;
    shown = line;
    return exec("agtermctl", ["session", "info", ...(line ? ["--markdown", "--hide-after", "86400", line] : ["--clear"]), ...self]);
  };
  const refreshInfo = (_event: unknown, ctx: ExtensionContext) => {
    if (!main(ctx)) return;
    const cwd = ctx.cwd;
    run(async () => {
      const r = await exec("git", ["-C", cwd, "--no-optional-locks", "status", "--porcelain=v2", "--branch", "--untracked-files=all"]);
      await setInfo(r.code === 0 ? gitLine(r.stdout) : undefined);
    });
  };
  pi.on("session_start", refreshInfo);
  pi.on("turn_end", refreshInfo);
  pi.on("session_stop", refreshInfo);

  pi.on("agent_start", status("active"));
  // agterm clears the row on Esc/Ctrl-C even when omp keeps running (Esc closing an overlay); repaint each turn.
  pi.on("turn_start", status("active"));
  pi.on("tool_call", onAsk("blocked"));
  pi.on("tool_result", onAsk("active"));
  pi.on("tool_approval_requested", status("blocked"));
  pi.on("tool_approval_resolved", status("active"));
  pi.on("plan_review_requested", status("blocked"));
  pi.on("plan_review_resolved", status("active"));
  // Fires only for the main session, after background jobs settle; never for an errored turn.
  pi.on("session_stop", status("completed", "--auto-reset"));

  // The transcript is written lazily; pin once it exists, again after /new, /resume, a branch or a switch.
  const pin = (_event: unknown, ctx: ExtensionContext) => {
    if (!main(ctx)) return;
    const file = ctx.sessionManager.getSessionFile();
    if (file && file !== pinned && existsSync(file)) {
      pinned = file;
      ctl("restore", restoreCommand(process.argv.slice(2), file));
    }
  };
  pi.on("session_start", pin);
  pi.on("session_switch", pin);
  pi.on("session_branch", pin);

  pi.on("agent_end", (event, ctx) => {
    if (!main(ctx)) return;
    const last = event.messages.at(-1);
    if (last?.role === "assistant" && last.stopReason === "error") ctl("status", "blocked");
    // An aborted turn skips session_stop, so nothing else would clear the active/blocked row.
    else if (last?.role === "assistant" && last.stopReason === "aborted") ctl("status", "idle");
    pin(event, ctx);
  });

  // An operator quit (/exit, Ctrl+D) leaves a plain shell; an agterm quit or crash keeps the pin.
  pi.on("session_before_shutdown", (_event, ctx) => {
    if (!main(ctx)) return;
    pinned = undefined;
    ctl("restore", "--clear");
    return queue.then(() => undefined);
  });

  pi.on("session_shutdown", (_event, ctx) => {
    if (!main(ctx)) return;
    ctl("status", "idle");
    run(() => setInfo(undefined));
    return queue;
  });
}
