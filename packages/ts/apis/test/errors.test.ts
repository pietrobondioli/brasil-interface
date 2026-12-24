import { describe, expect, it } from "vitest";
import { BrasilInterfaceApiError } from "../src/errors.js";

describe("BrasilInterfaceApiError", () => {
  it("keeps the cause it is given, and names its class", () => {
    const cause = new Error("ECONNRESET");
    const error = new BrasilInterfaceApiError("network", "svc.fn", "svc.fn: the request failed", {
      cause,
    });
    expect(error.cause).toBe(cause);
    expect(error.name).toBe("BrasilInterfaceApiError");
  });
});
