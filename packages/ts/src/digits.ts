/** ASCII digits, and the 36 symbols of an alphanumeric CNPJ position. */
export const DIGITS = "0123456789";
export const ALNUM_UPPER = `${DIGITS}ABCDEFGHIJKLMNOPQRSTUVWXYZ`;

/** Character value: its code minus 48, so `0`-`9` give 0-9 and `A`-`Z` give 17-42 (CNPJ R4). */
export function valueAt(s: string, i: number): number {
  return s.charCodeAt(i) - 48;
}

/** Sum of character values times weights, left to right. */
export function weightedSum(chars: string, weights: readonly number[]): number {
  return weights.reduce((sum, w, i) => sum + valueAt(chars, i) * w, 0);
}

/** Mod-11 check digit (CPF R3, CNPJ R5, PIS R4): 0 for remainder 0 or 1, else 11 minus it. */
export function mod11(sum: number): number {
  const r = sum % 11;
  return r < 2 ? 0 : 11 - r;
}

export function allSame(s: string): boolean {
  return new Set(s).size === 1;
}

const RANGE = 0x1_00_00_00_00;

/** Uniform random integer in [0, n), by rejection sampling (no modulo bias). */
export function randomIndex(n: number): number {
  const limit = RANGE - (RANGE % n);
  while (true) {
    const [x = 0] = crypto.getRandomValues(new Uint32Array(1));
    if (x < limit) {
      return x % n;
    }
  }
}

export function randomChars(n: number, alphabet: string): string {
  return Array.from({ length: n }, () => alphabet.charAt(randomIndex(alphabet.length))).join("");
}

/** Writes `chars` into `pattern`: each `d` takes the next character, other pattern characters stay. */
export function mask(pattern: string, chars: string): string {
  let next = 0;
  let out = "";
  for (const c of pattern) {
    if (c === "d") {
      out += chars.charAt(next);
      next += 1;
    } else {
      out += c;
    }
  }
  return out;
}
