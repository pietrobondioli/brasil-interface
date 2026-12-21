import { defineConfig } from "vitest/config";

// 100% lines, branches, functions and statements on both packages' src/, generated dispatch included (the
// conformance test drives every row). eval.ts is the stdin/stdout loop only; the shared runner covers it.
export default defineConfig({
  test: {
    coverage: {
      enabled: true,
      provider: "v8",
      include: ["src/**", "apis/src/**"],
      exclude: ["src/eval.ts", "apis/src/eval.ts"],
      thresholds: { 100: true },
    },
  },
});
