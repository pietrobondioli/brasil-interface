"""The spec's own evaluator (spec/tools/descriptor.py) as an oracle for the domains interp.py does not run.

interp.py runs weighted-sum contracts on its own. The pilot domains add row tables, select descriptors,
money words, the Pix payload and due dates, which spec/tools already evaluates; a second copy here would
only drift. Network functions need a fixture, so the conformance runner checks them instead.
"""

import functools
import importlib.util
import json
from pathlib import Path
from typing import Any, Protocol, cast

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "spec/tools/descriptor.py"
DOMAINS = ("ie", "municipality", "currency", "date", "pixCode", "boleto")


class Evaluator(Protocol):
    """What this module uses of descriptor.py."""

    FOLDS: dict[str | None, Any]

    def run(self, c: dict[str, Any], case: dict[str, Any], path: Path) -> dict[str, Any]:
        """Answer one case."""
        ...


@functools.cache
def evaluator() -> Evaluator:
    """Load descriptor.py by path: spec/tools is not a package."""
    spec = importlib.util.spec_from_file_location("spec_descriptor", SCRIPT)
    if spec is None or spec.loader is None:
        msg = f"cannot load {SCRIPT}"
        raise ImportError(msg)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The name fold runs on all 5,571 rows for every lookup.
    module.FOLDS["municipality.R3"] = functools.cache(module.FOLDS["municipality.R3"])
    return cast("Evaluator", module)


@functools.cache
def contract(domain: str) -> tuple[dict[str, Any], Path]:
    """Return the contract of a domain and its path."""
    path = ROOT / "spec/domains" / domain / "contract.json"
    return json.loads(path.read_text()), path


def answer(fn: str, args: list[object], options: dict[str, Any]) -> dict[str, Any] | None:
    """Return `{"returns": ...}` or `{"error": {"kind": ...}}` for one call, None when the evaluator has none."""
    body, path = contract(fn.split(".", maxsplit=1)[0])
    return evaluator().run(body, {"fn": fn, "args": args, "options": options}, path)
