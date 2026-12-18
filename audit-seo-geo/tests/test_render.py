"""Renderer tests (report.json v3, rubric.json v3).

Built against the fixtures in tests/data/render_*.json, so they do not depend on
the production rubric. Run:
  cd ~/.agents/skills/audit-seo-geo && python3 -m unittest tests.test_render -v
"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(os.environ.get("SKILL_DIR", Path(__file__).resolve().parent.parent))
RENDER = SKILL_DIR / "scripts" / "render_report.py"
VERIFY = SKILL_DIR / "scripts" / "verify_report.py"
DATA = Path(__file__).resolve().parent / "data"
RUBRIC_PATH = DATA / "render_rubric.json"
SOURCES_PATH = DATA / "render_sources.json"
REPORT_PATH = DATA / "render_report.json"


def load_render():
    spec = importlib.util.spec_from_file_location("render_report", RENDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


R = load_render()


def rubric():
    return json.loads(RUBRIC_PATH.read_text(encoding="utf-8"))


def sources():
    return json.loads(SOURCES_PATH.read_text(encoding="utf-8"))


def report():
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def seo_only(rep):
    rep = copy.deepcopy(rep)
    rep["modes"] = ["seo"]
    rep["site"]["summary"] = "O site é rastreável e indexável; falta tornar o hreflang recíproco."
    for cid in [c for c in rep["checks"] if c.startswith("geo_")]:
        del rep["checks"][cid]
    rep["indicators"] = {k: v for k, v in rep["indicators"].items() if k != "ind_respostas_diretas"}
    rep["actions"] = [a for a in rep["actions"] if a["mode"] == "seo"]
    return rep


def render(rep, tmp: Path, *extra, skip_verify=True):
    rp = tmp / "report.json"
    rp.write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
    out = tmp / "report.html"
    cmd = [sys.executable, str(RENDER), str(rp), "--out", str(out),
           "--rubric", str(RUBRIC_PATH), "--sources", str(SOURCES_PATH), *extra]
    if skip_verify:
        cmd.append("--skip-verify")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    html = out.read_text(encoding="utf-8") if out.exists() else ""
    meth = tmp / "metodologia.html"
    mhtml = meth.read_text(encoding="utf-8") if meth.exists() else ""
    return proc, html, mhtml


class ScoreMath(unittest.TestCase):
    def setUp(self):
        self.model = R.compute(report(), rubric())

    def cat(self, mode, cid):
        return next(c for c in self.model["modes"][mode]["categories"] if c["id"] == cid)

    def test_weighted_category_with_partial(self):
        # seo_acesso: 10*1 + 9*1 + 6*0.5 + 3*0 = 22 over 28 -> 78.57 -> 79
        self.assertEqual(self.cat("seo", "seo_acesso")["score"], 79)

    def test_na_and_unverifiable_are_left_out(self):
        # seo_sd_article is na (portfolio), seo_links unverifiable: both drop out
        self.assertEqual(self.cat("seo", "seo_aparencia")["score"], 100)
        self.assertEqual(self.cat("seo", "seo_conteudo")["score"], 100)

    def test_mode_score_is_weighted_mean_of_categories(self):
        # (79*30 + 100*20 + 100*15) / 65 = 90.3 -> 90
        seo = self.model["modes"]["seo"]
        self.assertEqual(seo["score"], 90)
        self.assertEqual(seo["band"], "bom")
        self.assertFalse(seo["blocked"])

    def test_exclusion_failure_caps_category_at_49(self):
        acesso = self.cat("geo", "geo_acesso")
        # raw: (10 + 9 + 0 + 7) / 35 = 74.3 -> capped
        self.assertEqual(acesso["raw_score"], 74)
        self.assertEqual(acesso["score"], 49)
        self.assertTrue(acesso["capped"])
        self.assertTrue(self.model["modes"]["geo"]["blocked"])

    def test_inherited_checks_use_the_seo_result(self):
        # geo_extracao: seo_snippet (inherited, 8*1) + geo_sem_js 6*0.5 over 14 -> 79
        self.assertEqual(self.cat("geo", "geo_extracao")["score"], 79)
        # GEO raw = (49*40 + 79*20) / 60 = 59, but a failed exclusion check caps the mode too:
        # a site that cannot be fetched or indexed must never read "precisa melhorar".
        self.assertEqual(self.model["modes"]["geo"]["raw_score"], 59)
        self.assertEqual(self.model["modes"]["geo"]["score"], 49)
        self.assertEqual(self.model["modes"]["geo"]["band"], "ruim")
        self.assertEqual(self.model["modes"]["geo"]["band"], "ruim")

    def test_partial_failure_does_not_cap(self):
        rep = report()
        rep["checks"]["seo_robots"].update(result="partial", score=0.5)
        cat = next(c for c in R.compute(rep, rubric())["modes"]["seo"]["categories"] if c["id"] == "seo_acesso")
        self.assertFalse(cat["capped"])

    def test_coverage(self):
        seo = self.model["modes"]["seo"]
        # applicable 54 (sd_article is na), scored 49 (seo_links unverifiable, weight 5)
        self.assertAlmostEqual(seo["coverage"], 49 / 54, places=4)
        self.assertFalse(seo["provisional"])

    def test_low_coverage_marks_provisional(self):
        rep = report()
        for cid in ("seo_status_http", "seo_robots", "seo_snippet", "seo_html_bruto"):
            rep["checks"][cid].update(result="unverifiable", score=None)
        seo = R.compute(rep, rubric())["modes"]["seo"]
        self.assertLess(seo["coverage"], 0.7)
        self.assertTrue(seo["provisional"])

    def test_conditional_check_outside_profile_is_na(self):
        rep = report()
        rep["site"]["profile"]["multilingual"] = False
        rep["checks"]["seo_hreflang"].update(result="fail", score=0)
        cat = next(c for c in R.compute(rep, rubric())["modes"]["seo"]["categories"] if c["id"] == "seo_acesso")
        # hreflang no longer applies: (10 + 9 + 3) / 25 = 88
        self.assertEqual(cat["score"], 88)

    def test_bands(self):
        bands = rubric()["scale"]["bands"]
        self.assertEqual(R.band_for(49, bands), "ruim")
        self.assertEqual(R.band_for(50, bands), "precisa melhorar")
        self.assertEqual(R.band_for(89, bands), "precisa melhorar")
        self.assertEqual(R.band_for(90, bands), "bom")
        self.assertIsNone(R.band_for(None, bands))


class PopularIsolation(unittest.TestCase):
    def test_popular_has_its_own_score(self):
        pop = R.compute(report(), rubric())["popular"]
        self.assertEqual(pop["score"], 50)  # (0 + 1 + 0.5) / 3

    def test_popular_never_moves_mode_scores(self):
        base = R.compute(report(), rubric())
        for result, score in (("pass", 1), ("fail", 0)):
            rep = report()
            for item in rep["popular"].values():
                item.update(result=result, score=score)
            model = R.compute(rep, rubric())
            for mode in ("seo", "geo"):
                self.assertEqual(model["modes"][mode]["score"], base["modes"][mode]["score"])
                self.assertEqual(model["modes"][mode]["coverage"], base["modes"][mode]["coverage"])

    def test_popular_section_says_it_is_not_scored(self):
        with tempfile.TemporaryDirectory() as t:
            proc, html, _ = render(report(), Path(t))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("não entra na nota", html)
            for item in rubric()["popular"]["checks"]:
                self.assertIn(R.esc(item["why_not_scored"]), html)


class Rendering(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_renders_report_and_methodology(self):
        proc, html, mhtml = render(report(), self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('id="modo-seo"', html)
        self.assertIn('id="modo-geo"', html)
        self.assertIn('href="metodologia.html"', html)
        self.assertIn("Bloqueio", html)
        self.assertIn("Lighthouse", mhtml)  # explains where the model comes from
        self.assertIn("49", mhtml)

    def test_mode_scope_label_under_gauge(self):
        # the GEO score measures access and eligibility, not citations: the label says so next to the number
        _, html, _ = render(report(), self.dir)
        self.assertIn('class="mode-scope"', html)
        self.assertIn("mede acesso e elegibilidade", html)

    def test_real_rubric_labels_geo_scope(self):
        real = json.loads((SKILL_DIR / "reference" / "rubric.json").read_text(encoding="utf-8"))
        self.assertIn("acesso e elegibilidade", real["modes"]["geo"].get("scope_label", ""))

    def test_no_combined_score(self):
        _, html, _ = render(report(), self.dir)
        self.assertNotIn("Nota geral", html)
        self.assertEqual(len(re.findall(r'class="gauge gauge-mode', html)), 2)

    def test_seo_only_has_no_geo_section(self):
        proc, html, _ = render(seo_only(report()), self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('id="modo-seo"', html)
        self.assertNotIn('id="modo-geo"', html)
        self.assertNotIn("geo_acesso", html)
        self.assertNotIn("OAI-SearchBot", html)
        self.assertNotIn("Respostas diretas", html)
        self.assertNotIn("Bing Webmaster Tools", html)

    def test_every_gauge_has_a_text_alternative(self):
        _, html, _ = render(report(), self.dir)
        gauges = re.findall(r'<svg[^>]*class="gauge-svg"[^>]*>', html)
        self.assertGreater(len(gauges), 5)
        for g in gauges:
            self.assertIn('aria-hidden="true"', g)
        labels = re.findall(r'<div class="gauge[^"]*"[^>]*role="img"[^>]*aria-label="([^"]+)"', html)
        self.assertEqual(len(labels), len(gauges))
        for label in labels:
            self.assertRegex(label, r"\d+ de 100|sem nota")

    def test_audits_grouped_by_result(self):
        _, html, _ = render(report(), self.dir)
        for label in ("Falhou", "Parcial", "Passou", "Não se aplica", "Não verificável"):
            self.assertIn(label, html)
        self.assertIn("<details", html)

    def test_source_links_resolve(self):
        _, html, mhtml = render(report(), self.dir)
        src = sources()
        for action in report()["actions"]:
            for key in action["sources"]:
                self.assertIn(f'href="{R.esc(src[key]["url"])}"', html)
        self.assertIn(R.esc(src["AH-LLMS"]["url"]), html)
        self.assertIn(R.esc(src["G-HTTP"]["url"]), mhtml)

    def test_unknown_source_key_renders_without_link(self):
        rep = report()
        rep["actions"][0]["sources"] = ["NOPE-KEY"]
        _, html, _ = render(rep, self.dir)
        self.assertIn("NOPE-KEY", html)
        self.assertNotIn('href="NOPE-KEY"', html)

    def test_sources_list_shape_accepted(self):
        as_list = [{"key": k, **v} for k, v in sources().items()]
        self.assertEqual(R.normalize_sources(as_list)["G-HREF"]["url"], sources()["G-HREF"]["url"])
        self.assertEqual(R.normalize_sources({"sources": sources()})["G-HREF"]["url"], sources()["G-HREF"]["url"])

    def test_user_text_is_escaped(self):
        rep = report()
        rep["site"]["name"] = '<script>alert("x")</script>'
        rep["site"]["summary"] = 'Resumo com <img src=x onerror=alert(1)> & "aspas".'
        rep["checks"]["seo_canonical"]["note"] = "<b>negrito</b>"
        rep["actions"][0]["title"] = "Título <iframe>"
        rep["actions"][0]["evidence"][0]["url"] = "javascript:alert(1)"
        proc, html, _ = render(rep, self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn('<script>alert("x")', html)
        self.assertNotIn("<img src=x", html)
        self.assertNotIn("<b>negrito</b>", html)
        self.assertNotIn("<iframe>", html)
        self.assertNotIn('href="javascript:', html)
        self.assertIn("&lt;script&gt;", html)

    def test_self_contained(self):
        _, html, mhtml = render(report(), self.dir)
        for doc in (html, mhtml):
            self.assertNotRegex(doc, r'<link[^>]+href="https?:')
            self.assertNotRegex(doc, r"<script[^>]+src=")
            self.assertNotIn("@import", doc)
            faces = re.findall(r"@font-face\{[^}]*\}", doc)
            self.assertEqual(len(faces), 2)
            for face in faces:
                self.assertIn("url(data:font/woff2;base64,", face)
            self.assertNotRegex(doc, r"url\(['\"]?https?:")

    def test_landmarks_and_heading_order(self):
        _, html, mhtml = render(report(), self.dir)
        for doc in (html, mhtml):
            self.assertIn('<html lang="pt-BR">', doc)
            self.assertIn("<main", doc)
            self.assertIn("<header", doc)
            self.assertIn("<footer", doc)
            self.assertEqual(doc.count("<h1"), 1)
            levels = [int(x) for x in re.findall(r"<h([1-6])", doc)]
            for prev, cur in zip(levels, levels[1:]):
                self.assertLessEqual(cur, prev + 1, f"heading jumps h{prev} -> h{cur}")

    def test_print_stylesheet_and_viewport(self):
        _, html, _ = render(report(), self.dir)
        self.assertIn("@media print", html)
        self.assertIn('name="viewport"', html)

    def test_report_without_actions_still_renders(self):
        rep = report()
        rep["actions"] = []
        proc, html, _ = render(rep, self.dir)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('id="handoff-prompt"', html)


class HandoffPrompt(unittest.TestCase):
    def setUp(self):
        self.rep = report()
        self.text = R.handoff_prompt(self.rep, R.compute(self.rep, rubric()), sources())

    def test_stack_discovery_comes_first(self):
        disc = self.text.find("descubra a stack")
        self.assertGreater(disc, -1)
        first_action = min(self.text.find(a["title"]) for a in self.rep["actions"])
        self.assertLess(disc, first_action)
        for word in ("framework", "robots.txt", "sitemap", "SSR", "CDN"):
            self.assertIn(word, self.text)

    def test_contains_every_agora_action_in_order(self):
        agora = [a for a in self.rep["actions"] if a["priority"] == "agora"]
        positions = [self.text.find(a["title"]) for a in agora]
        self.assertTrue(all(p > -1 for p in positions))
        self.assertEqual(positions, sorted(positions))
        for a in agora:
            self.assertIn(a["verify_how"], self.text)
            self.assertIn(a["expected_outcome"], self.text)
            self.assertIn(a["evidence"][0]["observed"], self.text)

    def test_depois_actions_follow_agora(self):
        agora_last = max(self.text.find(a["title"]) for a in self.rep["actions"] if a["priority"] == "agora")
        for a in (a for a in self.rep["actions"] if a["priority"] == "depois"):
            self.assertGreater(self.text.find(a["title"]), agora_last)

    def test_source_urls_and_guardrails(self):
        self.assertIn(sources()["OAI-BOTS"]["url"], self.text)
        self.assertIn("Práticas populares", self.text)
        self.assertIn("passou", self.text.lower())
        self.assertIn(self.rep["site"]["url"], self.text)
        self.assertIn(self.rep["site"]["audited_at"], self.text)

    def test_deterministic(self):
        again = R.handoff_prompt(self.rep, R.compute(self.rep, rubric()), sources())
        self.assertEqual(self.text, again)

    def test_english_report_gets_english_prompt(self):
        rep = report()
        rep["site"]["language"] = "en"
        text = R.handoff_prompt(rep, R.compute(rep, rubric()), sources())
        self.assertIn("discover the stack", text)
        self.assertNotIn("descubra a stack", text)

    def test_prompt_in_pre_with_copy_button(self):
        with tempfile.TemporaryDirectory() as t:
            _, html, _ = render(report(), Path(t))
        m = re.search(r'<pre[^>]*id="handoff-prompt"[^>]*>(.*?)</pre>', html, re.S)
        self.assertIsNotNone(m)
        self.assertIn(R.esc(self.rep["actions"][0]["title"]), m.group(1))
        self.assertRegex(html, r'<button[^>]*data-copy="handoff-prompt"')


class BothModeAction(unittest.TestCase):
    def rep(self):
        rep = report()
        a1 = next(a for a in rep["actions"] if a["id"] == "a1")
        a1.update(mode="both", check_ids=["geo_oai_searchbot", "seo_canonical"])
        return rep

    def test_html_shows_it_once_labelled_for_both_modes(self):
        rep = self.rep()
        with tempfile.TemporaryDirectory() as t:
            _, html, _ = render(rep, Path(t))
        title = R.esc(rep["actions"][0]["title"])
        self.assertEqual(html.count(f'id="acao-a1"'), 1)
        art = re.search(r'<article[^>]*id="acao-a1".*?</article>', html, re.S).group(0)
        self.assertIn("SEO + GEO", art)
        self.assertIn(title, art)

    def test_handoff_names_both_modes(self):
        rep = self.rep()
        text = R.handoff_prompt(rep, R.compute(rep, rubric()), sources())
        self.assertIn("SEO + GEO", text)
        self.assertNotIn("BOTH", text)


@unittest.skipUnless(VERIFY.exists(), "verify_report.py not written yet")
class VerifyGate(unittest.TestCase):
    def test_refuses_to_render_when_verify_fails(self):
        rep = report()
        del rep["checks"]["seo_robots"]
        with tempfile.TemporaryDirectory() as t:
            proc, html, _ = render(rep, Path(t), skip_verify=False)
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(html, "")


if __name__ == "__main__":
    unittest.main()


class HundredMeansEverythingPassed(unittest.TestCase):
    """A partial result must never round up to a displayed 100."""

    def all_pass(self):
        rep = report()
        for c in rep["checks"].values():
            if c["result"] != "na":
                c.update(result="pass", score=1)
        for p in rep["popular"].values():
            p.update(result="pass", score=1)
        return rep

    def cat(self, model, mode, cid):
        return next(c for c in model["modes"][mode]["categories"] if c["id"] == cid)

    def test_all_pass_shows_100(self):
        m = R.compute(self.all_pass(), rubric())
        self.assertEqual(self.cat(m, "seo", "seo_conteudo")["score"], 100)
        self.assertEqual(m["modes"]["seo"]["score"], 100)
        self.assertEqual(m["popular"]["score"], 100)

    def test_partial_that_rounds_to_100_shows_99(self):
        rep = self.all_pass()
        # seo_conteudo: (7 + 5*0.99) / 12 = 99.58 -> would round to 100
        rep["checks"]["seo_links"].update(result="partial", score=0.99)
        rep["popular"]["pop_howto"].update(result="partial", score=0.99)
        m = R.compute(rep, rubric())
        self.assertEqual(self.cat(m, "seo", "seo_conteudo")["score"], 99)
        # mode: (100*30 + 100*20 + 99*15) / 65 = 99.77 -> would round to 100
        self.assertEqual(m["modes"]["seo"]["score"], 99)
        self.assertEqual(m["popular"]["score"], 99)

    def test_unverifiable_does_not_block_100(self):
        rep = self.all_pass()
        rep["checks"]["seo_links"].update(result="unverifiable", score=None)
        m = R.compute(rep, rubric())
        self.assertEqual(self.cat(m, "seo", "seo_conteudo")["score"], 100)

    def test_exclusion_cap_still_49(self):
        rep = self.all_pass()
        rep["checks"]["seo_robots"].update(result="fail", score=0)
        m = R.compute(rep, rubric())
        self.assertEqual(self.cat(m, "seo", "seo_acesso")["score"], 49)
        self.assertEqual(m["modes"]["seo"]["score"], 49)

    def test_underscore_hints_do_not_change_scores(self):
        base = R.compute(report(), rubric())
        rep = report()
        rep["_comment"] = "x"
        for c in rep["checks"].values():
            c["_rubric"] = {"weight": 1, "exclusion": False, "category": "x"}
        m = R.compute(rep, rubric())
        for mode in ("seo", "geo"):
            self.assertEqual(m["modes"][mode]["score"], base["modes"][mode]["score"])


class ApplicableHonoursFeatures(unittest.TestCase):
    """render must gate items by applies_when exactly like verify does."""

    def test_applies_when_requires_feature(self):
        R = load_render()
        item = {"applies_to": ["all"], "applies_when": "has_video"}
        self.assertFalse(R.applicable(item, {"type": "blog", "features": []}))
        self.assertTrue(R.applicable(item, {"type": "blog", "features": ["has_video"]}))

    def test_type_and_flags_still_work(self):
        R = load_render()
        self.assertTrue(R.applicable({"applies_to": ["docs"]}, {"type": "docs"}))
        self.assertFalse(R.applicable({"applies_to": ["docs"]}, {"type": "blog"}))
        self.assertTrue(R.applicable({"applies_to": ["ymyl"]}, {"type": "blog", "ymyl": True}))
