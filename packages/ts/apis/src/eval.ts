// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON request per stdin line,
// one JSON response per stdout line. The logic is in respond.ts, covered by test/conformance.test.ts.
import { createInterface } from "node:readline";
import process from "node:process";
import { respond } from "./respond.js";

for await (const line of createInterface({
  input: process.stdin,
  crlfDelay: Number.POSITIVE_INFINITY,
})) {
  if (line.trim() !== "") {
    process.stdout.write(`${JSON.stringify(await respond(line))}\n`);
  }
}
