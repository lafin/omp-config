import { describe, expect, test } from "bun:test";
import leancode, { leancodeReminder } from "../hooks/pre/leancode";

const MARKER = "[omp:leancode-state]";

type Callback = (...args: unknown[]) => Promise<unknown>;

function loadHook(extension = leancode) {
  const handlers: Record<string, Callback | undefined> = {};
  let command: Callback | undefined;
  const statuses: Array<[string, string | undefined]> = [];
  const notifications: Array<[string, string | undefined]> = [];
  const apiShape = {
    on(name: string, handler: Callback) {
      handlers[name] = handler;
    },
    registerCommand(name: string, definition: { handler: Callback }) {
      expect(name).toBe("leancode");
      command = definition.handler;
    },
  };
  // The test double intentionally implements only the two registration methods used by this hook.
  const api = apiShape as unknown as Parameters<typeof leancode>[0];
  const branch: Array<Record<string, unknown>> = [];
  const context = {
    sessionManager: { getBranch: () => branch },
    ui: {
      setStatus(key: string, value: string | undefined) {
        statuses.push([key, value]);
      },
      notify(message: string, type?: string) {
        notifications.push([message, type]);
      },
    },
  };
  const callback = (name: string): Callback => {
    const registered = handlers[name];
    if (!registered) throw new Error(`Missing ${name} handler`);
    return registered;
  };

  extension(api);

  return {
    statuses,
    notifications,
    start: () => callback("session_start")({}, context),
    setMode: (mode: string) => {
      if (!command) throw new Error("Missing leancode command");
      return command(mode, context);
    },
    branch,
    compact: () => callback("session_compact")({}, context),
    toolResult: () => callback("tool_result")({}, context),
    // Starts a prompt and persists the returned message, as OMP does.
    prompt: async (): Promise<string | undefined> => {
      const result = (await callback("before_agent_start")({}, context)) as
        | { message: { customType: string; content: string; attribution: string } }
        | undefined;
      if (!result) return undefined;
      expect(result.message.attribution).toBe("agent");
      expect(result.message.content).toContain(MARKER);
      branch.push({ type: "custom_message", ...result.message });
      return result.message.content;
    },
  };
}

describe("leancode hook state", () => {
  test("reminders distinguish every active intensity and explicit off", () => {
    for (const mode of ["lite", "full", "ultra"] as const) {
      expect(leancodeReminder(mode)).toContain(`ACTIVE at ${mode}`);
    }
    expect(leancodeReminder("off")).toContain("Leancode is OFF");
    expect(leancodeReminder("off")).toContain("Do not apply leancode instructions");
  });

  test("active reminders let an explicitly requested report or format win; off does not", () => {
    for (const mode of ["lite", "full", "ultra"] as const) {
      expect(leancodeReminder(mode)).toContain("an explicitly requested report or format wins");
    }
    expect(leancodeReminder("off")).not.toContain("report or format wins");
  });

  test("active reminders keep the safety limits and require failed checks to be reported", () => {
    for (const mode of ["lite", "full", "ultra"] as const) {
      expect(leancodeReminder(mode)).toContain("Never cut trust-boundary validation");
      expect(leancodeReminder(mode)).toContain("failed or unrun checks");
    }
  });

  test("a mode is announced once, and each change appends one reminder", async () => {
    const hook = loadHook();
    await hook.start();
    expect(await hook.prompt()).toContain("ACTIVE at full");
    expect(await hook.prompt()).toBeUndefined();

    for (const mode of ["lite", "ultra", "off", "full"] as const) {
      await hook.setMode(mode);
      expect(await hook.prompt()).toContain(mode === "off" ? "Leancode is OFF" : `ACTIVE at ${mode}`);
      expect(await hook.prompt()).toBeUndefined();
    }
    expect(hook.branch).toHaveLength(5);

    expect(hook.statuses).toEqual([
      ["leancode", "lean:full"],
      ["leancode", "lean:lite"],
      ["leancode", "lean:ultra"],
      ["leancode", "lean:off"],
      ["leancode", "lean:full"],
    ]);
    expect(hook.notifications).toEqual([
      ["leancode lite", "info"],
      ["leancode ultra", "info"],
      ["leancode off", "info"],
      ["leancode full", "info"],
    ]);
  });

  test("compaction and /clear make the next prompt announce the mode again", async () => {
    const hook = loadHook();
    for (const type of ["compaction", "reset_boundary"]) {
      await hook.prompt();
      hook.branch.push({ type });
      expect(await hook.prompt()).toContain("ACTIVE at full");
    }
  });

  test("a compaction or mode change during a run is delivered with one tool result", async () => {
    const hook = loadHook();
    await hook.prompt();
    expect(await hook.toolResult()).toBeUndefined();
    await hook.compact();
    expect(await hook.toolResult()).toEqual({ additionalContext: leancodeReminder("full") });
    expect(await hook.toolResult()).toBeUndefined();
    await hook.setMode("lite");
    expect(await hook.toolResult()).toEqual({ additionalContext: leancodeReminder("lite") });
    // Back to the mode in the last appended reminder: the model still last heard "lite".
    await hook.setMode("full");
    expect(await hook.prompt()).toContain("ACTIVE at full");
  });

  test("invalid input reports the current mode without changing it", async () => {
    const hook = loadHook();
    await hook.start();
    await hook.setMode("constructor");
    const reminder = await hook.prompt();

    expect(hook.statuses).toEqual([["leancode", "lean:full"]]);
    expect(hook.notifications).toEqual([["leancode: full (use lite|full|ultra|off)", "info"]]);
    expect(reminder).toContain("ACTIVE at full");
  });

  test("mode persists across in-process hook instances", async () => {
    const firstSession = loadHook();
    await firstSession.setMode("off");

    const nextSession = loadHook();
    await nextSession.start();

    expect(nextSession.statuses).toEqual([["leancode", "lean:off"]]);
    expect(await nextSession.prompt()).toContain("Leancode is OFF");
    await firstSession.setMode("full");
  });

  test("a fresh process defaults to full", async () => {
    const firstProcess = loadHook();
    await firstProcess.setMode("off");
    expect(await firstProcess.prompt()).toContain("Leancode is OFF");

    // A distinct module instance has the same clean state as a restarted process.
    const restartedModule = await import("../hooks/pre/leancode.ts?restart-default");
    const restartedProcess = loadHook(restartedModule.default);
    await restartedProcess.start();
    expect(restartedProcess.statuses).toEqual([["leancode", "lean:full"]]);
    expect(await restartedProcess.prompt()).toContain("ACTIVE at full");
    await firstProcess.setMode("full");
  });
});
