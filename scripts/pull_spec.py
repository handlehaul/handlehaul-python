"""Refresh scripts/openapi.json from the live API, then run ``python scripts/generate.py && ruff format src``.

With ``--check`` nothing is written: it fails when the live API has a route this package does not.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys

import httpx

URL = os.environ.get("HANDLEHAUL_OPENAPI_URL", "https://api.handlehaul.com/openapi.json")
FILE = pathlib.Path(__file__).resolve().parent / "openapi.json"


def main() -> None:
    response = httpx.get(URL, headers={"Accept": "application/json"}, timeout=30)
    response.raise_for_status()
    spec = response.json()
    if "--check" in sys.argv:
        known = set(json.loads(FILE.read_text(encoding="utf-8"))["paths"])
        live = set(spec["paths"])
        for path in sorted(live - known):
            print(f"missing here: {path}", file=sys.stderr)
        for path in sorted(known - live):
            print(f"gone from the API: {path}", file=sys.stderr)
        if live != known:
            raise SystemExit(1)
        print(f"All {len(live)} routes are covered.")
        return
    # The generator reads parameters and 200 bodies. Response headers are left out of the snapshot.
    for item in spec["paths"].values():
        for op in item.values():
            for r in op.get("responses", {}).values():
                r.pop("headers", None)
    FILE.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"scripts/openapi.json: {len(spec['paths'])} paths, version {spec['info'].get('version')}")


if __name__ == "__main__":
    main()
