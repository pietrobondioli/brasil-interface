"""Reference client for the ibge domain (domains/ibge/rules.pt-br.md), run against recorded fixtures."""
from norm import Err, is_digits, trim, uf as norm_uf
from network import base_url, get


def code7(raw):
    """ibge.R2: trimmed, exactly 7 ASCII digits, else invalid_argument before any request."""
    s = trim(raw) if isinstance(raw, str) else ""
    if len(s) != 7 or not is_digits(s):
        raise Err("invalid_argument")
    return s


def region(r):
    return {"ibgeCode": str(r["id"]), "code": r["sigla"], "name": r["nome"]}


def state(s):
    return {"ibgeCode": str(s["id"]), "uf": s["sigla"], "name": s["nome"], "region": region(s["regiao"])}


def municipality(m):
    return {"ibgeCode": str(m["id"]), "name": m["nome"], "uf": m["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"]}


def cnae(c):
    return {"code": c["id"], "description": c["descricao"], "classCode": c["classe"]["id"], "observations": c["observacoes"]}


def fetch(contract, http, op, base, **params):
    url = contract["functions"][op]["request"]["url"].replace("{baseUrl}", base)
    for k, v in params.items():
        url = url.replace("{" + k + "}", v)
    status, body = get(http, url)
    if status == 404:
        raise Err("not_found")
    return body


def shaped(fn, body):
    """Map a reply; a body outside the rules' shape is upstream (ibge.R12)."""
    try:
        return fn(body)
    except (KeyError, TypeError, AttributeError):
        raise Err("upstream") from None


def answer(contract, case, http):
    op = case["fn"].split(".")[1]
    args = case["args"]
    base = base_url(case.get("options") or {}, "https://servicodados.ibge.gov.br")  # options first (C-SIG-12)
    if op == "listStates":
        body = fetch(contract, http, op, base)
        return {"returns": sorted(shaped(lambda b: [state(s) for s in b], body), key=lambda s: s["uf"])}
    if op == "listRegions":
        body = fetch(contract, http, op, base)
        return {"returns": sorted(shaped(lambda b: [region(r) for r in b], body), key=lambda r: r["code"])}
    if op == "listMunicipalities":
        body = fetch(contract, http, op, base, uf=norm_uf(args[0]))
        return {"returns": sorted(shaped(lambda b: [municipality(m) for m in b], body), key=lambda m: m["ibgeCode"])}
    if op in ("getMunicipality", "getCnae"):
        body = fetch(contract, http, op, base, code=code7(args[0]))
        if body == []:  # ibge.R11: a well-formed unknown code
            return {"returns": None}
        return {"returns": shaped(municipality if op == "getMunicipality" else cnae, body)}
    return None
