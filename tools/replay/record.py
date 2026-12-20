#!/usr/bin/env python3
"""Record IBGE localidades responses as replay fixtures, and write the synthetic error fixtures.

Run with network access:  python3 -I tools/replay/record.py
Output: spec-draft/apis/ibge/fixtures/*.json. The Rust tests read those files and never call IBGE.
"""

import datetime
import json
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://servicodados.ibge.gov.br"
PREFIX = "/api/v1/localidades"
OUT = Path(__file__).resolve().parents[2] / "spec-draft/apis/ibge/fixtures"
USER_AGENT = "brasil-interface-record/0.0.1"

# Real responses. 9999999 is an unknown municipality: the live API answers 200 with [].
RECORDED = [
    ("estados", "estados"),
    ("regioes", "regioes"),
    ("estados_RR_municipios", "estados/RR/municipios"),
    ("municipios_3550308", "municipios/3550308"),
    ("municipios_9999999", "municipios/9999999"),
]

# The live API never returns these statuses for these paths, so they are written by hand.
# The 404 copies the live shape for an unknown path (empty body, no content-type).
SYNTHETIC = [
    ("municipios_1100015_404", "municipios/1100015", 404, {}, "",
     "Synthetic 404. Same shape as the live 404 for an unknown path (estados/SP/foo)."),
    ("estados_MG_municipios_500", "estados/MG/municipios", 500, {"content-type": "text/plain"},
     "Internal Server Error", "Synthetic 500."),
    ("estados_AM_municipios_503", "estados/AM/municipios", 503, {"content-type": "text/plain"},
     "Service Unavailable", "Synthetic 503. The client retries it twice, then reports upstream."),
    ("estados_PA_municipios_429", "estados/PA/municipios", 429,
     {"content-type": "text/plain", "retry-after": "7"}, "Too Many Requests",
     "Synthetic 429 with Retry-After: 7."),
]


def fetch(path):
    request = urllib.request.Request(BASE + path, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=15) as reply:
            status, headers, raw = reply.status, reply.headers, reply.read()
    except urllib.error.HTTPError as error:
        status, headers, raw = error.code, error.headers, error.read()
    content_type = headers.get("Content-Type", "")
    text = raw.decode("utf-8")
    body = json.loads(text) if "json" in content_type else text
    return status, content_type, body


def write(name, fixture):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(fixture, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    today = datetime.date.today().isoformat()
    for name, suffix in RECORDED:
        path = f"{PREFIX}/{suffix}"
        status, content_type, body = fetch(path)
        if status != 200:
            raise SystemExit(f"{path}: expected 200, got {status}")
        write(name, {
            "path": path,
            "status": status,
            "headers": {"content-type": content_type},
            "body": body,
            "source": "recorded",
            "recordedAt": today,
            "from": BASE,
        })
        print(f"recorded {name}: {path} -> {status}")
    for name, suffix, status, headers, body, note in SYNTHETIC:
        write(name, {
            "path": f"{PREFIX}/{suffix}",
            "status": status,
            "headers": headers,
            "body": body,
            "source": "synthetic",
            "note": note,
        })
        print(f"wrote synthetic {name}")


if __name__ == "__main__":
    main()
