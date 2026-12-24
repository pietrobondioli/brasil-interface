import { describe, expect, it } from "vitest";
import { nbs } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("nbs", () => {
  it("accepts the codes of the table, with the dots, without them, and with spaces", () => {
    expect(nbs.isValid("1.0101.11.00")).toBe(true);
    expect(nbs.isValid("101011100")).toBe(true);
    expect(nbs.isValid(" 1 0101.11.00\n")).toBe(true);
    expect(nbs.isValid("1.0101..11.00")).toBe(true);
  });

  it("rejects a heading row, a code outside the table, a disputed code and a wrong shape", () => {
    expect(nbs.isValid("1.0101.2")).toBe(false);
    expect(nbs.isValid("1.0101.99.00")).toBe(false);
    expect(nbs.isValid("1.0402.11.10")).toBe(false);
    expect(nbs.isValid("1.0402.11.11")).toBe(false);
    expect(nbs.isValid("2.0101.11.00")).toBe(false);
    expect(nbs.isValid("1.0101.11")).toBe(false);
    expect(nbs.isValid("1-0101-11-00")).toBe(false);
    expect(nbs.isValid("１.0101.11.00")).toBe(false);
    expect(nbs.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string or is over 256 characters", () => {
    expect(nbs.isValid(null as unknown as string)).toBe(false);
    expect(nbs.isValid(`1.0101.11.00${" ".repeat(245)}`)).toBe(false);
  });

  it("returns the code and the title of a code", () => {
    expect(nbs.get("1.0101.11.00")).toEqual({
      code: "101011100",
      title: "Serviços de construção de edificações residenciais de um e dois pavimentos",
    });
    expect(nbs.get("1.2003.24.00")?.title).toBe(
      "Serviços de instalação de maquinários, equipamentos, instrumentos e aparelhos médico-hospitalares, óticos e de precisão",
    );
  });

  it("gives null for a heading row, a disputed code, a wrong shape and a value that is not a string", () => {
    expect(nbs.get("1.0101.2")).toBeNull();
    expect(nbs.get("1.0402.11.90")).toBeNull();
    expect(nbs.get("2.0101.11.00")).toBeNull();
    expect(nbs.get("")).toBeNull();
    expect(nbs.get(null as unknown as string)).toBeNull();
  });

  it("formats as N.NNNN.NN.NN and names R1 for a value of the wrong shape", () => {
    expect(nbs.format("101011100")).toBe("1.0101.11.00");
    expect(nbs.format(" 1.0101.11.00 ")).toBe("1.0101.11.00");
    expect(nbs.format("1.0402.11.10")).toBe("1.0402.11.10");
    expect(thrown(() => nbs.format("1.0101.11"))).toMatchObject({
      function: "nbs.format",
      kind: "invalid_input",
      rule: "nbs.R1",
    });
    expect(thrown(() => nbs.format("2.0101.11.00"))).toMatchObject({
      function: "nbs.format",
      kind: "invalid_input",
      rule: "nbs.R1",
    });
    expect(thrown(() => nbs.format(null as unknown as string))).toMatchObject({
      function: "nbs.format",
      kind: "invalid_input",
      rule: "nbs.R1",
    });
  });

  it("returns the nine-digit canonical form and does not check the table", () => {
    expect(nbs.parse("1.0101.11.00")).toBe("101011100");
    expect(nbs.parse("1.0402.11.10")).toBe("104021110");
    expect(thrown(() => nbs.parse("2.0101.11.00"))).toMatchObject({
      function: "nbs.parse",
      kind: "invalid_input",
      rule: "nbs.R1",
    });
  });

  it("refuses a letter before nine digits, or a tenth digit, as R1 (the whole value is the code)", () => {
    expect(thrown(() => nbs.parse("x123456789"))).toMatchObject({ rule: "nbs.R1" });
    expect(thrown(() => nbs.format("1234567890"))).toMatchObject({ rule: "nbs.R1" });
  });
});
