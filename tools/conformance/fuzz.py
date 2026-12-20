"""Fresh oracle vectors: random inputs to a language and an oracle; any difference fails.

A new seed on every run (printed, so a failure can be replayed with --seed).
Inputs per domain come from the contract (normalisation, length, mask) and the
fuzz classes of contract-format.md §5.

Usage: python3 -I tools/conformance/fuzz.py packages/<lang> [--oracle CMD] [--n 10000] [--seed S] [--domains ...]
Default oracle: the contract interpreter (tools/contract/eval.py).
"""

import argparse
import json
import random
import secrets
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools/contract"))
import interp  # noqa: E402
from evalproc import EvalProc  # noqa: E402

FAMILY = ["cpf", "cnpj", "pis", "voterId", "renavam"]  # cnh needs --oracle with the Lean oracle
SPACES = [" ", " ", "　", "\t", " ", "﻿", "\u001c", "​"]
UNICODE_DIGITS = ["０", "٠", "०", "\U0001d7ce"]


def near_valid(rng: random.Random, c: dict) -> str:
    v = list(interp.generate(c, {}))
    i = rng.randrange(len(v))
    v[i] = rng.choice(interp.alphabet(c["normalisation"]["alphabet"]))
    return "".join(v)


def draw(rng: random.Random, c: dict) -> str:
    try:
        return draw_class(rng, c)
    except interp.NotInContract:
        # Custom descriptors (cnh): the interpreter cannot build valid values, so draw
        # canonical-shaped strings; about 1 in 100 is valid. Needs a Lean --oracle.
        n = c["normalisation"]
        return "".join(rng.choice(interp.alphabet(n["alphabet"])) for _ in range(rng.choice(n["length"])))


def draw_class(rng: random.Random, c: dict) -> str:
    n = c["normalisation"]
    alpha = interp.alphabet(n["alphabet"])
    cls = rng.choice(["valid", "masked", "near", "digits", "separators", "letters", "lowercase", "whitespace", "unicode", "long"])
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
    if cls == "letters":
        return "".join(rng.choice(alpha + "ABCXYZÇé") for _ in range(rng.choice(n["length"])))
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("--oracle", default=f"python3 -I {ROOT / 'tools/contract/eval.py'}")
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--domains", default=",".join(FAMILY))
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else secrets.randbits(32)
    rng = random.Random(seed)
    random.seed(seed)  # interp.generate draws from the global RNG
    pkg = (ROOT / a.package).resolve()
    conf = json.loads((pkg / "conformance.json").read_text())
    lib, oracle = EvalProc(conf["eval"], cwd=str(pkg)), EvalProc(shlex.split(a.oracle), cwd=str(ROOT))
    domains = [interp.load(d) for d in a.domains.split(",") if d]
    diffs = 0
    for i in range(a.n):
        c = domains[i % len(domains)]
        value = draw(rng, c)
        for op, f in c["functions"].items():
            if f["kind"] not in ("predicate", "parse", "format") or "unsupported" in f["errors"]:
                continue
            fn = f"{c['domain']}.{op}"
            want, got = oracle.call(fn, [value]), lib.call(fn, [value])
            if "unknown" in want or got == want:
                continue
            diffs += 1
            if diffs <= 20:
                print(f"DIFF {fn}({value!r}): oracle {want}, {pkg.name} {got}")
    lib.close()
    oracle.close()
    print(f"fuzz seed={seed} n={a.n} domains={a.domains}: {diffs} differences")
    sys.exit(1 if diffs else 0)


if __name__ == "__main__":
    main()
