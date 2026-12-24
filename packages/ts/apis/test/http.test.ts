import { describe, expect, it, vi } from "vitest";
import { clientOf, numbersAsText, retryAfterOf } from "../src/http.js";
import { NUMBER_KEY } from "../src/reply.js";

/** The error of a call that must throw. */
function thrown(call: () => unknown): unknown {
  try {
    call();
  } catch (e) {
    return e;
  }
  throw new Error("expected a throw");
}

describe("client options (C-OPT-1, C-OPT-2, C-NET-2)", () => {
  const base = "https://api.example.test/v1";

  it.each([
    ["a string", "x"],
    ["a number", 5],
    ["an array", []],
    ["a boolean", true],
  ])("refuses options that are %s as invalid_argument (C-OPT-1)", (_, options) => {
    expect(thrown(() => clientOf("svc.fn", base, options as never))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-1",
      field: "options",
      message: "svc.fn: options must be an object",
    });
  });

  it("takes no options and null as the defaults", () => {
    expect(clientOf("svc.fn", `${base}/`, null)).toEqual({
      fn: "svc.fn",
      baseUrl: base,
      timeout: 10_000,
      userAgent: "brasil-interface/0.1.0",
    });
  });

  it("refuses a baseUrl that is not a string (C-OPT-2)", () => {
    expect(thrown(() => clientOf("svc.fn", base, { baseUrl: 5 as never }))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-2",
      field: "baseUrl",
      message: "svc.fn: baseUrl must be a string",
    });
  });

  it("refuses a userAgent that is not a string (C-OPT-2)", () => {
    expect(thrown(() => clientOf("svc.fn", base, { userAgent: 5 as never }))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-2",
      field: "userAgent",
      message: "svc.fn: userAgent must be a string",
    });
  });

  it("refuses a timeout that is not a number of milliseconds (C-OPT-2)", () => {
    expect(thrown(() => clientOf("svc.fn", base, { timeout: "10" as never }))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-2",
      field: "timeout",
      message: "svc.fn: timeout must be a number of milliseconds",
    });
  });

  it.each([0, -1, 1.5, Number.NaN])(
    "refuses the timeout %s, which is not a whole number above 0 (C-NET-2)",
    (timeout) => {
      expect(thrown(() => clientOf("svc.fn", base, { timeout }))).toMatchObject({
        kind: "invalid_argument",
        rule: "C-NET-2",
        field: "timeout",
        message: "svc.fn: timeout must be a whole number of milliseconds above 0",
      });
    },
  );

  it.each([
    "ftp://api.example.test",
    "api.example.test",
    "https://",
    "https://api.example.test:0",
    "https://api.example.test:65536",
    "https://api.example.test:08080",
  ])("refuses the baseUrl %o (C-NET-2)", (baseUrl) => {
    expect(thrown(() => clientOf("svc.fn", base, { baseUrl }))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-NET-2",
      field: "baseUrl",
      message: "svc.fn: baseUrl must be an absolute http or https URL",
    });
  });

  it("takes the port 65535 and drops the final slash of the baseUrl", () => {
    expect(clientOf("svc.fn", base, { baseUrl: "http://h.example.test:65535/" }).baseUrl).toBe(
      "http://h.example.test:65535",
    );
  });

  it.each(["", " ", "agent\nnext: header", "caf\u00e9"])(
    "refuses the userAgent %o, which is not printable ASCII (C-NET-2)",
    (userAgent) => {
      expect(thrown(() => clientOf("svc.fn", base, { userAgent }))).toMatchObject({
        kind: "invalid_argument",
        rule: "C-NET-2",
        field: "userAgent",
        message: "svc.fn: userAgent must be printable ASCII",
      });
    },
  );
});

describe("Retry-After boundary (C-NET-3, DEC-343)", () => {
  it("keeps a date exactly 2 147 483 647 seconds away", () => {
    vi.useFakeTimers({ now: 0 });
    try {
      expect(retryAfterOf("Tue, 19 Jan 2038 03:14:07 GMT")).toBe(2_147_483_647);
      expect(retryAfterOf("Tue, 19 Jan 2038 03:14:08 GMT")).toBeNull();
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("dot segments of the base URL (C-NET-2, DEC-348)", () => {
  it.each([
    "https://h.example.test/.well-known",
    "https://h.example.test/a.",
    "https://h.example.test/x..y",
  ])("takes the path %s, whose segment is not a dot segment", (baseUrl) => {
    expect(() => clientOf("svc.fn", "https://d.example.test", { baseUrl })).not.toThrow();
  });
});

describe("numbers in a body keep their text (brasilApi.R18)", () => {
  it.each([
    ["[1e5, 2E-3]", `[{"${NUMBER_KEY}":"1e5"}, {"${NUMBER_KEY}":"2E-3"}]`],
    ["[1e55]", `[{"${NUMBER_KEY}":"1e55"}]`],
    ["[1e+5]", `[{"${NUMBER_KEY}":"1e+5"}]`],
    ['["1e5", -0.10]', `["1e5", {"${NUMBER_KEY}":"-0.10"}]`],
  ])("writes %s with each number as its text", (text, wrapped) => {
    expect(numbersAsText(text)).toBe(wrapped);
  });
});

describe("HTTP dates name each month (C-NET-3)", () => {
  const months = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
  ];

  it.each(months.map((month, index) => [month, index + 1]))(
    "reads %s as month %i",
    (month, number) => {
      const now = Date.parse("2026-01-01T00:00:00Z");
      vi.useFakeTimers({ now });
      try {
        const mm = String(number).padStart(2, "0");
        const when = Date.parse(`2026-${mm}-15T00:00:00Z`);
        expect(retryAfterOf(`Thu, 15 ${month} 2026 00:00:00 GMT`)).toBe((when - now) / 1000);
      } finally {
        vi.useRealTimers();
      }
    },
  );
});
