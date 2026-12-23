import { BrasilInterfaceError } from "../errors.js";
import { mask } from "../digits.js";
import { bounded, canonicalOrThrow, type Shape } from "../normalise.js";

const MASK = "dddddd.d.ddddddd-dd";

// The 16 digits (R1). Letters and non-ASCII digits are R1, a separator in the wrong place is R2 (DEC-292).
const SHAPE: Shape = {
  separators: "",
  upper: false,
  pattern: /^[0-9]{16}$/u,
  rule: "certidao.R1",
  steps: {
    symbol: "certidao.R2",
    alphabet: "certidao.R1",
    length: "certidao.R1",
    chars: /[0-9]/u,
    size: 16,
  },
};

/** The value as the 16 digits, when it is exactly the masked form (DEC-292). Otherwise the value itself. */
function unmask(value: unknown): unknown {
  const text = bounded(value);
  if (text === undefined) {
    return value;
  }
  const chars = [...text];
  if (
    chars.length !== MASK.length ||
    !chars.every((c, i) => MASK.charAt(i) === "d" || c === MASK.charAt(i))
  ) {
    return value;
  }
  return chars.filter((_, i) => MASK.charAt(i) === "d").join("");
}

/** The 16 digits of a CNM, with the book (R3) checked. Throws `invalid_input` for a wrong shape or book. */
function cnm(fn: string, value: unknown): string {
  const s = canonicalOrThrow(fn, unmask(value), SHAPE);
  if (s.charAt(6) !== "2" && s.charAt(6) !== "3") {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: the book is not 2 or 3`, {
      rule: "certidao.R3",
    });
  }
  return s;
}

/** The check digits of the 14-digit number N: 98 − ((N × 100) mod 97), as two digits (R4). */
function checkDigits(n14: string): string {
  let r = 0;
  for (const c of n14) {
    r = (r * 10 + (c.charCodeAt(0) - 48)) % 97;
  }
  return String(98 - ((r * 3) % 97)).padStart(2, "0");
}

/** The four fields of a CNM (R8). */
export interface CertidaoInfo {
  cns: string;
  book: string;
  number: string;
  checkDigits: string;
}

/**
 * Formats as `CCCCCC.L.NNNNNNN-DD`. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong
 * shape or book. Does not check the check digits.
 */
export function format(value: string): string {
  return mask(MASK, cnm("certidao.format", value));
}

/**
 * Returns the 16 digits without the mask. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the
 * wrong shape or book. Does not check the check digits.
 */
export function parse(value: string): string {
  return cnm("certidao.parse", value);
}

/**
 * The four fields of a valid CNM. Throws `invalid_input` for a wrong shape (R1-R3) and `invalid_check_digit` when DD
 * is not the value R4 gives (C-SIG-6).
 */
export function getInfo(value: string): CertidaoInfo {
  const s = cnm("certidao.getInfo", value);
  if (checkDigits(s.slice(0, 14)) !== s.slice(14)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "certidao.getInfo",
      "certidao.getInfo: wrong check digits",
      {
        rule: "certidao.R4",
      },
    );
  }
  return {
    cns: s.slice(0, 6),
    book: s.charAt(6),
    number: s.slice(7, 14),
    checkDigits: s.slice(14),
  };
}
