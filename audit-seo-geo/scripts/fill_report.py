#!/usr/bin/env python3
"""Merge a compact JSON patch into report.json, then run verify_report.py on the result.

Usage:
  python3 fill_report.py <report.json> <patch.json> [--rubric reference/rubric.json] [--strict]
  python3 fill_report.py <report.json> --patch-stdin < patch.json
  python3 fill_report.py --list-sources [--mode seo|geo]

The patch mirrors report.json and holds only what you are writing:
  - checks, indicators, popular, owner_checklist: an object keyed by id, or a list of objects with "id";
    each entry is merged into the existing one. An id that is not already in report.json is an error
    (naming the section it belongs to, or near matches) and nothing is written.
  - actions: a list, or an object keyed by action id; an item whose "id" exists is merged into that
    action, a new id is appended. In the object form, null removes that action. "actions": [] clears all.
  - other objects (site, site.profile, methodology) merge key by key; scalars and other lists
    (evidence, strengths, methodology.notes, check_ids) replace the old value.
  - a check or popular item that gets "result" pass/fail/na/unverifiable without "score" gets the
    matching score (1, 0, null, null). "partial" needs its own score.
  - keys starting with "_" (such as the `_rubric` hint) are read-only and ignored in the patch.

Exit code: 2 when the patch cannot be applied (nothing written); 1 when the merged report has real errors;
0 when it verifies or when the only problems are pending work (results or signals still null, failed or
partial checks of weight >= 8 without an action), listed in a "Pending" block. --strict returns
verify_report.py's exit code instead (pending counts as an error).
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
from verify_report import (  # noqa: E402
    DEFAULT_RUBRIC, MODES, indicator_defs, known_sources, load_rubric, mode_source_keys, owner_defs,
    popular_defs, print_issues, required_check_ids, seo_check_defs, verify,
)

KEYED = ("checks", "indicators", "popular", "owner_checklist")
SCORED = ("checks", "popular")
AUTO_SCORE = {"pass": 1, "fail": 0, "na": None, "unverifiable": None}


class PatchError(Exception):
    pass


def _near(key: str, options) -> str:
    near = difflib.get_close_matches(key, [o for o in options if not str(o).startswith("_")], n=3, cutoff=0.6)
    return f"did you mean: {', '.join(near)}?" if near else "no close match; ids come from scaffold_report.py"


def _where(eid: str, section: str, report: dict, rubric: dict | None) -> str | None:
    """Explain where an id that is not in `section` actually lives, or None."""
    for other in KEYED:
        sec = report.get(other)
        if other != section and isinstance(sec, dict) and eid in sec:
            return f'it belongs to {other}; send it under "{other}"'
    if not rubric:
        return None
    modes = report.get("modes") if isinstance(report.get("modes"), list) else []
    homes = {}
    for m in MODES:
        if m not in rubric.get("modes", {}):
            continue
        for cid in required_check_ids(rubric, [m]):
            homes.setdefault(cid, ("checks", m))
        for iid in indicator_defs(rubric, [m]):
            homes.setdefault(iid, ("indicators", m))
        for oid in owner_defs(rubric, [m]):
            homes.setdefault(oid, ("owner_checklist", m))
        for pid in popular_defs(rubric, [m]):
            homes.setdefault(pid, ("popular", m))
    if eid not in homes:
        return None
    sec, m = homes[eid]
    if m not in modes:
        return f"it is a {sec} id of the {m} mode, which is not in this report (modes {modes})"
    if sec == "indicators":
        return "it is an indicator outside this profile, so it is not in this report; leave it out"
    return f"it belongs to {sec} but is not in this report; re-run scaffold_report.py"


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


def _patch_actions(out: dict, value, errors: list[str]) -> None:
    if isinstance(value, dict):
        items = []
        for aid, item in value.items():
            if str(aid).startswith("_"):
                continue
            if item is None:
                items.append((aid, None))
            elif isinstance(item, dict):
                items.append((aid, {**item, "id": aid}))
            else:
                errors.append(f"actions.{aid}: must be an action object, or null to remove it")
    elif isinstance(value, list):
        if not value:
            out["actions"] = []
            return
        items = [(item.get("id") if isinstance(item, dict) else None, item) for item in value]
    else:
        errors.append("actions: must be a list of action objects or an object keyed by action id")
        return
    actions = out["actions"] if isinstance(out.get("actions"), list) else []
    by_id = {a.get("id"): a for a in actions if isinstance(a, dict) and a.get("id")}
    for n, (aid, item) in enumerate(items):
        if item is None:
            if aid in by_id:
                actions.remove(by_id.pop(aid))
            else:
                errors.append(f"actions.{aid}: no action with this id to remove (ids: {', '.join(by_id) or 'none'})")
        elif not isinstance(item, dict) or not aid:
            errors.append(f'actions[{n}]: each action needs an "id" (a1, a2, ...)')
        elif aid in by_id:
            _merge(by_id[aid], item)
        else:
            new = {}
            _merge(new, item)
            actions.append(new)
            by_id[aid] = new
    out["actions"] = actions


def apply_patch(report: dict, patch: dict, rubric: dict | None = None) -> dict:
    """Return a new report with the patch merged in. Raise PatchError listing every problem.
    With the rubric, an unknown id names the section or mode it belongs to."""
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
                    errors.append(f"unknown id {key}.{eid} ({_where(eid, key, report, rubric) or _near(eid, target)})")
                    continue
                if not isinstance(entry, dict) or not isinstance(target[eid], dict):
                    errors.append(f"{key}.{eid}: entry must be an object")
                    continue
                _merge(target[eid], entry)
                if key in SCORED and "result" in entry and "score" not in entry and entry["result"] in AUTO_SCORE:
                    target[eid]["score"] = AUTO_SCORE[entry["result"]]
        elif key == "actions":
            _patch_actions(out, value, errors)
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


def list_sources(rubric: dict, rubric_path: Path, mode: str | None) -> list[str]:
    """`KEY — title` lines from sources.json; with a mode, only the keys the rubric cites for that mode."""
    sj = rubric_path.parent / "sources.json"
    data = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else (rubric.get("sources") or {})
    if isinstance(data, list):
        data = {s.get("key"): s for s in data if isinstance(s, dict)}
    keys = sorted(data)
    if mode:
        wanted = set(mode_source_keys(rubric, mode))
        keys = [k for k in keys if k in wanted]
    return [f"{k} — {(data[k] or {}).get('title', '') if isinstance(data[k], dict) else ''}".rstrip(" —") for k in keys]


def report_pending(iss) -> tuple[list[dict], list[dict], list[dict]]:
    """Split verify errors into (nulls, missing actions, real errors)."""
    nulls = [e for e in iss.errors if e.get("pending") and e["rule"] != 6]
    missing = [e for e in iss.errors if e.get("pending") and e["rule"] == 6]
    real = [e for e in iss.errors if not e.get("pending")]
    return nulls, missing, real


def print_pending(merged: dict, rubric: dict, nulls: list[dict], missing: list[dict], owner_empty: list[str]) -> None:
    defs = seo_check_defs(rubric)
    print("Pending (not errors yet; verify_report.py fails until they are done):")
    by_sec: dict[str, list[str]] = {}
    for e in nulls:
        sec, eid = e["path"].split(".")[:2]
        by_sec.setdefault(sec, []).append(eid)
    for sec, ids in by_sec.items():
        print(f"  {sec} still null ({len(ids)}): {', '.join(ids)}")
    if missing:
        print(f"  failed or partial checks of weight >= 8 that need an action ({len(missing)}):")
        for e in missing:
            cid = e["path"].split(".", 1)[1]
            res = ((merged.get("checks") or {}).get(cid) or {}).get("result")
            print(f"    {cid} (weight {(defs.get(cid) or {}).get('weight')}, {res})")
    if owner_empty:
        print(f"  owner_checklist notes still empty ({len(owner_empty)}; a warning, see each item's _rubric.how): "
              + ", ".join(owner_empty))


def main() -> int:
    ap = argparse.ArgumentParser(description="Merge a JSON patch into report.json, then verify it.")
    ap.add_argument("report", nargs="?", help="path to report.json (from scaffold_report.py)")
    ap.add_argument("patch", nargs="?", help="path to the patch JSON")
    ap.add_argument("--patch-stdin", action="store_true", help="read the patch from stdin")
    ap.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    ap.add_argument("--strict", action="store_true",
                    help="exit with verify_report.py's code: null results and missing actions count as errors")
    ap.add_argument("--list-sources", action="store_true", help="print every source key with its title and exit")
    ap.add_argument("--mode", choices=list(MODES), help="with --list-sources: only the keys the rubric cites for this mode")
    args = ap.parse_args()
    if args.list_sources:
        rubric_path = Path(args.rubric)
        for line in list_sources(load_rubric(rubric_path), rubric_path, args.mode):
            print(line)
        return 0
    if not args.report:
        ap.error("give report.json (or --list-sources)")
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
    rubric = load_rubric(rubric_path)
    try:
        merged = apply_patch(report, patch, rubric)
    except PatchError as e:
        print(f"ERROR patch not applied, {report_path} unchanged:\n{e}", file=sys.stderr)
        return 2
    _write_atomic(report_path, merged)
    print(f"Patched: {report_path}")
    iss = verify(merged, rubric, known_sources(rubric, rubric_path))
    if args.strict:
        return print_issues(iss)
    nulls, missing, real = report_pending(iss)
    iss.errors = real
    owner_empty = []
    if nulls or missing:  # while work is pending, one line for empty owner notes instead of one warning each
        owner_empty = [w["path"].split(".")[1] for w in iss.warnings
                       if w["path"].startswith("owner_checklist.") and w["path"].endswith(".note")]
        iss.warnings = [w for w in iss.warnings if not (w["path"].startswith("owner_checklist.") and w["path"].endswith(".note"))]
    code = print_issues(iss)
    if nulls or missing:
        print_pending(merged, rubric, nulls, missing, owner_empty)
        print(f"pending: {len(nulls)} checks, {len(missing)} actions — not final until verify passes")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
