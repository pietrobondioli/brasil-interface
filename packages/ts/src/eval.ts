// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON request per stdin line,
// one JSON response per stdout line. The logic is in respond.ts, covered by test/conformance.test.ts.
// Lines end at "\n" only: readline also ends them at U+2028 and U+2029, which a value may contain.
import process from "node:process";
import { respond } from "./respond.js";

function answer(line: string): void {
  if (line.trim() !== "") {
    process.stdout.write(`${JSON.stringify(respond(line))}\n`);
  }
}

process.stdin.setEncoding("utf8");
let pending = "";
for await (const chunk of process.stdin) {
  const lines = (pending + chunk).split("\n");
  pending = lines.pop() ?? "";
  for (const line of lines) {
    answer(line);
  }
}
answer(pending);
