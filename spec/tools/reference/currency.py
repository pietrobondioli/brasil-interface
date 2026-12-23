"""Reference evaluator for currency.format, convertToWords and parse (domains/currency/rules.pt-br.md)."""

import re
from typing import Any

from norm import CAP, RefError, trim

# Index 14 is never read: below100 takes the `fourteen` option for 14, so the empty string is a placeholder.
UNITS = [
    "",
    "um",
    "dois",
    "três",
    "quatro",
    "cinco",
    "seis",
    "sete",
    "oito",
    "nove",
    "dez",
    "onze",
    "doze",
    "treze",
    "",
    "quinze",
    "dezesseis",
    "dezessete",
    "dezoito",
    "dezenove",
]
TENS = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]
HUNDREDS = [
    "",
    "",
    "duzentos",
    "trezentos",
    "quatrocentos",
    "quinhentos",
    "seiscentos",
    "setecentos",
    "oitocentos",
    "novecentos",
]
LIMIT = 10**12  # R16: the integer part stays below this
SHAPE = re.compile(r"[0-9]+(\.[0-9]{1,2})?")  # R1, R2, R14: no sign, at most two decimals
TEENS_END = 20  # below this, UNITS has the word
FOURTEEN = 14
HUNDRED = 100
CLASS_SIZE = 1000
ONE_MILLION_INDEX = 2  # class index: 0 units, 1 thousands, 2 millions, 3 billions
BILLION_INDEX = 3


def below100(n: int, fourteen: str) -> str:
    """Words for 0 to 99; 14 takes the option's spelling."""
    if n < TEENS_END:
        return fourteen if n == FOURTEEN else UNITS[n]
    t, u = divmod(n, 10)
    return TENS[t] if u == 0 else f"{TENS[t]} e {below100(u, fourteen)}"


def below1000(n: int, fourteen: str) -> str:
    """Words for 0 to 999."""
    if n == HUNDRED:
        return "cem"
    if n < HUNDRED:
        return below100(n, fourteen)
    h, r = divmod(n, HUNDRED)
    head = "cento" if h == 1 else HUNDREDS[h]
    return head if r == 0 else f"{head} e {below100(r, fourteen)}"


def class_words(idx: int, v: int, fourteen: str) -> str:
    """Words for one three-digit class of the integer part, with its scale word."""
    if idx == 0:
        return below1000(v, fourteen)
    if idx == 1:
        return "mil" if v == 1 else f"{below1000(v, fourteen)} mil"
    if idx == ONE_MILLION_INDEX:
        return "um milhão" if v == 1 else f"{below1000(v, fourteen)} milhões"
    return "um bilhão" if v == 1 else f"{below1000(v, fourteen)} bilhões"


def int_words(n: int, fourteen: str) -> str:
    """Words for a positive integer below LIMIT."""
    classes = [
        (BILLION_INDEX, n // 10**9 % CLASS_SIZE),
        (ONE_MILLION_INDEX, n // 10**6 % CLASS_SIZE),
        (1, n // 1000 % CLASS_SIZE),
        (0, n % CLASS_SIZE),
    ]
    nz = [(i, v) for i, v in classes if v]
    out: list[str] = []
    for k, (idx, v) in enumerate(nz):
        if k:
            last = k == len(nz) - 1
            out.append(" e " if last and (v < HUNDRED or v % HUNDRED == 0) else " ")
        out.append(class_words(idx, v, fourteen))
    s = "".join(out)
    return (
        s + " de" if nz[-1][0] in (ONE_MILLION_INDEX, BILLION_INDEX) else s
    )  # exact millions and billions: "de reais"


def amount(value: object) -> tuple[int, int]:
    """(integer part, centavos) of a decimal string, or RefError(invalid_input)."""
    if not isinstance(value, str) or len(value) > CAP:
        raise RefError(kind="invalid_input")
    v = trim(value)
    if not SHAPE.fullmatch(v):
        raise RefError(kind="invalid_input")
    whole, _, frac = v.partition(".")
    return int(whole), int((frac + "00")[:2])


def convert_to_words(value: object, fourteen: str) -> str:
    """currency.convertToWords: the amount in Portuguese words."""
    i, c = amount(value)
    if i >= LIMIT:
        raise RefError(kind="out_of_range")
    if i == 0 and c == 0:
        return "zero reais"
    cents = f"{below100(c, fourteen)} {'centavo' if c == 1 else 'centavos'}" if c else ""
    if i == 0:
        return cents
    s = f"{int_words(i, fourteen)} {'real' if i == 1 else 'reais'}"
    return f"{s} e {cents}" if cents else s


def format_value(value: object) -> str:
    """currency.format: R$ with a dot for thousands and a comma before the centavos."""
    i, c = amount(value)
    return f"R$ {i:,}".replace(",", ".") + f",{c:02d}"


DISPLAY = re.compile(r"(?:R\$ )?(?:[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),[0-9]{2}")


def parse_value(value: object) -> str:
    """currency.parse: the decimal string of a display amount, or RefError(invalid_input) (R20 to R23)."""
    if not isinstance(value, str) or len(value) > CAP:
        raise RefError(kind="invalid_input")
    v = trim(value)
    if DISPLAY.fullmatch(v) is None:
        raise RefError(kind="invalid_input")
    whole, _, cents = v.removeprefix("R$ ").rpartition(",")
    return f"{whole.replace('.', '').lstrip('0') or '0'}.{cents}"


def answer(case: dict[str, Any]) -> dict[str, object] | None:
    """Answer one currency case with `returns`, or with the error kind it raises."""
    op = case["fn"].split(".")[1]
    args = case["args"]
    opts: dict[str, Any] = case.get("options") or {}
    try:
        if op == "convertToWords":
            return {"returns": convert_to_words(args[0], opts.get("fourteen", "quatorze"))}
        if op == "format":
            return {"returns": format_value(args[0])}
        if op == "parse":
            return {"returns": parse_value(args[0])}
    except RefError as e:
        return {"error": {"kind": e.kind}}
    return None
