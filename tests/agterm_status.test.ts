import { afterEach, describe, expect, test } from "bun:test";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import agtermStatus, { gitLine, restoreCommand } from "../extensions/agterm-status";

type Callback = (event: unknown, ctx: unknown) => unknown;
const ENV = ["AGTERM_SESSION_ID", "AGTERM_SOCKET", "AGTERM_PANE", "AGTERM_PANE_ID", "OMPCODE"] as const;
const saved = Object.fromEntries(ENV.map(k => [k, process.env[k]]));
const dirs: string[] = [];

afterEach(() => {
  for (const k of ENV) {
    if (saved[k] === undefined) delete process.env[k];
    else process.env[k] = saved[k];
  }
  for (const dir of dirs.splice(0)) rmSync(dir, { recursive: true, force: true });
});

function load(env: Partial<Record<(typeof ENV)[number], string>>, git = "") {
  for (const k of ENV) delete process.env[k];
  Object.assign(process.env, env);
  const handlers: Record<string, Callback> = {};
  const calls: string[][] = [];
  agtermStatus({
    setLabel() {},
    on(name: string, handler: Callback) {
      handlers[name] = handler;
    },
    async exec(command: string, args: string[]) {
      if (command === "git") return { code: 0, stdout: git, stderr: "" };
      calls.push([command, ...args]);
      return { code: 0, stdout: "", stderr: "" };
    },
  } as unknown as Parameters<typeof agtermStatus>[0]);
  let file: string | undefined;
  const ctx = (kind = "main", mode = "tui") => ({ mode, cwd: "/repo", agent: { kind }, sessionManager: { getSessionFile: () => file } });
  // Handlers push through one serial queue; shutdown handlers return it, so awaiting them drains it.
  return { handlers, calls, ctx, setFile: (f?: string) => (file = f) };
}

const TARGET = ["--target", "S1", "--socket", "/tmp/sock", "--pane", "left", "--pane-id", "P1"];

describe("agterm status extension", () => {
  test("stays unregistered outside agterm and under another agent's tool shell", () => {
    expect(Object.keys(load({}).handlers)).toEqual([]);
    expect(Object.keys(load({ AGTERM_SESSION_ID: "S1", OMPCODE: "1" }).handlers)).toEqual([]);
  });

  test("maps the main session's run to agterm statuses in order", async () => {
    const ext = load({ AGTERM_SESSION_ID: "S1", AGTERM_SOCKET: "/tmp/sock", AGTERM_PANE: "left", AGTERM_PANE_ID: "P1" });
    const { handlers: h, ctx } = ext;
    h.agent_start({}, ctx());
    h.turn_start({}, ctx());
    h.tool_call({ toolName: "read" }, ctx());
    h.tool_call({ toolName: "ask" }, ctx());
    h.tool_result({ toolName: "ask" }, ctx());
    h.tool_approval_requested({}, ctx());
    h.tool_approval_resolved({}, ctx());
    h.session_stop({}, ctx());
    h.agent_end({ messages: [{ role: "assistant", stopReason: "error" }] }, ctx());
    await h.session_shutdown({}, ctx());
    expect(ext.calls).toEqual(
      [["active"], ["active"], ["blocked"], ["active"], ["blocked"], ["active"], ["completed", "--auto-reset"], ["blocked"], ["idle"]].map(
        s => ["agtermctl", "session", "status", ...s, ...TARGET],
      ),
    );
  });

  test("ignores subagents, the advisor, and non-TUI runs", async () => {
    const ext = load({ AGTERM_SESSION_ID: "S1" });
    for (const c of [ext.ctx("sub"), ext.ctx("main", "rpc")]) {
      ext.handlers.agent_start({}, c);
      ext.handlers.turn_start({}, c);
      ext.handlers.tool_call({ toolName: "ask" }, c);
      ext.handlers.session_stop({}, c);
      await ext.handlers.session_shutdown({}, c);
    }
    await ext.handlers.session_shutdown({}, ext.ctx()); // drains the queue a misrouted call would sit in
    expect(ext.calls).toEqual([["agtermctl", "session", "status", "idle", "--target", "S1"]]);
  });

  test("pins the restore command once per existing transcript and clears it on operator quit", async () => {
    const dir = mkdtempSync(join(tmpdir(), "agterm-status-"));
    dirs.push(dir);
    const ext = load({ AGTERM_SESSION_ID: "S1" });
    const { handlers: h, ctx } = ext;
    const end = { messages: [{ role: "assistant", stopReason: "stop" }] };
    const a = join(dir, "a.jsonl");
    const b = join(dir, "b.jsonl");
    ext.setFile(a);
    h.agent_end(end, ctx()); // lazy transcript not on disk yet: no pin
    writeFileSync(a, "");
    h.agent_end(end, ctx());
    h.agent_end(end, ctx()); // same file: no second pin
    writeFileSync(b, "");
    ext.setFile(b); // /new or a session switch
    h.agent_end(end, ctx());
    await h.session_before_shutdown({}, ctx());
    await h.session_before_shutdown({}, ctx()); // clears even with nothing pinned (relaunched, quit before a turn)
    const argv = process.argv.slice(2);
    expect(ext.calls).toEqual([
      ["agtermctl", "session", "restore", restoreCommand(argv, a), "--target", "S1"],
      ["agtermctl", "session", "restore", restoreCommand(argv, b), "--target", "S1"],
      ["agtermctl", "session", "restore", "--clear", "--target", "S1"],
      ["agtermctl", "session", "restore", "--clear", "--target", "S1"],
    ]);
  });

  test("pins an existing transcript on session start and switch without a turn", async () => {
    const dir = mkdtempSync(join(tmpdir(), "agterm-status-"));
    dirs.push(dir);
    const ext = load({ AGTERM_SESSION_ID: "S1" });
    const a = join(dir, "a.jsonl");
    const b = join(dir, "b.jsonl");
    writeFileSync(a, "");
    writeFileSync(b, "");
    ext.setFile(a);
    ext.handlers.session_start({}, ext.ctx());
    ext.setFile(b);
    ext.handlers.session_switch({}, ext.ctx());
    await ext.handlers.session_before_shutdown({}, ext.ctx());
    const argv = process.argv.slice(2);
    expect(ext.calls.slice(0, 2)).toEqual([
      ["agtermctl", "session", "restore", restoreCommand(argv, a), "--target", "S1"],
      ["agtermctl", "session", "restore", restoreCommand(argv, b), "--target", "S1"],
    ]);
  });

  test("keeps the git line under the row, writes only changes, clears it on exit", async () => {
    const ext = load({ AGTERM_SESSION_ID: "S1", AGTERM_PANE: "left" }, "# branch.oid abc1234def\n# branch.head main\n? new.ts\n");
    ext.handlers.session_start({}, ext.ctx());
    ext.handlers.turn_end({}, ext.ctx()); // unchanged: no second write
    ext.handlers.turn_end({}, ext.ctx("sub"));
    await ext.handlers.session_shutdown({}, ext.ctx());
    expect(ext.calls).toEqual([
      ["agtermctl", "session", "info", "--markdown", "--hide-after", "86400", gitLine("# branch.head main\n? x\n")!, "--target", "S1"],
      ["agtermctl", "session", "status", "idle", "--target", "S1", "--pane", "left"],
      ["agtermctl", "session", "info", "--clear", "--target", "S1"],
    ]);
  });

  test("an aborted turn returns the row to idle", async () => {
    const ext = load({ AGTERM_SESSION_ID: "S1" });
    ext.handlers.agent_end({ messages: [{ role: "assistant", stopReason: "aborted" }] }, ext.ctx());
    await ext.handlers.session_shutdown({}, ext.ctx());
    expect(ext.calls[0]).toEqual(["agtermctl", "session", "status", "idle", "--target", "S1"]);
  });
});

describe("gitLine", () => {
  test("renders branch, changes, ahead/behind, upstream and detached states like the agterm recipe", () => {
    const up = "# branch.oid 1234567890\n# branch.head feat_x\n# branch.upstream origin/feat_x\n";
    expect(gitLine(`${up}# branch.ab +2 -0\n1 .M N... a\n1 M. N... b\n? c\n`)).toBe(
      '🌿 **feat\\_x** ^[● 3](color: "orange") ^[↑2](color: "blue")',
    );
    expect(gitLine(`${up}# branch.ab +0 -4\n`)).toBe('🌿 **feat\\_x** ^[✓ clean](color: "green") ^[↓4](color: "purple")');
    expect(gitLine("# branch.oid 1234567890\n# branch.head spike\n")).toBe(
      '🌱 **spike** ^[✓ clean](color: "green") ^[local only](dim: true)',
    );
    expect(gitLine("# branch.oid b64de22aaaa\n# branch.head (detached)\n")).toBe(
      '📍 **b64de22** ^[detached](dim: true) ^[✓ clean](color: "green")',
    );
    expect(gitLine("")).toBeUndefined();
  });
});

describe("restoreCommand", () => {
  test("keeps launch configuration, drops prompts and session selectors, quotes for the shell", () => {
    const argv = [
      "--profile", "home", "--config", "/p/my presets/x.yml", "--resume", "abc", "-c", "--model=kessel/m:high",
      "--thinking", "high", "fix it's bug", "-e", "/x.ts", "--profile",
    ];
    expect(restoreCommand(argv, "/s/it's.jsonl")).toBe(
      "omp --profile home --config '/p/my presets/x.yml' --model=kessel/m:high --thinking high -e /x.ts --restore '/s/it'\\''s.jsonl'",
    );
  });
});
