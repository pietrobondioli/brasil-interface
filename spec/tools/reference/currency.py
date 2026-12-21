"""Reference evaluator for currency.format and currency.convertToWords (domains/currency/rules.pt-br.md)."""
import re

from norm import CAP, Err, trim

UNITS = ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove",
         "dez", "onze", "doze", "treze", None, "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]
TENS = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]
HUNDREDS = ["", "", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos",
            "oitocentos", "novecentos"]
LIMIT = 10**12  # R16: the integer part stays below this
SHAPE = re.compile(r"[0-9]+(\.[0-9]{1,2})?")  # R1, R2, R14: no sign, at most two decimals


def below100(n, fourteen):
    if n < 20:
        return fourteen if n == 14 else UNITS[n]
    t, u = divmod(n, 10)
    return TENS[t] if u == 0 else f"{TENS[t]} e {below100(u, fourteen)}"


def below1000(n, fourteen):
    if n == 100:
        return "cem"
    if n < 100:
        return below100(n, fourteen)
    h, r = divmod(n, 100)
    head = "cento" if h == 1 else HUNDREDS[h]
    return head if r == 0 else f"{head} e {below100(r, fourteen)}"


def class_words(idx, v, fourteen):
    if idx == 0:
        return below1000(v, fourteen)
    if idx == 1:
        return "mil" if v == 1 else f"{below1000(v, fourteen)} mil"
    if idx == 2:
        return "um milhão" if v == 1 else f"{below1000(v, fourteen)} milhões"
    return "um bilhão" if v == 1 else f"{below1000(v, fourteen)} bilhões"


def int_words(n, fourteen):
    classes = [(3, n // 10**9 % 1000), (2, n // 10**6 % 1000), (1, n // 1000 % 1000), (0, n % 1000)]
    nz = [(i, v) for i, v in classes if v]
    out = []
    for k, (idx, v) in enumerate(nz):
        if k:
            last = k == len(nz) - 1
            out.append(" e " if last and (v < 100 or v % 100 == 0) else " ")
        out.append(class_words(idx, v, fourteen))
    s = "".join(out)
    return s + " de" if nz[-1][0] in (2, 3) else s  # exact millions and billions: "de reais"


def amount(value):
    """(integer part, centavos) of a decimal string, or Err(invalid_input)."""
    if not isinstance(value, str) or len(value) > CAP:
        raise Err("invalid_input")
    v = trim(value)
    if not SHAPE.fullmatch(v):
        raise Err("invalid_input")
    whole, _, frac = v.partition(".")
    return int(whole), int((frac + "00")[:2])


def convert_to_words(value, fourteen):
    i, c = amount(value)
    if i >= LIMIT:
        raise Err("out_of_range")
    if i == 0 and c == 0:
        return "zero reais"
    cents = f"{below100(c, fourteen)} {'centavo' if c == 1 else 'centavos'}" if c else ""
    if i == 0:
        return cents
    s = f"{int_words(i, fourteen)} {'real' if i == 1 else 'reais'}"
    return f"{s} e {cents}" if cents else s


def format_value(value):
    i, c = amount(value)
    return f"R$ {i:,}".replace(",", ".") + f",{c:02d}"


def answer(contract, case):
    op = case["fn"].split(".")[1]
    args, opts = case["args"], case.get("options") or {}
    try:
        if op == "convertToWords":
            return {"returns": convert_to_words(args[0], opts.get("fourteen", "quatorze"))}
        if op == "format":
            return {"returns": format_value(args[0])}
    except Err as e:
        return {"error": {"kind": e.kind}}
    return None
