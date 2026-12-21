"""Fresh oracle vectors: random inputs to a language and an oracle; any difference fails.

A new seed on every run (printed, so a failure can be replayed with --seed).
Inputs per domain come from the contract (normalisation, length, mask) and the
fuzz classes of contract-format.md §5.

It fails on a difference, and on a named domain where no request was compared. It lists the functions it did not
compare: the oracle has no answer, or the output is random. Those rest on their cases alone.

Usage: python3 -E -s -m tools.conformance.fuzz packages/<lang> [--oracle CMD] [--n 10000] [--seed S] [--domains ...]
Default oracle: the contract interpreter (tools/contract/eval.py). It answers the pilot domains, drawn in
pilots.py, through the spec's own evaluator. Network functions have no oracle: the runner replays them.
"""

import argparse
import json
import random
import secrets
import shlex
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast

from tools.conformance import pilots
from tools.conformance.evalproc import JSON, Conformance, EvalProc, core_of
from tools.contract import interp

type Contract = dict[str, Any]


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

FAMILY = ["cpf", "cnpj", "pis", "voterId", "renavam"]  # cnh needs --oracle with the Lean oracle
CLASSES = ["valid", "masked", "near", "digits", "separators", "letters", "lowercase", "whitespace", "unicode", "long"]
SPACES = [" ", "\xa0", "\u3000", "\t", "\u2007", "\ufeff", "\x1c", "\u200b"]
UNICODE_DIGITS = ["\uff10", "\u0660", "\u0966", "\U0001d7ce"]
MAX_PRINTED = 20


def near_valid(rng: random.Random, c: Contract) -> str:
    """Replace one character of a valid value with another from its alphabet."""
    v = list(interp.generate(c, {}))
    i = rng.randrange(len(v))
    v[i] = rng.choice(interp.alphabet(c["normalisation"]["alphabet"]))
    return "".join(v)


def draw(rng: random.Random, c: Contract) -> str:
    """One input for a domain."""
    try:
        return draw_class(rng, c)
    except interp.NotInContractError:
        # Custom descriptors (cnh): the interpreter cannot build valid values, so draw
        # canonical-shaped strings; about 1 in 100 is valid. Needs a Lean --oracle.
        n = c["normalisation"]
        return "".join(rng.choice(interp.alphabet(n["alphabet"])) for _ in range(rng.choice(n["length"])))


def draw_class(rng: random.Random, c: Contract) -> str:
    """One input of a random class; a masked draw on a domain without a mask falls to `long`."""
    n = c["normalisation"]
    cls = rng.choice(CLASSES)
    if cls == "valid":
        return interp.generate(c, {})
    if cls == "masked" and n.get("mask"):
        return interp.generate(c, {"formatted": True})
    if cls == "near":
        return near_valid(rng, c)
    if cls == "digits":
        return "".join(rng.choice("0123456789") for _ in range(rng.randint(0, 20)))
    if cls == "separators":
        v = list(interp.generate(c, {}))
        for _ in range(rng.randint(1, 4)):
            v.insert(rng.randrange(len(v) + 1), rng.choice(n["separators"] + list(".-/_,")))
        return "".join(v)
    return draw_text(rng, c, cls)


def draw_text(rng: random.Random, c: Contract, cls: str) -> str:
    """One input of a text class: letters, case, whitespace, unicode digits or length."""
    n = c["normalisation"]
    if cls == "letters":
        return "".join(rng.choice(interp.alphabet(n["alphabet"]) + "ABCXYZÇé") for _ in range(rng.choice(n["length"])))
    if cls == "lowercase":
        return interp.generate(c, {}).lower()
    if cls == "whitespace":
        v = interp.generate(c, {})
        return rng.choice(SPACES) + v + rng.choice(SPACES)
    if cls == "unicode":
        v = list(interp.generate(c, {}))
        v[rng.randrange(len(v))] = rng.choice(UNICODE_DIGITS)
        return "".join(v)
    return interp.generate(c, {}) + " " * rng.choice([244, 245, 246, 300])


type Request = tuple[str, list[JSON], dict[str, JSON]]


def requests(rng: random.Random, c: Contract) -> Iterator[Request]:
    """Return the calls for one draw: every shape function of a family domain on one input, or one pilot call."""
    if c["domain"] in pilots.DRAWS:
        yield pilots.DRAWS[c["domain"]](rng)
        return
    value = draw(rng, c)
    for op, f in c["functions"].items():
        if f["kind"] in ("predicate", "parse", "format", "inspect") and "unsupported" not in f["errors"]:
            yield f"{c['domain']}.{op}", [value], {}


def not_compared(compared: Counter[str]) -> list[str]:
    """Return every contract function with no compared request, network functions included."""
    contracts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(ROOT.glob("spec/domains/*/contract.json"))]
    ids = [f"{c['domain']}.{op}" for c in contracts for op in c["functions"]]
    return [i for i in ids if i not in compared]


def main() -> None:
    """Compare one package with an oracle on fresh random inputs; exit 1 on any difference or empty comparison."""
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("--oracle", default="python3 -E -s -m tools.contract.eval")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--domains", default=",".join([*FAMILY, *pilots.DRAWS]))
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else secrets.randbits(32)
    rng = random.Random(seed)
    random.seed(seed)  # interp.generate draws from the global RNG
    pkg = (ROOT / a.package).resolve()
    conf = cast("Conformance", json.loads((pkg / "conformance.json").read_text()))
    lib, oracle = EvalProc(conf["eval"], cwd=str(pkg)), EvalProc(shlex.split(a.oracle), cwd=str(ROOT))
    domains: list[Contract] = [interp.load(d) for d in a.domains.split(",") if d]
    compared = Counter[str]()
    diffs = unknown = 0
    for i in range(a.n):
        for request in requests(rng, domains[i % len(domains)]):
            want, got = oracle.call(*request), lib.call(*request)
            if "unknown" in want:
                unknown += 1
                continue
            compared[request[0]] += 1
            if core_of(got) != core_of(want):
                diffs += 1
                if diffs <= MAX_PRINTED:
                    sys.stdout.write(f"DIFF {request}: oracle {want}, {pkg.name} {got}\n")
    lib.close()
    oracle.close()
    sys.stdout.write(
        f"fuzz {a.package} seed={seed} n={a.n} domains={a.domains}: {diffs} differences in {compared.total()} compared"
        f" requests of {len(compared)} functions, {unknown} the oracle has no answer for\n"
        f"not compared, cases only: {', '.join(not_compared(compared))}\n"
    )
    empty = {c["domain"] for c in domains} - {fn.split(".")[0] for fn in compared}
    if empty or not compared:
        sys.exit(f"fuzz {a.package}: no request was compared for {', '.join(sorted(empty)) or 'any domain'}")
    sys.exit(1 if diffs else 0)


if __name__ == "__main__":
    main()
