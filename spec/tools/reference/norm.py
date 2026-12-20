"""Conventions shared by the reference evaluators (spec/conventions/conventions.md §5)."""

# C-NORM-2: Unicode White_Space, exactly.
WHITE = "".join(map(chr, [*range(0x09, 0x0E), 0x20, 0x85, 0xA0, 0x1680, *range(0x2000, 0x200B),
                          0x2028, 0x2029, 0x202F, 0x205F, 0x3000]))
UFS = frozenset("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
DIGITS = "0123456789"
CAP = 256  # C-NORM-8
# C-NORM-10: the only accents that fold, each to its ASCII base letter.
_FOLD = {**{c: "a" for c in "áàâãä"}, "ç": "c", **{c: "e" for c in "éê"}, "í": "i",
         **{c: "o" for c in "óôõ"}, **{c: "u" for c in "úü"}}
FOLD = {**_FOLD, **{k.upper(): v.upper() for k, v in _FOLD.items()}}


class Err(Exception):
    """A C-ERR-1 error kind raised by a reference evaluator."""

    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


def trim(s):
    return s.strip(WHITE)


def is_digits(s):
    """C-NORM-4: ASCII 0-9 only, never str.isdigit."""
    return bool(s) and all(c in DIGITS for c in s)


def uf(raw):
    """C-NORM-9: the canonical UF, or Err(invalid_argument)."""
    if not isinstance(raw, str):
        raise Err("invalid_argument")
    u = trim(raw)
    if len(u) != 2 or not all("a" <= c <= "z" or "A" <= c <= "Z" for c in u) or u.upper() not in UFS:
        raise Err("invalid_argument")
    return u.upper()


def fold(s):
    """C-NORM-10 accents and simple case folding, lower case out."""
    s = "".join(FOLD.get(c, c) for c in s)
    return "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in s)  # ASCII only, no locale


def collapse(s):
    """Trim, then each run of C-NORM-2 space characters becomes one U+0020."""
    out, space = [], False
    for c in trim(s):
        if c in WHITE:
            space = True
            continue
        if space:
            out.append(" ")
            space = False
        out.append(c)
    return "".join(out)
