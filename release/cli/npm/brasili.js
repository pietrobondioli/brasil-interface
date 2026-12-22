#!/usr/bin/env node
// Runs the brasili binary from the platform package npm installed next to this one (an optionalDependency).
"use strict";
const { spawnSync } = require("node:child_process");

const pkg = `@brasil-interface/brasili-${process.platform}-${process.arch}`;
const exe = process.platform === "win32" ? "brasili.exe" : "brasili";
let bin;
try {
  bin = require.resolve(`${pkg}/bin/${exe}`);
} catch {
  console.error(
    `brasili: ${pkg} is not installed. Either npm skipped optional dependencies (reinstall without --omit=optional)` +
      ` or there is no build for ${process.platform}-${process.arch}; then try: cargo install brasili`,
  );
  process.exit(1);
}
const run = spawnSync(bin, process.argv.slice(2), { stdio: "inherit" });
if (run.error) throw run.error;
if (run.signal) process.kill(process.pid, run.signal);
process.exitCode = run.status ?? 1;
