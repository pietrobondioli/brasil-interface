"""Random calls to the pilot domains for the fuzzer: mostly valid values, with one mutation half of the time.

A draw only has to reach interesting inputs. The oracle decides what each one should answer.
"""

import json
import random
from collections.abc import Callable
from pathlib import Path

from tools.conformance.evalproc import JSON

type Draw = Callable[[random.Random], tuple[str, list[JSON], dict[str, JSON]]]

ROOT = Path(__file__).resolve().parents[2]
DIGITS = "0123456789"
UFS = [
    "AC",
    "AL",
    "AP",
    "AM",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MT",
    "MS",
    "MG",
    "PA",
    "PB",
    "PR",
    "PE",
    "PI",
    "RJ",
    "RN",
    "RS",
    "RO",
    "RR",
    "SC",
    "SP",
    "SE",
    "TO",
]
BAD_UFS = ["XX", "", "S", "SPX", "S P", "\uff33\uff30", "sp ", " Sp", "\u017fp", "\ufeffSP"]
ODD = [
    " ",
    ".",
    "-",
    "/",
    "\xa0",
    "\u3000",
    "\ufeff",
    "\x1c",
    "A",
    "p",
    "P",
    "\u00e9",
    "\u0301",
    "\uff10",
    "\u0663",
    "\U0001f600",
]
PLAIN = str.maketrans("ÁÀÂÃÉÊÍÓÔÕÚÜÇáàâãéêíóôõúüç", "AAAAEEIOOOUUCaaaaeeiooouuc")
ROWS: list[list[str]] = json.loads((ROOT / "spec/data/municipalities.json").read_text())["rows"]
LIMIT = 10  # a draw below this many out of 100 takes the rare path
LAST_DIGIT = 9


def digits(rng: random.Random, n: int) -> str:
    """Return n random digits."""
    return "".join(rng.choice(DIGITS) for _ in range(n))


def text(rng: random.Random, low: int, high: int) -> str:
    """Return low to high random printable ASCII characters."""
    return "".join(chr(rng.randint(0x20, 0x7E)) for _ in range(rng.randint(low, high)))


def mutate(rng: random.Random, value: str) -> str:
    """Return the value as is half of the time, else with one random edit."""
    at = rng.randrange(len(value) + 1)
    return rng.choice(
        [
            *[value] * 6,
            value[:at] + rng.choice(DIGITS) + value[at + 1 :],
            value[:at] + rng.choice(ODD) + value[at + 1 :],
            value[:at] + rng.choice(ODD) + value[at:],
            value[:at] + value[at + 1 :],
            rng.choice(ODD) + value + rng.choice(ODD),
            value + " " * rng.choice([1, 200, 256, 512]),
        ]
    )


def uf(rng: random.Random, usual: str) -> str:
    """Return the usual UF most of the time, else any other, a bad one included."""
    return usual if rng.randrange(100) >= 2 * LIMIT else rng.choice([*UFS, *BAD_UFS])


def weighted(value: str, weights: list[int]) -> int:
    """Return the sum of digit times weight, read from the right with the weights repeated."""
    return sum(int(c) * weights[i % len(weights)] for i, c in enumerate(reversed(value)))


def mod10(value: str) -> str:
    """Return the mod-10 check digit with weights 2 and 1 from the right (boleto.R5, R9)."""
    total = sum(sum(map(int, str(int(c) * (2 - i % 2)))) for i, c in enumerate(reversed(value)))
    return str(-total % 10)


def mod11(value: str) -> int:
    """Return 11 minus the remainder of the weights 2 to 9 from the right (boleto.R4, R9)."""
    return 11 - weighted(value, [2, 3, 4, 5, 6, 7, 8, 9]) % 11


def ie(rng: random.Random) -> tuple[str, list[JSON], dict[str, JSON]]:
    """Return a call with an SP registration, commercial or rural."""
    first = [10, 8, 7, 6, 5, 4, 3, 1]
    base = digits(rng, 8)
    value = base + str(weighted(base, first) % 11 % 10) + digits(rng, 2)
    if rng.randrange(2):
        value = "P" + value + digits(rng, 1)
    else:
        value += str(weighted(value, [2, 3, 4, 5, 6, 7, 8, 9, 10, 2, 3]) % 11 % 10)
    op = rng.choice(["isValid", "isValid", "format", "parse"])
    options: dict[str, JSON] = {"mode": rng.choice(["strict", "permissive"])} if op == "isValid" else {}
    return f"ie.{op}", [mutate(rng, value), uf(rng, "SP")], options


def municipality(rng: random.Random) -> tuple[str, list[JSON], dict[str, JSON]]:
    """Return a lookup by code, or by a name with its case, accents and spaces changed."""
    code, name, state = rng.choice(ROWS)
    if rng.randrange(2):
        return "municipality.getByCode", [mutate(rng, code)], {}
    name = rng.choice([name, name.upper(), name.lower(), name.translate(PLAIN), name.replace(" ", " \t ")])
    return "municipality.getCodeByName", [mutate(rng, name), uf(rng, state)], {}


def currency(rng: random.Random) -> tuple[str, list[JSON], dict[str, JSON]]:
    """Return an amount of any size, often with zero classes, up to a little over the limit."""
    whole = "".join(rng.choice(["000", "001", "014", "100", digits(rng, 3)]) for _ in range(rng.randint(1, 4)))
    whole = rng.choice([whole, whole.lstrip("0") or "0", digits(rng, rng.randint(1, 14))])
    value = whole + rng.choice(["", "", ".00", ".01", ".14", "." + digits(rng, 1), "." + digits(rng, 2)])
    if rng.randrange(3) == 0:
        return "currency.format", [mutate(rng, value)], {}
    options: dict[str, JSON] = {"fourteen": "catorze"} if rng.randrange(3) == 0 else {}
    return "currency.convertToWords", [mutate(rng, value)], options


def date(rng: random.Random) -> tuple[str, list[JSON], dict[str, JSON]]:
    """Return a day, near the present most of the time and not always a real one, or a year."""
    year = rng.randint(1990, 2060) if rng.randrange(100) >= LIMIT else rng.randint(1, 9999)
    options: dict[str, JSON] = {"uf": uf(rng, rng.choice(UFS))} if rng.randrange(3) else {}
    if rng.randrange(3) == 0:
        return "date.getHolidays", [year if rng.randrange(100) >= LIMIT else rng.choice([0, -1, 10000])], options
    day = f"{year:04d}-{rng.randint(1, 12):02d}-{rng.randint(1, 31):02d}"
    return "date.isHoliday", [day if rng.randrange(100) >= LIMIT else mutate(rng, day)], options


def crc16(data: str) -> str:
    """Return the CRC-16/CCITT-FALSE of the UTF-8 bytes, in upper-case hex (pixCode.R9)."""
    crc = 0xFFFF
    for byte in data.encode():
        crc ^= byte << 8
        for _ in range(8):
            crc = (crc << 1 ^ (0x1021 if crc & 0x8000 else 0)) & 0xFFFF
    return f"{crc:04X}"


def tlv(field: str, value: str) -> str:
    """Return one field of the payload: id, length, value (pixCode.R3)."""
    return f"{field}{len(value):02d}{value}"


def pix_payload(rng: random.Random) -> str:
    """Return a payload with random optional fields, and a right CRC most of the time."""
    pix = tlv("00", rng.choice(["br.gov.bcb.pix", "BR.GOV.BCB.PIX"]))
    pix += rng.choice([tlv("01", text(rng, 1, 40)), tlv("25", rng.choice(["", "https://"]) + "pix.example.com/x")])
    pix += rng.choice(["", tlv("02", text(rng, 1, 20))])
    fields = [
        tlv("00", "01"),
        rng.choice(["", tlv("01", "12")]),
        tlv("26", pix),
        rng.choice(["", "", tlv("27", tlv("00", "com.example"))]),
        tlv("52", "0000"),
        tlv("53", "986"),
        rng.choice(["", tlv("54", rng.choice(["0", "0.00", "10.5", "01.00", "1,00", "1234567890.12"]))]),
        tlv("58", "BR"),
        tlv("59", text(rng, 1, 26)),
        tlv("60", text(rng, 1, 16)),
        rng.choice(["", tlv("61", digits(rng, 8))]),
        tlv("62", tlv("05", rng.choice(["***", "", "RP-2019", text(rng, 1, 25)]))),
        rng.choice(["", "", tlv("80", tlv("00", "x"))]),
    ]
    if rng.randrange(100) < 2 * LIMIT:
        fields[rng.randrange(len(fields))] = rng.choice(["", tlv("59", "Two names")])
    body = mutate(rng, "".join(fields)) + "6304"
    return body + (crc16(body) if rng.randrange(100) >= LIMIT else rng.choice(["0000", crc16(body).lower()]))


def pix_code(rng: random.Random) -> tuple[str, list[JSON], dict[str, JSON]]:
    """Return a payload to read, or the fields of one to build."""
    if rng.randrange(2):
        return f"pixCode.{rng.choice(['isValid', 'getInfo'])}", [mutate(rng, pix_payload(rng))], {}
    fields: dict[str, JSON] = {
        "pixKey": rng.choice([digits(rng, 11), "a@b.com", text(rng, 0, 78)]),
        "merchantName": mutate(rng, text(rng, 1, 25)),
        "merchantCity": mutate(rng, text(rng, 1, 15)),
        "amount": rng.choice([None, "0", "1.5", "123.45", "01", ".5", "1234567890.12", "12345678901"]),
        "txid": rng.choice([None, "***", "ABC123", "", "a-b", "A" * 25, "A" * 26]),
        "description": rng.choice([None, "", text(rng, 1, 73)]),
    }
    return "pixCode.build", [fields], {}


def boleto(rng: random.Random) -> tuple[str, list[JSON], dict[str, JSON]]:
    """Return a barcode or a payment line of either kind, with right check digits before the mutation."""
    if rng.randrange(2):
        bank = rng.choice(["001", "341", "988", digits(rng, 3)])
        factor = rng.choice(["0000", "0999", "1000", "9999", digits(rng, 4)])
        head, tail = bank + rng.choice("90"), factor + digits(rng, 35)
        dac = mod11(head + tail)
        dac = 1 if dac > LAST_DIGIT else dac
        line = [head + tail[14:19], tail[19:29], tail[29:39]]
        value = head + str(dac) + tail
        if rng.randrange(2):
            value = "".join(f + mod10(f) for f in line) + str(dac) + tail[:14]
    else:
        head = "8" + rng.choice(DIGITS) + rng.choice("66778890")
        tail = digits(rng, 40)
        ten = head[2] in "67"
        general = mod10(head + tail) if ten else slip(head + tail)
        value = head + general + tail
        if rng.randrange(2):
            blocks = [value[i : i + 11] for i in range(0, 44, 11)]
            value = "".join(b + (mod10(b) if ten else slip(b)) for b in blocks)
    op = rng.choice(["isValid", "getInfo", "getInfo", "parse"])
    options: dict[str, JSON] = {}
    if op == "getInfo" and rng.randrange(2):
        year = rng.randint(1997, 2060) if rng.randrange(100) >= LIMIT else rng.choice([1, 12, 9987, 9999])
        options["asOf"] = f"{year:04d}-{rng.randint(1, 12):02d}-{rng.randint(1, 30):02d}"
    return f"boleto.{op}", [mutate(rng, value)], options


def slip(value: str) -> str:
    """Return the mod-11 digit of an arrecadacao slip: remainders 0 and 1 give 0, 10 gives 1 (boleto.R9)."""
    digit = mod11(value)
    return "0" if digit > LAST_DIGIT else str(digit)


DRAWS: dict[str, Draw] = {
    "ie": ie,
    "municipality": municipality,
    "currency": currency,
    "date": date,
    "pixCode": pix_code,
    "boleto": boleto,
}
