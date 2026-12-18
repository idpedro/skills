#!/usr/bin/env python3
"""Merge a compact JSON patch into report.json, then run verify_report.py on the result.

Usage:
  python3 fill_report.py <report.json> <patch.json> [--rubric reference/rubric.json]
  python3 fill_report.py <report.json> --patch-stdin < patch.json

The patch mirrors report.json and holds only what you are writing:
  - checks, indicators, popular, owner_checklist: an object keyed by id, or a list of objects with "id";
    each entry is merged into the existing one. An id that is not already in report.json is an error
    (with near matches) and nothing is written.
  - actions: a list; an item whose "id" exists is merged into that action, a new id is appended.
  - other objects (site, site.profile, methodology) merge key by key; scalars and other lists
    (evidence, strengths, methodology.notes, check_ids) replace the old value.
  - a check or popular item that gets "result" pass/fail/na/unverifiable without "score" gets the
    matching score (1, 0, null, null). "partial" needs its own score.
  - keys starting with "_" (such as the `_rubric` hint) are read-only and ignored in the patch.

Exit code: 2 when the patch cannot be applied (nothing written), otherwise verify_report.py's (0 or 1).
"""
from __future__ import annotations

import argparse
import copy
import difflib
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_report import DEFAULT_RUBRIC, known_sources, load_rubric, print_issues, verify  # noqa: E402

KEYED = ("checks", "indicators", "popular", "owner_checklist")
SCORED = ("checks", "popular")
AUTO_SCORE = {"pass": 1, "fail": 0, "na": None, "unverifiable": None}


class PatchError(Exception):
    pass


def _near(key: str, options) -> str:
    near = difflib.get_close_matches(key, [o for o in options if not str(o).startswith("_")], n=3, cutoff=0.6)
    return f"did you mean: {', '.join(near)}?" if near else "no close match; ids come from scaffold_report.py"


def _merge(dst: dict, src: dict) -> None:
    for k, v in src.items():
        if str(k).startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _merge(dst[k], v)
        else:
            dst[k] = copy.deepcopy(v)


def _keyed(value, path: str, errors: list[str]) -> dict:
    if isinstance(value, dict):
        return {k: v for k, v in value.items() if not str(k).startswith("_")}
    if isinstance(value, list):
        out = {}
        for n, item in enumerate(value):
            if not isinstance(item, dict) or not item.get("id"):
                errors.append(f'{path}[{n}]: list items need an "id"')
                continue
            out[item["id"]] = {k: v for k, v in item.items() if k != "id"}
        return out
    errors.append(f"{path}: must be an object keyed by id or a list of objects with id")
    return {}


def apply_patch(report: dict, patch: dict) -> dict:
    """Return a new report with the patch merged in. Raise PatchError listing every problem."""
    if not isinstance(patch, dict):
        raise PatchError("the patch must be a JSON object shaped like report.json")
    out = copy.deepcopy(report)
    errors: list[str] = []
    for key, value in patch.items():
        if str(key).startswith("_"):
            continue
        if key not in out:
            errors.append(f"unknown top-level key {key!r} ({_near(key, out)})")
            continue
        if key in KEYED:
            target = out[key] if isinstance(out[key], dict) else {}
            for eid, entry in _keyed(value, key, errors).items():
                if eid not in target or str(eid).startswith("_"):
                    errors.append(f"unknown id {key}.{eid} ({_near(eid, target)})")
                    continue
                if not isinstance(entry, dict) or not isinstance(target[eid], dict):
                    errors.append(f"{key}.{eid}: entry must be an object")
                    continue
                _merge(target[eid], entry)
                if key in SCORED and "result" in entry and "score" not in entry and entry["result"] in AUTO_SCORE:
                    target[eid]["score"] = AUTO_SCORE[entry["result"]]
        elif key == "actions":
            if not isinstance(value, list):
                errors.append("actions: must be a list of action objects")
                continue
            actions = out["actions"] if isinstance(out["actions"], list) else []
            by_id = {a.get("id"): a for a in actions if isinstance(a, dict) and a.get("id")}
            for n, item in enumerate(value):
                if not isinstance(item, dict) or not item.get("id"):
                    errors.append(f'actions[{n}]: each action needs an "id" (a1, a2, ...)')
                elif item["id"] in by_id:
                    _merge(by_id[item["id"]], item)
                else:
                    new = {}
                    _merge(new, item)
                    actions.append(new)
                    by_id[item["id"]] = new
            out["actions"] = actions
        elif isinstance(value, dict) and isinstance(out[key], dict):
            _merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    if errors:
        raise PatchError("\n".join(errors))
    return out


def _write_atomic(path: Path, data: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".report.", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge a JSON patch into report.json, then verify it.")
    ap.add_argument("report", help="path to report.json (from scaffold_report.py)")
    ap.add_argument("patch", nargs="?", help="path to the patch JSON")
    ap.add_argument("--patch-stdin", action="store_true", help="read the patch from stdin")
    ap.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    args = ap.parse_args()
    if bool(args.patch) == args.patch_stdin:
        ap.error("give either a patch file or --patch-stdin")
    report_path, rubric_path = Path(args.report), Path(args.rubric)
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        raw = sys.stdin.read() if args.patch_stdin else Path(args.patch).read_text(encoding="utf-8")
        patch = json.loads(raw)
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR cannot read input: {e}", file=sys.stderr)
        return 2
    try:
        merged = apply_patch(report, patch)
    except PatchError as e:
        print(f"ERROR patch not applied, {report_path} unchanged:\n{e}", file=sys.stderr)
        return 2
    _write_atomic(report_path, merged)
    print(f"Patched: {report_path}")
    rubric = load_rubric(rubric_path)
    return print_issues(verify(merged, rubric, known_sources(rubric, rubric_path)))


if __name__ == "__main__":
    raise SystemExit(main())
