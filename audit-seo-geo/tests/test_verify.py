"""verify_report.py (10 rules) and scaffold_report.py tests, against tests/data/rubric_min.json."""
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
sys.path.insert(0, str(SCRIPTS))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


verify_mod = _load("verify_report")
scaffold_mod = _load("scaffold_report")
RUBRIC = json.loads((DATA / "rubric_min.json").read_text(encoding="utf-8"))
SOURCES = verify_mod.known_sources(RUBRIC, DATA / "rubric_min.json")


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def rules_of(report):
    iss = verify_mod.verify(report, RUBRIC, SOURCES)
    return {e["rule"] for e in iss.errors}, iss


class VerifyRules(unittest.TestCase):
    def test_pass_fixture_is_clean(self):
        rules, iss = rules_of(load("report_pass.json"))
        self.assertEqual(rules, set(), iss.errors)

    def _assert_rule(self, fixture, rule):
        rules, iss = rules_of(load(fixture))
        self.assertIn(rule, rules, iss.errors)
        for e in iss.errors:
            self.assertTrue(e["path"] and e["fix"], e)

    def test_r1_missing_check(self):
        self._assert_rule("report_r1_missing_check.json", 1)

    def test_r2_score_matches_result(self):
        self._assert_rule("report_r2_score_mismatch.json", 2)

    def test_r3_evidence_required(self):
        self._assert_rule("report_r3_no_evidence.json", 3)

    def test_r4_conditional_must_be_na(self):
        self._assert_rule("report_r4_conditional_not_na.json", 4)

    def test_r5_popular_never_agora(self):
        self._assert_rule("report_r5_popular_agora.json", 5)

    def test_r5_indicator_with_score(self):
        r = load("report_pass.json")
        r["indicators"]["ind_conteudo_util"]["score"] = 0.5
        self.assertIn(5, rules_of(r)[0])

    def test_r6_heavy_fail_needs_action(self):
        self._assert_rule("report_r6_heavy_fail_no_action.json", 6)

    def test_r7_action_fields(self):
        self._assert_rule("report_r7_action_incomplete.json", 7)

    def test_r8_max_three_agora(self):
        self._assert_rule("report_r8_too_many_agora.json", 8)

    def test_r9_diacritics_fixture(self):
        self._assert_rule("report_r9_no_diacritics.json", 9)

    def test_r10_mode_leak(self):
        self._assert_rule("report_r10_mode_leak.json", 10)

    def test_na_with_null_score_and_no_evidence_is_valid(self):
        r = load("report_pass.json")
        self.assertEqual(r["checks"]["seo_product_schema"]["evidence"], [])
        self.assertEqual(rules_of(r)[0], set())

    def test_geo_only_requires_inherited_gate(self):
        r = load("report_pass.json")
        r["modes"] = ["geo"]
        for k in ("seo_robots_blocks", "seo_title", "seo_product_schema"):
            r["checks"].pop(k)
        r["indicators"].pop("ind_conteudo_util")
        r["owner_checklist"].pop("own_gsc_cobertura")
        r["popular"].pop("pop_meta_keywords")
        r["actions"] = [a for a in r["actions"] if a["mode"] == "geo"]
        rules, iss = rules_of(r)
        self.assertEqual(rules, set(), iss.errors)
        r["checks"].pop("seo_status_http")
        self.assertIn(1, rules_of(r)[0])


class Diacritics(unittest.TestCase):
    def _report(self, text, lang="pt-BR"):
        r = load("report_pass.json")
        r["site"]["language"] = lang
        r["site"]["summary"] = text
        return r

    def test_normal_prose_passes(self):
        text = "O site responde bem e os títulos são únicos. A página inicial não bloqueia rastreadores, e o conteúdo está acessível. " * 4
        self.assertNotIn(9, rules_of(self._report(text))[0])

    def test_stripped_prose_fails(self):
        text = "O site responde bem e os titulos sao unicos. A pagina inicial nao bloqueia rastreadores, e o conteudo esta acessivel. " * 4
        self.assertIn(9, rules_of(self._report(text))[0])

    def test_long_prose_without_any_accent_fails(self):
        text = "Texto longo sem acento algum mas sem palavras da lista proibida aqui. " * 12
        self.assertTrue(verify_mod.diacritics_problems([text]))

    def test_urls_code_and_ids_are_ignored(self):
        r = self._report("A home responde com 200 e o código está certo. Veja https://exemplo.com.br/pagina/conteudo e `nao_pagina` em seo_conteudo_pagina, arquivo /conteudo/nao.html.")
        self.assertNotIn(9, rules_of(r)[0], rules_of(r)[1].errors)

    def test_non_pt_language_is_not_checked(self):
        text = "Plain english text without accents. " * 20 + "nao pagina"
        self.assertNotIn(9, rules_of(self._report(text, "en"))[0])


class Cli(unittest.TestCase):
    def run_cli(self, fixture):
        return subprocess.run([sys.executable, "-I", str(SCRIPTS / "verify_report.py"), str(DATA / fixture),
                               "--rubric", str(DATA / "rubric_min.json")], capture_output=True, text=True)

    def test_exit_codes_and_messages(self):
        ok = self.run_cli("report_pass.json")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = self.run_cli("report_r2_score_mismatch.json")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("checks.seo_title.score", bad.stdout)
        self.assertIn("fix:", bad.stdout)

    def test_warnings_do_not_fail(self):
        r = load("report_pass.json")
        r["checks"]["seo_title"].update(result="na", score=None, evidence=[], note="")
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertEqual(iss.errors, [])
        self.assertTrue(iss.warnings)


class Scaffold(unittest.TestCase):
    EVIDENCE = {"target": "https://exemplo.com.br/", "site_overview": {"root_final_url": "https://exemplo.com.br/", "primary_entity_names": ["Exemplo"]},
                "sitemap": {"url_count": 12}, "pages_analyzed": [{}] * 10}

    def build(self, mode, ptype, **kw):
        return scaffold_mod.build_report(RUBRIC, self.EVIDENCE, mode=mode, profile_type=ptype, ymyl=kw.get("ymyl", False),
                                         multilingual=kw.get("multilingual", False), site_name="Exemplo", language="pt-BR", today="2026-12-18")

    def test_mode_filtering(self):
        seo = self.build("seo", "portfolio")
        self.assertEqual(set(seo["checks"]), {"seo_status_http", "seo_robots_blocks", "seo_title", "seo_product_schema"})
        self.assertEqual(set(seo["indicators"]), {"ind_conteudo_util"})
        self.assertEqual(set(seo["owner_checklist"]), {"own_gsc_cobertura"})
        self.assertEqual(set(seo["popular"]), {"pop_meta_keywords"})
        geo = self.build("geo", "portfolio")
        self.assertEqual(set(geo["checks"]), {"seo_status_http", "geo_ai_bots"})
        self.assertEqual(set(geo["indicators"]), {"ind_citabilidade"})
        self.assertEqual(set(geo["popular"]), {"pop_llms_txt"})
        both = self.build("both", "portfolio")
        self.assertEqual(len(both["checks"]), 5)
        self.assertEqual(both["modes"], ["seo", "geo"])
        self.assertEqual(both["actions"], [])
        self.assertEqual(both["schema"], 3)

    def test_profile_based_na(self):
        r = self.build("seo", "portfolio")
        c = r["checks"]["seo_product_schema"]
        self.assertEqual((c["result"], c["score"]), ("na", None))
        self.assertIn("portfolio", c["note"])
        self.assertIsNone(r["checks"]["seo_title"]["result"])
        shop = self.build("seo", "ecommerce")
        self.assertIsNone(shop["checks"]["seo_product_schema"]["result"])

    def test_inherited_gates_referenced_not_duplicated(self):
        both = self.build("both", "portfolio")
        self.assertEqual(list(both["checks"]).count("seo_status_http"), 1)
        self.assertFalse(any(k.startswith("geo_status") for k in both["checks"]))
        geo = self.build("geo", "portfolio")
        self.assertIn("seo_status_http", geo["checks"])

    def test_filled_scaffold_verifies(self):
        r = self.build("both", "portfolio")
        self.assertTrue(any(e["path"].endswith(".result") for e in verify_mod.verify(r, RUBRIC, SOURCES).errors))

    def test_cli_writes_report(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "evidence.json").write_text(json.dumps(self.EVIDENCE), encoding="utf-8")
            p = subprocess.run([sys.executable, "-I", str(SCRIPTS / "scaffold_report.py"), d, "--mode", "geo", "--profile-type", "blog",
                                "--ymyl", "--site-name", "Exemplo", "--rubric", str(DATA / "rubric_min.json")], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            r = json.loads((Path(d) / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(r["modes"], ["geo"])
            self.assertTrue(r["site"]["profile"]["ymyl"])
            self.assertEqual(r["site"]["name"], "Exemplo")


def _both_action(check_ids, **kw):
    a = load("report_pass.json")["actions"][0]
    a = {**a, "id": "ab", "mode": "both", "check_ids": check_ids, "priority": "depois"}
    a.update(kw)
    return a


class BothModeActions(unittest.TestCase):
    def test_both_accepted_when_check_ids_span_the_two_modes(self):
        r = load("report_pass.json")
        r["actions"] = [_both_action(["geo_ai_bots", "seo_robots_blocks"])]
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertEqual(iss.errors, [])

    def test_both_accepted_for_an_inherited_geo_gate(self):
        r = load("report_pass.json")
        r["checks"]["seo_status_http"].update(result="fail", score=0)
        r["actions"].append(_both_action(["seo_status_http"]))
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertEqual(iss.errors, [])

    def test_both_with_one_mode_only_says_which_mode_to_use(self):
        r = load("report_pass.json")
        r["actions"].append(_both_action(["seo_robots_blocks"]))
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        msgs = [e["message"] + " " + e["fix"] for e in iss.errors if e["path"].endswith(".mode")]
        self.assertTrue(msgs, iss.errors)
        self.assertIn("use seo or geo", msgs[0])

    def test_both_in_a_single_mode_report_is_an_error(self):
        r = load("report_pass.json")
        r["modes"] = ["seo"]
        for k in ("geo_ai_bots",):
            del r["checks"][k]
        del r["popular"]["pop_llms_txt"]
        del r["indicators"]["ind_citabilidade"]
        del r["owner_checklist"]["own_bing_webmaster"]
        r["actions"] = [_both_action(["seo_robots_blocks"])]
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertTrue(any(e["path"].endswith(".mode") for e in iss.errors), iss.errors)


class SourceKeySuggestions(unittest.TestCase):
    def test_unknown_source_lists_the_checks_rubric_sources_first(self):
        r = load("report_pass.json")
        r["actions"][0]["sources"] = ["OPENAI-BOTS"]
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        err = next(e for e in iss.errors if e["path"].endswith(".sources"))
        self.assertIn("OAI-BOTS", err["fix"])
        self.assertIn("--list-sources", err["fix"])


class NaWithNoteAndOwnerNotes(unittest.TestCase):
    def test_applicable_na_with_a_note_does_not_warn(self):
        r = load("report_pass.json")
        r["checks"]["seo_title"].update(result="na", score=None, evidence=[],
                                        note="Nenhuma página da amostra tem data sensível ao tempo.")
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertFalse(any(w["path"] == "checks.seo_title.result" for w in iss.warnings), iss.warnings)

    def test_applicable_na_without_a_note_still_warns(self):
        r = load("report_pass.json")
        r["checks"]["seo_title"].update(result="na", score=None, evidence=[], note="")
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertTrue(any(w["path"] == "checks.seo_title.result" for w in iss.warnings))

    def test_empty_owner_note_warns_and_does_not_fail(self):
        r = load("report_pass.json")
        r["owner_checklist"]["own_gsc_cobertura"]["note"] = ""
        r["owner_checklist"]["own_bing_webmaster"]["note"] = "Abrir o Bing Webmaster Tools → Sites."
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertEqual(iss.errors, [])
        self.assertTrue(any(w["path"] == "owner_checklist.own_gsc_cobertura.note" for w in iss.warnings))
        self.assertFalse(any(w["path"] == "owner_checklist.own_bing_webmaster.note" for w in iss.warnings))


class PendingIsTaggedButVerifyStaysStrict(unittest.TestCase):
    def test_nulls_and_missing_actions_are_pending_errors(self):
        r = load("report_pass.json")
        r["checks"]["seo_title"].update(result=None, score=None)
        r["indicators"]["ind_citabilidade"]["signal"] = None
        r["actions"] = [a for a in r["actions"] if a["mode"] != "geo"]
        r["checks"]["seo_status_http"].update(result="fail", score=0)
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        pending = {e["path"] for e in iss.errors if e.get("pending")}
        self.assertIn("checks.seo_title.result", pending)
        self.assertIn("indicators.ind_citabilidade.signal", pending)
        self.assertIn("checks.seo_status_http", pending)  # R6, weight 10
        self.assertEqual([e for e in iss.errors if not e.get("pending")], [])

    def test_cli_still_fails_on_pending(self):
        r = load("report_pass.json")
        r["checks"]["seo_title"].update(result=None, score=None)
        with tempfile.TemporaryDirectory() as d:
            rp = Path(d) / "r.json"
            rp.write_text(json.dumps(r), encoding="utf-8")
            p = subprocess.run([sys.executable, "-I", str(SCRIPTS / "verify_report.py"), str(rp),
                                "--rubric", str(DATA / "rubric_min.json")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)


if __name__ == "__main__":
    unittest.main()


REAL_RUBRIC_PATH = SKILL_DIR / "reference" / "rubric.json"


class RealRubricFeatures(unittest.TestCase):
    """The real v3 rubric gates checks by site features (applies_when) and has info-only checks."""

    @classmethod
    def setUpClass(cls):
        cls.rubric = json.loads(REAL_RUBRIC_PATH.read_text(encoding="utf-8"))
        cls.defs = verify_mod.seo_check_defs(cls.rubric)

    def build(self, mode="both", features=()):
        return scaffold_mod.build_report(self.rubric, {}, mode=mode, profile_type="portfolio", ymyl=False,
                                         multilingual=False, site_name="X", language="pt-BR",
                                         features=list(features))

    def test_feature_gated_check_is_na_without_feature(self):
        rep = self.build()
        self.assertEqual(rep["checks"]["seo_hreflang"]["result"], "na")
        self.assertEqual(rep["checks"]["seo_video"]["result"], "na")

    def test_feature_gated_check_applies_with_feature(self):
        rep = self.build(features=["multilingual", "has_video"])
        self.assertIsNone(rep["checks"]["seo_hreflang"]["result"])
        self.assertIsNone(rep["checks"]["seo_video"]["result"])
        self.assertIn("multilingual", rep["site"]["profile"]["features"])

    def test_unknown_feature_rejected(self):
        with self.assertRaises(SystemExit):
            self.build(features=["not_a_feature"])

    def test_verify_requires_na_when_feature_absent(self):
        rep = self.build()
        rep["checks"]["seo_hreflang"].update(result="fail", score=0, evidence=[{"observed": "x"}])
        iss = verify_mod.verify(rep, self.rubric, verify_mod.known_sources(self.rubric, REAL_RUBRIC_PATH))
        self.assertTrue(any(e["rule"] == 4 and "seo_hreflang" in e["path"] for e in iss.errors))

    def test_info_check_is_prefilled_and_never_scored(self):
        rep = self.build(mode="geo")
        entry = rep["checks"]["geo_bots_treino"]
        self.assertEqual(entry["result"], "na")
        entry["note"] = "Bloqueia GPTBot; decisão de negócio, não afeta a nota."
        entry["result"], entry["score"] = "fail", 0
        iss = verify_mod.verify(rep, self.rubric, verify_mod.known_sources(self.rubric, REAL_RUBRIC_PATH))
        self.assertTrue(any("geo_bots_treino" in e["path"] for e in iss.errors))


class EffortValues(unittest.TestCase):
    def test_all_documented_efforts_are_accepted(self):
        for effort in ("baixo", "medio", "alto"):
            self.assertIn(effort, verify_mod.EFFORTS)


class CorrectWordsAreNotBanned(unittest.TestCase):
    def test_correct_pt_words_are_not_flagged(self):
        for word in ("imagem", "imagens", "nuvem", "ordem"):
            self.assertNotIn(word, verify_mod.PT_BANNED)


class LocaleCodesAreNotUnaccentedWords(unittest.TestCase):
    """"ja" (Japanese) and "it" (Italian) are language codes, not Portuguese words missing an accent."""

    def flagged(self, text):
        return [p for p in verify_mod.diacritics_problems([text]) if p.startswith("unaccented")]

    def test_codes_in_locale_context_are_not_flagged(self):
        for text in (
            "O hreflang aponta para en, ja, ko e it, todos recíprocos.",
            "Há versões em pt-BR, en, ja e ko.",
            "O idioma ja aparece no sitemap, mas não no menu.",
            "A versão ja da página está no sitemap.",
            "Os alvos hreflang (ja) não foram buscados.",
            'O atributo hreflang="ja" está presente na home.',
            "A página https://docs.exemplo.com/ja/guia/ responde 200, assim como /ja/ e /it/.",
            "Locales encontrados: ja/ko/zh.",
            "O código `ja` aparece no seletor de idiomas.",
            "A página diz “ja disponível em breve” no topo.",
            "Há links para JA e IT no rodapé.",
        ):
            self.assertEqual(self.flagged(text), [], text)

    def test_real_unaccented_prose_is_still_flagged(self):
        for text, word in (
            ("O site ja e rápido, então nada a fazer.", "ja"),
            ("Isso ja foi corrigido na home.", "ja"),
            ("A página nao tem canonical.", "nao"),
            ("Se voce abrir a página, verá o erro.", "voce"),
            ("O hreflang está certo, mas ja existe outro problema.", "ja"),
        ):
            problems = self.flagged(text)
            self.assertTrue(problems and word in problems[0], (text, problems))

    def test_locale_codes_in_a_report_field_do_not_fail_r9(self):
        r = load("report_pass.json")
        r["checks"]["seo_title"]["note"] = "Os títulos das versões en, ja e it são únicos."
        self.assertNotIn(9, rules_of(r)[0], rules_of(r)[1].errors)


class UnderscoreKeysAreHints(unittest.TestCase):
    def test_rubric_hint_and_underscore_entries_are_ignored(self):
        r = load("report_pass.json")
        r["_comment"] = "filled by an agent"
        r["checks"]["seo_title"]["_rubric"] = {"weight": 6, "exclusion": False, "category": "seo_conteudo"}
        r["checks"]["_note"] = "ignored"
        r["popular"]["_note"] = {"x": 1}
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertEqual(iss.errors, [])
        self.assertEqual(iss.warnings, [])

    def test_disagreeing_hint_only_warns(self):
        r = load("report_pass.json")
        r["checks"]["seo_title"]["_rubric"] = {"weight": 9, "exclusion": True, "category": "seo_acesso"}
        iss = verify_mod.verify(r, RUBRIC, SOURCES)
        self.assertEqual(iss.errors, [])
        self.assertTrue(any("seo_title._rubric" in w["path"] for w in iss.warnings), iss.warnings)


class GatedIndicatorsAreNotRequired(unittest.TestCase):
    def test_indicator_outside_profile_is_not_required(self):
        rubric = copy.deepcopy(RUBRIC)
        rubric["indicators"]["seo"].append({"id": "ind_reviews_produto", "label": "Reviews", "applies_to": ["ecommerce"]})
        r = load("report_pass.json")  # portfolio
        iss = verify_mod.verify(r, rubric, SOURCES)
        self.assertEqual(iss.errors, [])
        r["site"]["profile"]["type"] = "ecommerce"
        r["checks"]["seo_product_schema"].update(result="unverifiable", evidence=[{"observed": "sem página de produto na amostra"}])
        iss = verify_mod.verify(r, rubric, SOURCES)
        self.assertTrue(any(e["path"] == "indicators.ind_reviews_produto" for e in iss.errors), iss.errors)
