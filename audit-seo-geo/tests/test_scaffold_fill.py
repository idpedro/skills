"""scaffold_report.py re-runs (merge, rubric hints, gated indicators) and fill_report.py (patch merge + verify)."""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DATA = SKILL_DIR / "tests" / "data"
SCRIPTS = SKILL_DIR / "scripts"
RUBRIC_MIN = DATA / "rubric_min.json"
REAL_RUBRIC = SKILL_DIR / "reference" / "rubric.json"
sys.path.insert(0, str(SCRIPTS))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


verify_mod = _load("verify_report")
scaffold_mod = _load("scaffold_report")
fill_mod = _load("fill_report")
RUBRIC = json.loads(RUBRIC_MIN.read_text(encoding="utf-8"))
EVIDENCE = {"target": "https://exemplo.com.br/", "site_overview": {"root_final_url": "https://exemplo.com.br/"},
            "sitemap": {"url_count": 12}, "pages_analyzed": [{}] * 10}


def build(mode="seo", ptype="portfolio", rubric=RUBRIC, features=()):
    return scaffold_mod.build_report(rubric, EVIDENCE, mode=mode, profile_type=ptype, ymyl=False, multilingual=False,
                                     site_name="Exemplo", language="pt-BR", today="2026-12-18", features=list(features))


def filled_portfolio():
    r = build("seo", "portfolio")
    r["site"]["summary"] = "Resumo escrito à mão."
    r["site"]["profile"]["notes"] = "Portfólio pessoal."
    r["checks"]["seo_title"].update(result="pass", score=1, evidence=[{"observed": "10 títulos únicos"}], note="Ok.")
    r["checks"]["seo_status_http"]["note"] = "Rascunho da nota."
    r["indicators"]["ind_conteudo_util"].update(signal="forte", evidence=[{"url": "u", "quote": "q"}])
    r["owner_checklist"]["own_gsc_cobertura"]["note"] = "Abrir o Search Console."
    r["popular"]["pop_meta_keywords"].update(result="pass", score=1, evidence=[{"observed": "ausente"}])
    r["actions"] = [{"id": "a1", "title": "x"}]
    r["strengths"] = [{"title": "s", "detail": "d", "check_ids": []}]
    return r


class RubricHints(unittest.TestCase):
    def test_each_check_carries_weight_exclusion_and_category(self):
        r = build("both")
        self.assertEqual(r["checks"]["seo_status_http"]["_rubric"], {"weight": 10, "exclusion": True, "category": "seo_acesso"})
        self.assertEqual(r["checks"]["seo_title"]["_rubric"], {"weight": 6, "exclusion": False, "category": "seo_conteudo"})
        self.assertEqual(r["checks"]["geo_ai_bots"]["_rubric"]["category"], "geo_acesso_ia")

    def test_inherited_gate_in_geo_only_points_to_its_seo_category(self):
        r = build("geo")
        self.assertEqual(r["checks"]["seo_status_http"]["_rubric"]["category"], "seo_acesso")

    def test_hints_do_not_trigger_verify_errors_or_warnings(self):
        r = build("seo")
        iss = verify_mod.verify(r, RUBRIC, None)
        self.assertFalse(any("_rubric" in e["path"] for e in iss.errors + iss.warnings))


class GatedIndicators(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rubric = json.loads(REAL_RUBRIC.read_text(encoding="utf-8"))

    def test_indicators_outside_the_profile_are_omitted(self):
        r = build("seo", "portfolio", rubric=self.rubric)
        self.assertIn("ind_portfolio", r["indicators"])
        self.assertIn("ind_substancia", r["indicators"])
        for iid in ("ind_reviews_produto", "ind_comparativos_saas", "ind_docs"):
            self.assertNotIn(iid, r["indicators"])
        saas = build("seo", "saas", rubric=self.rubric)
        self.assertIn("ind_comparativos_saas", saas["indicators"])
        self.assertNotIn("ind_portfolio", saas["indicators"])

    def test_verify_does_not_require_omitted_indicators(self):
        r = build("seo", "portfolio", rubric=self.rubric)
        iss = verify_mod.verify(r, self.rubric, None)
        self.assertFalse(any(e["path"].startswith("indicators.") and "missing" in e["message"] for e in iss.errors), iss.errors)


class ScaffoldMerge(unittest.TestCase):
    def test_filled_entries_survive_a_profile_change(self):
        old = filled_portfolio()
        new, summary = scaffold_mod.merge_reports(old, build("seo", "ecommerce"))
        self.assertEqual(new["checks"]["seo_title"]["result"], "pass")
        self.assertEqual(new["checks"]["seo_title"]["evidence"], [{"observed": "10 títulos únicos"}])
        self.assertEqual(new["checks"]["seo_status_http"]["note"], "Rascunho da nota.")
        self.assertEqual(new["indicators"]["ind_conteudo_util"]["signal"], "forte")
        self.assertEqual(new["owner_checklist"]["own_gsc_cobertura"]["note"], "Abrir o Search Console.")
        self.assertEqual(new["popular"]["pop_meta_keywords"]["result"], "pass")
        self.assertEqual(new["actions"], [{"id": "a1", "title": "x"}])
        self.assertEqual(len(new["strengths"]), 1)
        self.assertEqual(new["site"]["summary"], "Resumo escrito à mão.")
        self.assertEqual(new["site"]["profile"]["notes"], "Portfólio pessoal.")
        self.assertEqual(new["site"]["profile"]["type"], "ecommerce")
        # the check gated out for portfolio now applies: reopened for the filler
        self.assertIsNone(new["checks"]["seo_product_schema"]["result"])
        self.assertEqual(new["checks"]["seo_product_schema"]["note"], "")
        self.assertGreater(summary["kept"], 0)
        self.assertEqual(summary["added"], 1)
        self.assertEqual(summary["gated"], 0)

    def test_checks_gated_by_the_new_profile_are_prefilled_na(self):
        shop = build("seo", "ecommerce")
        shop["checks"]["seo_product_schema"].update(result="fail", score=0, evidence=[{"observed": "sem Product"}], note="Falta.")
        new, summary = scaffold_mod.merge_reports(shop, build("seo", "portfolio"))
        c = new["checks"]["seo_product_schema"]
        self.assertEqual((c["result"], c["score"], c["evidence"]), ("na", None, []))
        self.assertIn("Não se aplica ao perfil portfolio", c["note"])
        self.assertEqual(summary["gated"], 1)

    def test_new_mode_adds_entries_and_dropped_mode_removes_them(self):
        old = filled_portfolio()
        both, summary = scaffold_mod.merge_reports(old, build("both", "portfolio"))
        self.assertIn("geo_ai_bots", both["checks"])
        self.assertIn("ind_citabilidade", both["indicators"])
        self.assertEqual(both["checks"]["seo_title"]["result"], "pass")
        self.assertGreaterEqual(summary["added"], 4)
        geo, summary = scaffold_mod.merge_reports(both, build("geo", "portfolio"))
        self.assertNotIn("seo_title", geo["checks"])
        self.assertEqual(geo["modes"], ["geo"])
        self.assertGreater(summary["dropped"], 0)

    def test_stale_rubric_hint_is_refreshed(self):
        old = filled_portfolio()
        old["checks"]["seo_title"]["_rubric"] = {"weight": 1, "exclusion": True, "category": "x"}
        new, _ = scaffold_mod.merge_reports(old, build("seo", "portfolio"))
        self.assertEqual(new["checks"]["seo_title"]["_rubric"], {"weight": 6, "exclusion": False, "category": "seo_conteudo"})


class ScaffoldCli(unittest.TestCase):
    def run_cli(self, d, ptype, *extra):
        return subprocess.run([sys.executable, "-I", str(SCRIPTS / "scaffold_report.py"), d, "--mode", "seo",
                               "--profile-type", ptype, "--site-name", "Exemplo", "--rubric", str(RUBRIC_MIN), *extra],
                              capture_output=True, text=True)

    def test_rerun_merges_and_fresh_starts_over(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "evidence.json").write_text(json.dumps(EVIDENCE), encoding="utf-8")
            self.assertEqual(self.run_cli(d, "portfolio").returncode, 0)
            rp = Path(d) / "report.json"
            r = json.loads(rp.read_text(encoding="utf-8"))
            r["checks"]["seo_title"].update(result="pass", score=1, evidence=[{"observed": "ok"}])
            rp.write_text(json.dumps(r), encoding="utf-8")
            p = self.run_cli(d, "ecommerce")
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertRegex(p.stdout, r"kept \d+.*added 1.*gated 0")
            r = json.loads(rp.read_text(encoding="utf-8"))
            self.assertEqual(r["checks"]["seo_title"]["result"], "pass")
            p = self.run_cli(d, "ecommerce", "--fresh")
            self.assertEqual(p.returncode, 0, p.stderr)
            r = json.loads(rp.read_text(encoding="utf-8"))
            self.assertIsNone(r["checks"]["seo_title"]["result"])


def base_report():
    return json.loads((DATA / "report_pass.json").read_text(encoding="utf-8"))


class FillMerge(unittest.TestCase):
    def test_scalars_overwrite_and_lists_without_ids_replace(self):
        r = base_report()
        patch = {"site": {"summary": "Novo resumo."},
                 "checks": {"seo_title": {"note": "Nota nova.", "evidence": [{"observed": "9 títulos únicos"}]}}}
        out = fill_mod.apply_patch(r, patch)
        self.assertEqual(out["site"]["summary"], "Novo resumo.")
        self.assertEqual(out["site"]["name"], "Exemplo")
        self.assertEqual(out["checks"]["seo_title"]["note"], "Nota nova.")
        self.assertEqual(out["checks"]["seo_title"]["result"], "pass")
        self.assertEqual(out["checks"]["seo_title"]["evidence"], [{"observed": "9 títulos únicos"}])
        self.assertEqual(r["checks"]["seo_title"]["note"], "Cada página tem um título próprio.")  # input untouched

    def test_lists_keyed_by_id(self):
        r = base_report()
        patch = {"checks": [{"id": "seo_title", "note": "Via lista."}],
                 "indicators": [{"id": "ind_citabilidade", "note": "Ainda pouco."}],
                 "actions": [{"id": "a1", "effort": "alto"},
                             {"id": "a9", "mode": "seo", "title": "Nova"}]}
        out = fill_mod.apply_patch(r, patch)
        self.assertEqual(out["checks"]["seo_title"]["note"], "Via lista.")
        self.assertNotIn("id", out["checks"]["seo_title"])
        self.assertEqual(out["indicators"]["ind_citabilidade"]["note"], "Ainda pouco.")
        a1 = next(a for a in out["actions"] if a["id"] == "a1")
        self.assertEqual(a1["effort"], "alto")
        self.assertEqual(a1["check_ids"], r["actions"][0]["check_ids"])
        self.assertEqual(out["actions"][-1]["id"], "a9")
        self.assertEqual(len(out["actions"]), len(r["actions"]) + 1)

    def test_result_without_score_gets_the_matching_score(self):
        r = base_report()
        out = fill_mod.apply_patch(r, {"checks": {"seo_robots_blocks": {"result": "pass"},
                                                  "geo_ai_bots": {"result": "unverifiable"}}})
        self.assertEqual(out["checks"]["seo_robots_blocks"]["score"], 1)
        self.assertIsNone(out["checks"]["geo_ai_bots"]["score"])
        out = fill_mod.apply_patch(r, {"checks": {"seo_title": {"result": "partial", "score": 0.5}}})
        self.assertEqual(out["checks"]["seo_title"]["score"], 0.5)

    def test_underscore_keys_in_the_patch_are_ignored(self):
        r = base_report()
        r["checks"]["seo_title"]["_rubric"] = {"weight": 6}
        out = fill_mod.apply_patch(r, {"checks": {"seo_title": {"_rubric": {"weight": 99}, "note": "x"}}})
        self.assertEqual(out["checks"]["seo_title"]["_rubric"], {"weight": 6})

    def test_unknown_ids_are_errors_with_near_matches(self):
        r = base_report()
        with self.assertRaises(fill_mod.PatchError) as cm:
            fill_mod.apply_patch(r, {"checks": {"seo_titel": {"note": "x"}, "seo_robots_block": {"note": "y"}}})
        msg = str(cm.exception)
        self.assertIn("checks.seo_titel", msg)
        self.assertIn("seo_title", msg)
        self.assertIn("seo_robots_blocks", msg)
        with self.assertRaises(fill_mod.PatchError):
            fill_mod.apply_patch(r, {"indicators": [{"id": "ind_nope", "signal": "forte"}]})
        with self.assertRaises(fill_mod.PatchError):
            fill_mod.apply_patch(r, {"sumary": "x"})


class FillCli(unittest.TestCase):
    def run_cli(self, report, patch, stdin=False):
        with tempfile.TemporaryDirectory() as d:
            rp = Path(d) / "report.json"
            rp.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            cmd = [sys.executable, "-I", str(SCRIPTS / "fill_report.py"), str(rp), "--rubric", str(RUBRIC_MIN)]
            if stdin:
                p = subprocess.run(cmd + ["--patch-stdin"], input=json.dumps(patch), capture_output=True, text=True)
            else:
                pp = Path(d) / "patch.json"
                pp.write_text(json.dumps(patch, ensure_ascii=False), encoding="utf-8")
                p = subprocess.run(cmd + [str(pp)], capture_output=True, text=True)
            return p, json.loads(rp.read_text(encoding="utf-8"))

    def test_fills_a_scaffold_to_a_passing_report(self):
        sk = build("seo", "portfolio")
        filled = base_report()
        patch = {"site": {k: filled["site"][k] for k in ("summary", "scope")} | {"profile": {"notes": filled["site"]["profile"]["notes"]}},
                 "checks": [{"id": cid, **{k: v for k, v in filled["checks"][cid].items()}} for cid in sk["checks"]],
                 "indicators": {"ind_conteudo_util": filled["indicators"]["ind_conteudo_util"]},
                 "owner_checklist": {"own_gsc_cobertura": {"note": "Abrir Search Console → Páginas."}},
                 "popular": {"pop_meta_keywords": filled["popular"]["pop_meta_keywords"]},
                 "actions": [a for a in filled["actions"] if a["mode"] == "seo"],
                 "strengths": filled["strengths"], "methodology": filled["methodology"]}
        p, out = self.run_cli(sk, patch)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("0 error(s)", p.stdout)
        self.assertEqual(out["checks"]["seo_title"]["result"], "pass")
        self.assertIn("_rubric", out["checks"]["seo_title"])

    def test_exit_code_follows_verify(self):
        p, out = self.run_cli(base_report(), {"checks": {"seo_title": {"result": "partial", "score": 2}}}, stdin=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("checks.seo_title.score", p.stdout)
        self.assertEqual(out["checks"]["seo_title"]["score"], 2)  # written, then verified

    def test_unknown_id_aborts_without_writing(self):
        p, out = self.run_cli(base_report(), {"checks": {"seo_titel": {"note": "x"}}})
        self.assertEqual(p.returncode, 2)
        self.assertIn("seo_title", p.stderr)
        self.assertEqual(out, base_report())


if __name__ == "__main__":
    unittest.main()
