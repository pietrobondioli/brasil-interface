// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON request per stdin line,
// one JSON response per stdout line. The logic is in respond.ts, covered by test/conformance.test.ts.
// Lines end at LF only: readline also ends a line at U+2028, which a request may carry (C-NORM-2 cases).
import process from "node:process";
import { respond } from "./respond.js";

process.stdin.setEncoding("utf8");
let rest = "";
for await (const chunk of process.stdin) {
  const lines = `${rest}${chunk}`.split("\n");
  rest = lines.pop() ?? "";
  for (const line of lines) {
    if (line.trim() !== "") {
      process.stdout.write(`${JSON.stringify(await respond(line))}\n`);
    }
  }
}
if (rest.trim() !== "") {
  process.stdout.write(`${JSON.stringify(await respond(rest))}\n`);
}
