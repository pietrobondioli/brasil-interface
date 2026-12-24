import { describe, expect, it } from "vitest";
import { date } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("date.convertToWords", () => {
  it("writes an existing ISO date in words and rejects the rest as invalid_input", () => {
    expect(date.convertToWords("2024-03-02")).toBe("dois de março de dois mil e vinte e quatro");
    expect(thrown(() => date.convertToWords("2024-04-31"))).toMatchObject({
      kind: "invalid_input",
    });
  });
});

describe("date, holidays that depend on the year and the scope (date.R5, R13, R17, R22)", () => {
  it.each([
    [2018, "2018-11-25"],
    [2022, "2022-11-27"],
    [2023, "2023-11-25"],
    [2024, "2024-12-01"],
  ])("moves SC's 25 November to the Sunday when it is a weekday, %s (date.R13)", (year, day) => {
    const scDays = date
      .getHolidays(year, { uf: "SC" })
      .filter((h) => h.scope === "SC")
      .map((h) => h.date);
    expect(scDays).toContain(day);
  });

  it("gives the national holidays the scope BR", () => {
    expect(date.getHolidays(2024).every((h) => h.scope === "BR")).toBe(true);
  });

  it("gives no holiday before its valid-from date (date.R5)", () => {
    function dates(year: number) {
      return date.getHolidays(year).map((h) => h.date);
    }
    expect(dates(2022)).not.toContain("2022-11-20");
    expect(dates(2024)).toContain("2024-11-20");
  });

  it("walks back to the first days of year 1 without a range error", () => {
    expect(date.addBusinessDays("0001-01-05", 10)).toBe("0001-01-19");
  });

  it.each([
    ["01", "janeiro"],
    ["02", "fevereiro"],
    ["03", "março"],
    ["04", "abril"],
    ["05", "maio"],
    ["06", "junho"],
    ["07", "julho"],
    ["08", "agosto"],
    ["09", "setembro"],
    ["10", "outubro"],
    ["11", "novembro"],
    ["12", "dezembro"],
  ])("writes month %s as %s (date.R22)", (mm, name) => {
    expect(date.convertToWords(`2024-${mm}-02`)).toBe(
      `dois de ${name} de dois mil e vinte e quatro`,
    );
  });
});

describe("date, the ISO form only (C-SIG-10, date.R2)", () => {
  it("refuses a signed or expanded year, which Date.parse reads as a day", () => {
    for (const value of ["+010000-01", "-000001-01", "+275760-09"]) {
      expect(thrown(() => date.addBusinessDays(value, 1))).toMatchObject({
        kind: "invalid_input",
        rule: "date.R2",
      });
      expect(date.isHoliday(value)).toBe(false);
    }
  });

  it("refuses an object with no prototype as a value, not a throw", () => {
    expect(date.isHoliday(Object.create(null) as never)).toBe(false);
    expect(thrown(() => date.addBusinessDays(Object.create(null) as never, 1))).toMatchObject({
      kind: "invalid_input",
      rule: "date.R2",
    });
  });
});
