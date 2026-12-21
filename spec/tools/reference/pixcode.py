"""Reference evaluator for pixCode (BR Code EMV payload, domains/pixCode/rules.pt-br.md)."""
import re

from norm import Err, trim

CAP = 512  # pixCode.R1 (DEC-91), not the 256 of C-NORM-8
GUI = "br.gov.bcb.pix"
AMOUNT = re.compile(r"(0|[1-9][0-9]{0,9})(\.[0-9]{1,2})?")
SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://")


def crc16(data):
    """CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, no reflection, xorout 0."""
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def printable(s):
    return all(0x20 <= ord(c) <= 0x7E for c in s)


def two_digits(s):
    return len(s) == 2 and all("0" <= c <= "9" for c in s)


def fields(s):
    """TLV list [(id, value)]: 2-digit id, 2-digit length, value; anything else is invalid_input."""
    out, pos = [], 0
    while pos < len(s):
        i, n = s[pos:pos + 2], s[pos + 2:pos + 4]
        if not (two_digits(i) and two_digits(n)) or pos + 4 + int(n) > len(s):
            raise Err("invalid_input")
        out.append((i, s[pos + 4:pos + 4 + int(n)]))
        pos += 4 + int(n)
    return out


def unique(fs):
    d = {}
    for i, v in fs:
        if i in d:
            raise Err("invalid_input")
        d[i] = v
    return d


def tlv(*pairs):
    return "".join(f"{i}{len(v):02d}{v}" for i, v in pairs)


def get_info(value):
    if not isinstance(value, str):
        raise Err("invalid_input")
    s = trim(value)
    if len(s) > CAP or not printable(s):
        raise Err("invalid_input")
    fs = fields(s)
    if not fs or fs[-1][0] != "63" or not re.fullmatch(r"[0-9A-F]{4}", fs[-1][1]):
        raise Err("invalid_input")
    root = unique(fs)
    if root.get("00") != "01" or any(k not in root for k in ("52", "53", "58", "59", "60", "62")):
        raise Err("invalid_input")
    if not re.fullmatch(r"[0-9]{4}", root["52"]) or root["53"] != "986" or root["58"] != "BR":
        raise Err("invalid_input")
    if not 1 <= len(root["59"]) <= 25 or not 1 <= len(root["60"]) <= 15:
        raise Err("invalid_input")
    if ("61" in root and not root["61"]) or ("01" in root and len(root["01"]) != 2):
        raise Err("invalid_input")
    if "54" in root and not (len(root["54"]) <= 13 and AMOUNT.fullmatch(root["54"])):
        raise Err("invalid_input")
    extra = unique(fields(root["62"]))
    if len(root["62"]) > 29 or not 1 <= len(extra.get("05", "")) <= 25:
        raise Err("invalid_input")
    pix = []
    for i, v in fs:
        if 26 <= int(i) <= 51:
            t = unique(fields(v))
            if "00" not in t:
                raise Err("invalid_input")
            if t["00"].lower() == GUI:
                pix.append(t)
    if len(pix) != 1:
        raise Err("invalid_input")
    t = pix[0]
    if ("01" not in t and "25" not in t) or ("01" in t and not 1 <= len(t["01"]) <= 77):
        raise Err("invalid_input")
    if "02" in t and not 1 <= len(t["02"]) <= 72:
        raise Err("invalid_input")
    if "25" in t and (not 1 <= len(t["25"]) <= 77 or SCHEME.match(t["25"])):
        raise Err("invalid_input")
    if fs[-1][1] != f"{crc16(s[:-4].encode('ascii')):04X}":
        raise Err("invalid_check_digit")
    return {"pixKey": t.get("01"), "url": t.get("25"), "description": t.get("02"), "amount": root.get("54"),
            "txid": extra["05"], "merchantName": root["59"], "merchantCity": root["60"]}


def build(inp):
    if not isinstance(inp, dict) or set(inp) - {"pixKey", "merchantName", "merchantCity", "amount", "txid", "description"}:
        raise Err("invalid_argument")
    if any(not isinstance(inp.get(k), str) for k in ("pixKey", "merchantName", "merchantCity")):
        raise Err("invalid_argument")
    if any(inp.get(k) is not None and not isinstance(inp[k], str) for k in ("amount", "txid", "description")):
        raise Err("invalid_argument")
    key, name, city = inp["pixKey"], inp["merchantName"], inp["merchantCity"]
    amount, txid, info = inp.get("amount"), inp.get("txid"), inp.get("description")
    txid = "***" if txid is None else txid
    ok = (1 <= len(key) <= 77 and all(0x21 <= ord(c) <= 0x7E for c in key)
          and 1 <= len(name) <= 25 and printable(name) and 1 <= len(city) <= 15 and printable(city)
          and (txid == "***" or (len(txid) <= 25 and re.fullmatch(r"[A-Za-z0-9]+", txid)))
          and (amount is None or (len(amount) <= 13 and AMOUNT.fullmatch(amount)))
          and (info is None or (1 <= len(info) <= 72 and printable(info))))
    template = tlv(("00", GUI), ("01", key)) + (tlv(("02", info)) if info is not None else "")
    if not ok or len(template) > 99:
        raise Err("invalid_argument")
    body = (tlv(("00", "01"), ("26", template), ("52", "0000"), ("53", "986"))
            + (tlv(("54", amount)) if amount is not None else "")
            + tlv(("58", "BR"), ("59", name), ("60", city), ("62", tlv(("05", txid)))) + "6304")
    return body + f"{crc16(body.encode('ascii')):04X}"


def answer(contract, case):
    op = case["fn"].split(".")[1]
    arg = case["args"][0]
    try:
        if op == "isValid":
            try:
                get_info(arg)
                return {"returns": True}
            except Err:
                return {"returns": False}
        if op == "getInfo":
            return {"returns": get_info(arg)}
        if op == "build":
            return {"returns": build(arg)}
    except Err as e:
        return {"error": {"kind": e.kind}}
    return None


def self_check():
    return [] if f"{crc16(b'123456789'):04X}" == "29B1" else ["crc16-ccitt-false: check value of 123456789 is not 29B1"]
