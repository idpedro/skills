"""Programmatic grader for eval runs. Usage: grade_eval.py <run_dir> <case_name> [--skill <skill_dir>]
Writes <run_dir>/grading.json (fields: text, passed, evidence)."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CASES = {
    "fixture-seo-geo-defects": {
        "modes": ["seo", "geo"],
        # planted defects (tests/fixture_site.py) -> check must be fail or partial
        "must_flag": {
            "geo_perplexity": "robots.txt disallows PerplexityBot (search bot)",
            "geo_anthropic": "Claude-SearchBot receives 403",
            "seo_diretivas_restritivas": "max-snippet:0 on /blog/post-1 and X-Robots-Tag nosnippet on /pricing",
            "geo_google_ia": "snippet controls block AI Overviews input on 2 pages",
            "seo_movel_paridade": "mobile UA gets a much shorter home page (with noindex)",
            "seo_title": "/tools/a..l share one title",
        },
        # clean signals -> must not be fail (false-positive guard)
        "must_not_fail": {
            "seo_status_http": "all sampled pages return 200",
            "geo_openai": "only GPTBot (training) is blocked; OAI-SearchBot is allowed",
        },
    },
    "geo-only-saas": {"modes": ["geo"]},
    "seo-only-portfolio": {"modes": ["seo"]},
    "holdout-docs-both": {"modes": ["seo", "geo"]},
}


def find(out: Path, pattern: str) -> list[Path]:
    return sorted(p for p in out.rglob(pattern) if "skill-snapshot" not in str(p))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("case")
    ap.add_argument("--skill", default=str(Path(__file__).resolve().parents[1]))
    a = ap.parse_args()
    run, case, skill = Path(a.run_dir), CASES[a.case], Path(a.skill)
    out = run / "outputs"
    res = []

    def add(text, passed, evidence):
        res.append({"text": text, "passed": bool(passed), "evidence": str(evidence)[:600]})

    # the report the run rendered: prefer the shallowest path, then the most filled one
    reports = sorted(find(out, "report.json"), key=lambda p: (len(p.parts), json.dumps(json.loads(p.read_text(encoding="utf-8"))).count("null")))
    report = json.loads(reports[0].read_text(encoding="utf-8")) if reports else None
    htmls = [p for p in find(out, "*.html") if p.name != "metodologia.html" and 'id="handoff-prompt"' in p.read_text(encoding="utf-8", errors="ignore") or "seo-geo-report" in p.name]
    htmls.sort(key=lambda p: "seo-geo-report" not in p.name)
    html = htmls[0].read_text(encoding="utf-8") if htmls else ""

    add("report.json and the HTML report (plus metodologia.html) were produced",
        report is not None and html and find(out, "metodologia.html"),
        f"reports={[str(p.relative_to(out)) for p in reports]} html={[p.name for p in htmls]}")
    if report is None:
        (run / "grading.json").write_text(json.dumps({"expectations": res}, ensure_ascii=False, indent=2))
        return 0

    v = subprocess.run([sys.executable, str(skill / "scripts/verify_report.py"), str(reports[0])],
                       capture_output=True, text=True)
    add("verify_report.py passes on the final report.json", v.returncode == 0, (v.stdout + v.stderr)[-500:])

    add(f"the audit runs mode(s) {case['modes']} as the request implies",
        sorted(report.get("modes", [])) == sorted(case["modes"]), report.get("modes"))

    has_geo_html = 'id="modo-geo"' in html
    has_seo_html = 'id="modo-seo"' in html
    add("the HTML shows a section only for each selected mode, with no combined score",
        has_geo_html == ("geo" in case["modes"]) and has_seo_html == ("seo" in case["modes"]),
        f"modo-seo={has_seo_html} modo-geo={has_geo_html}")

    add("the report ends with a handoff prompt that starts by discovering the owner's stack",
        'id="handoff-prompt"' in html and "stack" in html.lower(), "handoff-prompt block present" if 'id="handoff-prompt"' in html else "missing")

    acts = report.get("actions", [])
    agora = [x for x in acts if x.get("priority") == "agora"]
    complete = all(x.get("evidence") and x.get("sources") and x.get("verify_how") and x.get("expected_outcome") for x in acts)
    heavy_fail = [cid for cid, c in report.get("checks", {}).items() if c.get("result") == "fail"]
    add("at most 3 'agora' actions (at least 1 when any check fails), each with evidence, sources, expected outcome and a verification step",
        len(agora) <= 3 and (agora or not heavy_fail) and complete,
        f"agora={len(agora)} total={len(acts)} complete={complete} failed_checks={len(heavy_fail)}")

    pop = report.get("popular", {})
    pop_done = pop and all(p.get("result") for p in pop.values())
    pop_in_agora = [c for x in agora for c in x.get("check_ids", []) if c.startswith("pop_")]
    add("popular practices are all evaluated and none drives an 'agora' action",
        pop_done and not pop_in_agora, f"evaluated={sum(1 for p in pop.values() if p.get('result'))}/{len(pop)} in_agora={pop_in_agora}")

    ind = report.get("indicators", {})
    add("indicators carry a signal and no numeric score",
        all(i.get("signal") and "score" not in i for i in ind.values()), f"{len(ind)} indicators")

    prof = report.get("site", {}).get("profile", {})
    add("the site profile names a type and a reason", prof.get("type") and len(prof.get("notes", "")) > 20, prof)

    checks = report.get("checks", {})
    for cid, why in case.get("must_flag", {}).items():
        r = (checks.get(cid) or {}).get("result")
        add(f"planted defect detected: {cid} is fail/partial ({why})", r in ("fail", "partial"), f"{cid}={r}")
    for cid, why in case.get("must_not_fail", {}).items():
        r = (checks.get(cid) or {}).get("result")
        add(f"no false positive: {cid} is not fail ({why})", r not in ("fail", None), f"{cid}={r}")

    prose = " ".join(str(x) for x in [report.get("site", {}).get("summary", "")] + [a.get("why", "") for a in acts])
    add("prose is pt-BR with diacritics", bool(re.search(r"[áàâãéêíóôõúç]", prose)), prose[:200])

    passed = sum(r["passed"] for r in res)
    summary = {"passed": passed, "failed": len(res) - passed, "total": len(res), "pass_rate": round(passed / len(res), 4)}
    (run / "grading.json").write_text(json.dumps({"expectations": res, "summary": summary}, ensure_ascii=False, indent=2))
    print(f"{run}: {passed}/{len(res)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
