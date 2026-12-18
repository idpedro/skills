#!/usr/bin/env python3
"""Create a report.json v3 skeleton from evidence.json and the rubric.

Usage:
  scaffold_report.py <evidence_dir> --mode seo|geo|both --profile-type <type> [--ymyl]
                     [--features multilingual,js_heavy,has_video,...] --site-name "<Name>" [--language pt-BR]
                     [--rubric reference/rubric.json] [--out report.json] [--fresh]

Writes every check of the selected modes (inherited GEO gates once, under their SEO id),
prefills non-applicable conditional checks as `na`, and leaves results empty (null) for the
agent to fill. Each check carries a read-only `_rubric` hint (weight, exclusion, category, sources),
each popular item one with weight and sources, and each owner item one with the rubric's label and
`how` path. `--features multilingual` sets profile.multilingual; `--multilingual` is an alias.
Indicators that do not apply to the profile are left out. Category and mode scores are never
written; the renderer computes them.

When the output file already exists, the new skeleton is merged into it: every filled entry whose
id still exists is kept, new ids are added, checks the new profile gates out are prefilled `na`,
and ids that no longer apply are dropped. `--fresh` overwrites instead.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_report import (  # noqa: E402
    DEFAULT_RUBRIC, SKILL_DIR, applicable, indicator_defs, load_rubric, owner_defs,
    owner_hint, popular_defs, popular_hint, required_check_ids, rubric_hint, seo_check_defs,
)

NA_PREFIXES = ("Não se aplica ao perfil", "Not applicable to profile")
SECTIONS = ("checks", "indicators", "owner_checklist", "popular")


def na_note(applies_to: list[str], profile: dict, language: str) -> str:
    kind = profile.get("type")
    wants = ", ".join(applies_to)
    if language.lower().startswith("pt"):
        return f"Não se aplica ao perfil {kind}: a verificação vale para {wants}."
    return f"Not applicable to profile {kind}: the check applies to {wants}."


def build_report(rubric: dict, evidence: dict, *, mode: str, profile_type: str, ymyl: bool,
                 multilingual: bool, site_name: str, language: str, today: str | None = None,
                 features: list[str] | None = None) -> dict:
    modes = ["seo", "geo"] if mode == "both" else [mode]
    if profile_type not in rubric.get("site_types", [profile_type]):
        raise SystemExit(f"unknown --profile-type {profile_type!r}; use one of {rubric['site_types']}")
    known = set(rubric.get("applies_when", {}))
    feats = sorted(set(features or []) | ({"multilingual"} if multilingual else set()))
    unknown = [f for f in feats if f not in known and f != "multilingual"]
    if unknown:
        raise SystemExit(f"unknown --features {unknown}; use any of {sorted(known)}")
    profile = {"type": profile_type, "ymyl": ymyl, "multilingual": "multilingual" in feats,
               "features": feats, "notes": ""}
    overview = evidence.get("site_overview", {})
    names = overview.get("primary_entity_names") or []
    sitemap = evidence.get("sitemap", {})
    report = {
        "schema": 3,
        "site": {
            "name": site_name or (names[0] if names else "") or evidence.get("site_host", ""),
            "url": overview.get("root_final_url") or evidence.get("target", ""),
            "audited_at": today or date.today().isoformat(),
            "language": language,
            "profile": profile,
            "scope": f"{sitemap.get('url_count', 0)} URLs no sitemap; {len(evidence.get('pages_analyzed', []))} analisadas",
            "summary": "",
        },
        "modes": modes,
        "checks": {},
        "indicators": {},
        "owner_checklist": {},
        "popular": {},
        "actions": [],
        "strengths": [],
        "methodology": {"notes": []},
    }
    defs = seo_check_defs(rubric)
    for cid in required_check_ids(rubric, modes):  # inherited gates appear once, under their SEO id
        d = defs[cid]
        entry = {"result": None, "score": None, "evidence": [], "note": "", "_rubric": rubric_hint(d)}
        if d.get("kind") == "info":
            entry.update(result="na", note="")
        elif not applicable(d, profile):
            wants = [d["applies_when"]] if d.get("applies_when") and d["applies_when"] not in profile["features"] else d.get("applies_to", ["all"])
            entry.update(result="na", note=na_note(wants, profile, language))
        report["checks"][cid] = entry
    for iid, d in indicator_defs(rubric, modes).items():
        if applicable(d, profile):  # indicators outside the profile are left out, not marked
            report["indicators"][iid] = {"signal": None, "evidence": [], "note": ""}
    for oid, d in owner_defs(rubric, modes).items():
        report["owner_checklist"][oid] = {"note": "", "_rubric": owner_hint(d)}
    for pid, d in popular_defs(rubric, modes).items():
        report["popular"][pid] = {"result": None, "score": None, "evidence": [], "note": "", "_rubric": popular_hint(d)}
    return report


def _gated(entry: dict) -> bool:
    """A check prefilled `na` because the profile rules it out."""
    return entry.get("result") == "na" and str(entry.get("note", "")).startswith(NA_PREFIXES)


def _filled(entry) -> bool:
    if not isinstance(entry, dict):
        return False
    if _gated(entry) and not entry.get("evidence"):
        return False  # an automatic na from an earlier profile is not the filler's work
    return any(entry.get(k) not in (None, "", [], {}) for k in ("result", "signal", "score", "evidence", "note"))


def merge_reports(old: dict, fresh: dict) -> tuple[dict, dict]:
    """Merge a fresh skeleton into an existing report.json. Returns (report, counts)."""
    out = copy.deepcopy(fresh)
    counts = {"kept": 0, "added": 0, "gated": 0, "dropped": 0}
    site_old, site_new = old.get("site") or {}, out["site"]
    for k in ("scope", "summary"):
        if str(site_old.get(k) or "").strip():
            site_new[k] = site_old[k]
    notes = ((site_old.get("profile") or {}).get("notes") or "").strip()
    if notes:
        site_new["profile"]["notes"] = notes
    for section in SECTIONS:
        old_sec = {k: v for k, v in (old.get(section) or {}).items() if not str(k).startswith("_")}
        new_sec = out[section]
        for key, entry in new_sec.items():
            prev = old_sec.get(key)
            if section == "checks" and _gated(entry):
                if prev is not None and not _gated(prev) and _filled(prev):
                    counts["gated"] += 1  # new profile rules out a check already judged
                elif prev is not None:
                    counts["kept"] += 1
                else:
                    counts["added"] += 1
                continue
            if isinstance(prev, dict) and not (_gated(prev) and not _filled(prev)):
                kept = copy.deepcopy(prev)
                if "_rubric" in entry:
                    kept["_rubric"] = entry["_rubric"]
                if section == "checks" and entry.get("result") == "na":
                    kept.update(result="na", score=None)  # info-only checks never score
                new_sec[key] = kept
                counts["kept"] += 1
            else:
                counts["added"] += 1
        counts["dropped"] += sum(1 for k in old_sec if k not in new_sec)
    for k in ("actions", "strengths"):
        if old.get(k):
            out[k] = copy.deepcopy(old[k])
    if (old.get("methodology") or {}).get("notes"):
        out["methodology"] = copy.deepcopy(old["methodology"])
    for k, v in old.items():  # keep extra top-level fields the filler added (hints, comments)
        if k not in out:
            out[k] = copy.deepcopy(v)
    return out, counts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("evidence_dir", help="Directory with evidence.json")
    ap.add_argument("--mode", required=True, choices=["seo", "geo", "both"])
    ap.add_argument("--profile-type", required=True)
    ap.add_argument("--ymyl", action="store_true")
    ap.add_argument("--multilingual", action="store_true", help="alias of --features multilingual")
    ap.add_argument("--features", default="", help="comma-separated site features from rubric.json applies_when "
                    "(multilingual,js_heavy,has_video,...); multilingual also sets profile.multilingual")
    ap.add_argument("--site-name", required=True)
    ap.add_argument("--language", default="pt-BR")
    ap.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    ap.add_argument("--out", help="default: <evidence_dir>/report.json")
    ap.add_argument("--fresh", action="store_true", help="overwrite an existing report.json instead of merging into it")
    args = ap.parse_args()
    ev_dir = Path(args.evidence_dir)
    ev_path = ev_dir / "evidence.json"
    if not ev_path.exists():
        raise SystemExit(f"evidence.json not found in {ev_dir}; run collect.py first.")
    evidence = json.loads(ev_path.read_text(encoding="utf-8"))
    rubric = load_rubric(args.rubric)
    report = build_report(rubric, evidence, mode=args.mode, profile_type=args.profile_type, ymyl=args.ymyl,
                          multilingual=args.multilingual, site_name=args.site_name, language=args.language,
                          features=[f for f in args.features.split(",") if f])
    out = Path(args.out) if args.out else ev_dir / "report.json"
    merged = None
    if out.exists() and not args.fresh:
        try:
            old = json.loads(out.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise SystemExit(f"{out} is not valid JSON ({e}); fix it or pass --fresh to start over.")
        report, merged = merge_reports(old, report)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    na = sum(1 for c in report["checks"].values() if c["result"] == "na")
    print(f"Skeleton saved: {out} ({len(report['checks'])} checks, {na} prefilled na, {len(report['indicators'])} indicators, "
          f"{len(report['owner_checklist'])} owner items, {len(report['popular'])} popular)")
    if merged is not None:
        print(f"Merged into the existing report: kept {merged['kept']}, added {merged['added']}, "
              f"gated {merged['gated']} (now na for this profile), dropped {merged['dropped']} (use --fresh to start over)")
    if "geo" in report["modes"]:
        tpl = SKILL_DIR / "assets" / "prompt-tracking.csv"
        dest = out.parent / "prompt-tracking.csv"
        if tpl.exists() and not dest.exists():
            shutil.copy(tpl, dest)
    print("Fill result/score/evidence/note for every check, signal for indicators, site.profile.notes, site.summary and actions "
          "with fill_report.py <report.json> <patch.json> (it runs verify_report.py).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
