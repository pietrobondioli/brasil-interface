import { describe, expect, it } from "vitest";
import { cei } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cei", () => {
  it("accepts 12 digits with the check digit right, after normalisation", () => {
    expect(cei.isValid("212345678916")).toBe(true);
    expect(cei.isValid("21.234.56789/16")).toBe(true);
    expect(cei.isValid(" 21 234 567 891 6 ")).toBe(true);
    expect(cei.isValid("110000000014")).toBe(true);
    expect(cei.isValid("100000000030")).toBe(true);
  });

  it("rejects a wrong check digit, a wrong length, another character or an empty string", () => {
    expect(cei.isValid("212345678917")).toBe(false);
    expect(cei.isValid("21234567891")).toBe(false);
    expect(cei.isValid("2123456789160")).toBe(false);
    expect(cei.isValid("2123456789A6")).toBe(false);
    expect(cei.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(cei.isValid(212_345_678_916 as unknown as string)).toBe(false);
    expect(cei.isValid(undefined as unknown as string)).toBe(false);
  });

  it("formats as XX.XXX.XXXXX/XX without checking the check digit", () => {
    expect(cei.format("212345678916")).toBe("21.234.56789/16");
    expect(cei.format("21 234 567 891 6")).toBe("21.234.56789/16");
    expect(cei.format("212345678917")).toBe("21.234.56789/17");
  });

  it("parses to the 12-digit canonical form without checking the check digit", () => {
    expect(cei.parse("21.234.56789/16")).toBe("212345678916");
    expect(cei.parse("212345678917")).toBe("212345678917");
  });

  it("names the rule each wrong shape breaks: length R1, any other character R2", () => {
    expect(thrown(() => cei.format("21234567891"))).toMatchObject({
      kind: "invalid_input",
      rule: "cei.R1",
    });
    expect(thrown(() => cei.format(""))).toMatchObject({ kind: "invalid_input", rule: "cei.R1" });
    expect(thrown(() => cei.format("2123456789A6"))).toMatchObject({
      kind: "invalid_input",
      rule: "cei.R2",
    });
    expect(thrown(() => cei.parse("2123456789160"))).toMatchObject({
      kind: "invalid_input",
      rule: "cei.R1",
    });
    expect(thrown(() => cei.parse("21.234.567.891"))).toMatchObject({
      kind: "invalid_input",
      rule: "cei.R1",
    });
  });

  it("gives invalid_input with rule cei.R1 for a value that is not a string", () => {
    expect(thrown(() => cei.format(212_345_678_916 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cei.R1",
    });
    expect(thrown(() => cei.parse(212_345_678_916 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cei.R1",
    });
  });
});
