// Starts tools/replay/server.py, which answers with the recorded fixtures. Nothing here reaches a live API.
import { type ChildProcess, spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { createInterface } from "node:readline";

/** The repo root: the nearest ancestor with spec/cases/ (Stryker runs tests from a sandbox copy). */
export function repoRoot(): URL {
  for (let dir = new URL("./", import.meta.url); dir.pathname !== "/"; dir = new URL("../", dir)) {
    if (existsSync(new URL("spec/cases/", dir))) {
      return dir;
    }
  }
  throw new Error("spec/cases/ not found above the test file");
}

/** A running replay server. Closing its stdin stops it. */
export class Replay {
  readonly url: string;
  private readonly process: ChildProcess;

  private constructor(process: ChildProcess, port: string) {
    this.process = process;
    this.url = `http://127.0.0.1:${port}`;
  }

  static async start(): Promise<Replay> {
    const script = new URL("tools/replay/server.py", repoRoot()).pathname;
    const child = spawn("python3", ["-I", script], { stdio: ["pipe", "pipe", "inherit"] });
    for await (const line of createInterface({ input: child.stdout })) {
      return new Replay(child, line.replace("LISTENING ", ""));
    }
    throw new Error("the replay server did not start");
  }

  stop(): void {
    this.process.stdin?.end();
  }
}
