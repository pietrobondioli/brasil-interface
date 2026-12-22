import { describe, expect, it } from "vitest";
import { cno } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cno", () => {
  it("accepts 12 digits with the check digit right, after normalisation", () => {
    expect(cno.isValid("212345678916")).toBe(true);
    expect(cno.isValid("21.234.56789/16")).toBe(true);
    expect(cno.isValid(" 21 234 567 891 6 ")).toBe(true);
    expect(cno.isValid("110000000014")).toBe(true);
    expect(cno.isValid("100000000030")).toBe(true);
  });

  it("rejects a wrong check digit, a wrong length, another character or an empty string", () => {
    expect(cno.isValid("212345678917")).toBe(false);
    expect(cno.isValid("21234567891")).toBe(false);
    expect(cno.isValid("2123456789160")).toBe(false);
    expect(cno.isValid("2123456789A6")).toBe(false);
    expect(cno.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(cno.isValid(212_345_678_916 as unknown as string)).toBe(false);
    expect(cno.isValid(undefined as unknown as string)).toBe(false);
  });

  it("formats as XX.XXX.XXXXX/XX without checking the check digit", () => {
    expect(cno.format("212345678916")).toBe("21.234.56789/16");
    expect(cno.format("21 234 567 891 6")).toBe("21.234.56789/16");
    expect(cno.format("212345678917")).toBe("21.234.56789/17");
  });

  it("parses to the 12-digit canonical form without checking the check digit", () => {
    expect(cno.parse("21.234.56789/16")).toBe("212345678916");
    expect(cno.parse("212345678917")).toBe("212345678917");
  });

  it("names the rule each wrong shape breaks: length R1, any other character R2", () => {
    expect(thrown(() => cno.format("21234567891"))).toMatchObject({
      kind: "invalid_input",
      rule: "cno.R1",
    });
    expect(thrown(() => cno.format(""))).toMatchObject({ kind: "invalid_input", rule: "cno.R1" });
    expect(thrown(() => cno.format("2123456789A6"))).toMatchObject({
      kind: "invalid_input",
      rule: "cno.R2",
    });
    expect(thrown(() => cno.parse("2123456789160"))).toMatchObject({
      kind: "invalid_input",
      rule: "cno.R1",
    });
    expect(thrown(() => cno.parse("21.234.567.891"))).toMatchObject({
      kind: "invalid_input",
      rule: "cno.R1",
    });
  });

  it("gives invalid_input with rule cno.R1 for a value that is not a string", () => {
    expect(thrown(() => cno.format(212_345_678_916 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cno.R1",
    });
    expect(thrown(() => cno.parse(212_345_678_916 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cno.R1",
    });
  });
});
