"""The mutation workflow: a job that runs gh needs a checkout or GH_REPO, since gh has no repo to act on otherwise."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "mutation.yml"


def jobs(text: str) -> dict[str, str]:
    """Return each job's body, keyed by the job id under `jobs:` (two-space keys)."""
    body = text.split("\njobs:\n", 1)[1]
    parts = re.split(r"^  ([\w-]+):\n", body, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def runs_gh(body: str) -> bool:
    code = "\n".join(line for line in body.splitlines() if not line.lstrip().startswith("#"))
    return re.search(r"(^|[\s;&|(])gh\s", code, flags=re.MULTILINE) is not None


def test_every_job_that_runs_gh_has_a_checkout_or_gh_repo() -> None:
    found = jobs(WORKFLOW.read_text(encoding="utf-8"))
    assert found, "no jobs found"
    missing = [
        name
        for name, body in found.items()
        if runs_gh(body) and "actions/checkout" not in body and "GH_REPO:" not in body
    ]
    assert not missing, f"jobs run gh without a checkout or GH_REPO: {missing}"
