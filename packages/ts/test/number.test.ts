import { describe, expect, it } from "vitest";
import type { BrasilInterfaceError } from "../src/errors.js";
import { convertToWords } from "../src/domains/number.js";

/** The error of a call that must throw. */
function thrown(call: () => unknown): BrasilInterfaceError {
  try {
    call();
  } catch (error) {
    return error as BrasilInterfaceError;
  }
  throw new Error("expected a throw");
}

describe("number words, masculine (number.R5, R6)", () => {
  it.each([
    ["1", "um"],
    ["2", "dois"],
    ["3", "três"],
    ["4", "quatro"],
    ["5", "cinco"],
    ["6", "seis"],
    ["7", "sete"],
    ["8", "oito"],
    ["9", "nove"],
    ["10", "dez"],
    ["11", "onze"],
    ["12", "doze"],
    ["13", "treze"],
    ["14", "quatorze"],
    ["15", "quinze"],
    ["16", "dezesseis"],
    ["17", "dezessete"],
    ["18", "dezoito"],
    ["19", "dezenove"],
    ["20", "vinte"],
    ["30", "trinta"],
    ["40", "quarenta"],
    ["50", "cinquenta"],
    ["60", "sessenta"],
    ["70", "setenta"],
    ["80", "oitenta"],
    ["90", "noventa"],
    ["100", "cem"],
    ["200", "duzentos"],
    ["300", "trezentos"],
    ["400", "quatrocentos"],
    ["500", "quinhentos"],
    ["600", "seiscentos"],
    ["700", "setecentos"],
    ["800", "oitocentos"],
    ["900", "novecentos"],
    ["1000", "mil"],
    ["1205", "mil duzentos e cinco"],
    ["2000000", "dois milhões"],
    ["1000000000", "um bilhão"],
  ])("writes %s as %s", (digits, words) => {
    expect(convertToWords(digits)).toBe(words);
  });
});

describe("number words, feminine (number.R8)", () => {
  it.each([
    ["1", "uma"],
    ["2", "duas"],
    ["12", "doze"],
    ["21", "vinte e uma"],
    ["101", "cento e uma"],
    ["102", "cento e duas"],
    ["200", "duzentas"],
    ["300", "trezentas"],
    ["400", "quatrocentas"],
    ["500", "quinhentas"],
    ["600", "seiscentas"],
    ["700", "setecentas"],
    ["800", "oitocentas"],
    ["900", "novecentas"],
    ["1000", "mil"],
    ["2000", "duas mil"],
    ["2000000", "dois milhões"],
  ])("writes %s as %s", (digits, words) => {
    expect(convertToWords(digits, { gender: "feminine" })).toBe(words);
  });

  it("keeps 14 as quatorze, and gives catorze when asked (number.R9)", () => {
    expect(convertToWords("14", { gender: "feminine" })).toBe("quatorze");
    expect(convertToWords("14", { fourteen: "catorze" })).toBe("catorze");
    expect(convertToWords("114", { fourteen: "catorze" })).toBe("cento e catorze");
  });
});

describe("options of convertToWords (C-OPT-1, C-OPT-2)", () => {
  it.each([
    ["gender", "neutro", "gender must be masculine or feminine"],
    ["fourteen", "quinze", "fourteen must be quatorze or catorze"],
  ])("refuses %s %o as invalid_argument, naming it", (name, value, message) => {
    expect(thrown(() => convertToWords("1", { [name]: value } as never))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-2",
      field: name,
      message: `number.convertToWords: ${message}`,
    });
  });

  it("refuses an option that is not declared (C-OPT-1)", () => {
    expect(thrown(() => convertToWords("1", { extra: true } as never))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-1",
      field: "extra",
    });
  });
});

describe("the value of convertToWords (number.R1, R2, R10)", () => {
  it.each([
    ["an empty text", ""],
    ["blanks only", "   "],
    ["a sign", "-5"],
    ["a decimal point", "5.0"],
    ["a thousands separator", "1,000"],
  ])("refuses %s as invalid_input, number.R1", (_, value) => {
    expect(thrown(() => convertToWords(value))).toMatchObject({
      kind: "invalid_input",
      rule: "number.R1",
      message: "number.convertToWords: value is not digits",
    });
  });

  it("refuses a number that is not text as invalid_input, number.R1", () => {
    expect(thrown(() => convertToWords(5 as never))).toMatchObject({
      kind: "invalid_input",
      rule: "number.R1",
    });
  });

  it("refuses a text of 257 characters as invalid_input, number.R2, before the digits are read", () => {
    expect(thrown(() => convertToWords("1".repeat(257)))).toMatchObject({
      kind: "invalid_input",
      rule: "number.R2",
      message: "number.convertToWords: value is not digits",
    });
  });

  it("refuses ten to the twelfth as out_of_range, number.R10", () => {
    expect(thrown(() => convertToWords("1000000000000"))).toMatchObject({
      kind: "out_of_range",
      rule: "number.R10",
    });
    expect(convertToWords("999999999999")).toBe(
      "novecentos e noventa e nove bilhões novecentos e noventa e nove milhões novecentos e noventa e nove mil novecentos e noventa e nove",
    );
  });

  it("reads leading zeros as the same number (number.R1)", () => {
    expect(convertToWords("0120")).toBe("cento e vinte");
    expect(convertToWords(" 0 ")).toBe("zero");
  });
});
