"""Reference client for the ibge domain (domains/ibge/rules.pt-br.md), run against recorded fixtures."""

from collections.abc import Callable
from typing import Any

from network import NOT_FOUND, Http, base_url, get
from norm import CAP, JSON, RefError, is_digits, trim
from norm import uf as norm_uf

CODE_LENGTH = 7  # ibge.R2


def code7(raw: object) -> str:
    """ibge.R2: over 256 code points first (C-NORM-8); then trimmed, spaces removed (C-NORM-3), 7 digits."""
    if isinstance(raw, str) and len(raw) > CAP:
        raise RefError(kind="invalid_argument")
    if not isinstance(raw, str):
        raise RefError(kind="invalid_input")  # C-NORM-1, DEC-342: a code that is not text, before any request
    s = trim(raw).replace(" ", "")
    if len(s) != CODE_LENGTH or not is_digits(s):
        raise RefError(kind="invalid_argument")
    return s


def region(r: dict[str, Any]) -> dict[str, Any]:
    """ibge.R7: a region, from a regiao object or a region list item."""
    return {"ibgeCode": str(r["id"]), "code": r["sigla"], "name": r["nome"]}


def state(s: dict[str, Any]) -> dict[str, Any]:
    """ibge.R7: a state, with its region."""
    return {"ibgeCode": str(s["id"]), "uf": s["sigla"], "name": s["nome"], "region": region(s["regiao"])}


def municipality(m: dict[str, Any]) -> dict[str, Any]:
    """ibge.R8: a municipality; the UF comes from regiao-imediata, never microrregiao."""
    return {
        "ibgeCode": str(m["id"]),
        "name": m["nome"],
        "uf": m["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"],
    }


def cnae(c: dict[str, Any]) -> dict[str, Any]:
    """ibge.R9: a CNAE subclass."""
    return {
        "code": c["id"],
        "description": c["descricao"],
        "classCode": c["classe"]["id"],
        "observations": c["observacoes"],
    }


def fetch(contract: dict[str, Any], http: Http, op: str, base: str, **params: str) -> JSON:
    """GET the URL of `op` with its parameters filled in; a 404 is not_found."""
    url: str = contract["functions"][op]["request"]["url"].replace("{baseUrl}", base)
    for k, v in params.items():
        url = url.replace("{" + k + "}", v)
    status, body = get(http, url)
    if status == NOT_FOUND:
        raise RefError(kind="not_found")
    return body


def shaped[T](fn: Callable[[Any], T], body: JSON) -> T:
    """Map a reply; a body outside the rules' shape is upstream (ibge.R12)."""
    try:
        return fn(body)
    except (KeyError, TypeError, AttributeError):
        raise RefError(kind="upstream") from None


def answer(contract: dict[str, Any], case: dict[str, Any], http: Http) -> dict[str, object] | None:
    """Answer one ibge case: `returns`, or None for an operation this client does not know."""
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
