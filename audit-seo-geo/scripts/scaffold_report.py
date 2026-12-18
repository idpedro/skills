#!/usr/bin/env python3
"""Create a report.json v3 skeleton from evidence.json and the rubric.

Usage:
  scaffold_report.py <evidence_dir> --mode seo|geo|both --profile-type <type> [--ymyl] [--multilingual]
                     --site-name "<Name>" [--language pt-BR] [--rubric reference/rubric.json] [--out report.json]

Writes every check of the selected modes (inherited GEO gates once, under their SEO id),
prefills non-applicable conditional checks as `na`, and leaves results empty (null) for the
agent to fill. Category and mode scores are never written; the renderer computes them.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_report import (  # noqa: E402
    DEFAULT_RUBRIC, SKILL_DIR, applicable, indicator_defs, load_rubric, owner_defs,
    popular_defs, required_check_ids, seo_check_defs,
)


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
        entry = {"result": None, "score": None, "evidence": [], "note": ""}
        if d.get("kind") == "info":
            entry.update(result="na", note="")
        elif not applicable(d, profile):
            wants = [d["applies_when"]] if d.get("applies_when") and d["applies_when"] not in profile["features"] else d.get("applies_to", ["all"])
            entry.update(result="na", note=na_note(wants, profile, language))
        report["checks"][cid] = entry
    for iid, d in indicator_defs(rubric, modes).items():
        entry = {"signal": None, "evidence": [], "note": ""}
        if not applicable(d, profile):
            entry.update(signal="nao_avaliado", note=na_note(d["applies_to"], profile, language))
        report["indicators"][iid] = entry
    for oid in owner_defs(rubric, modes):
        report["owner_checklist"][oid] = {"note": ""}
    for pid in popular_defs(rubric, modes):
        report["popular"][pid] = {"result": None, "score": None, "evidence": [], "note": ""}
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("evidence_dir", help="Directory with evidence.json")
    ap.add_argument("--mode", required=True, choices=["seo", "geo", "both"])
    ap.add_argument("--profile-type", required=True)
    ap.add_argument("--ymyl", action="store_true")
    ap.add_argument("--multilingual", action="store_true")
    ap.add_argument("--features", default="", help="comma-separated site features from rubric.json applies_when (js_heavy,has_video,...)")
    ap.add_argument("--site-name", required=True)
    ap.add_argument("--language", default="pt-BR")
    ap.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    ap.add_argument("--out", help="default: <evidence_dir>/report.json")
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
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    na = sum(1 for c in report["checks"].values() if c["result"] == "na")
    print(f"Skeleton saved: {out} ({len(report['checks'])} checks, {na} prefilled na, {len(report['indicators'])} indicators, "
          f"{len(report['owner_checklist'])} owner items, {len(report['popular'])} popular)")
    if "geo" in report["modes"]:
        tpl = SKILL_DIR / "assets" / "prompt-tracking.csv"
        dest = out.parent / "prompt-tracking.csv"
        if tpl.exists() and not dest.exists():
            shutil.copy(tpl, dest)
    print("Fill result/score/evidence/note for every check, signal for indicators, site.profile.notes, site.summary and actions; then run verify_report.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
