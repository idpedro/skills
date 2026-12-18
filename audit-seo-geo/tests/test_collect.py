"""Collector tests against the local fixture site (no network).

Run from the skill root:  python3 -m unittest discover -s tests -v
Run against another copy: SKILL_DIR=/path/to/old-skill python3 -m unittest discover -s tests -v

Classes:
- CollectRegression: behaviour that already existed and must keep working.
- CollectAgoraChanges: behaviour added in rubric/collector v2 (snippet, bot roles,
  stratified sampling, forced URLs, median response time).
- CollectV3*: evidence added in v3 (Nucleo gaps: soft 404, hosts/redirects, sizes, robots,
  mobile parity, link quality, favicon/images, hreflang, canonical, structured data, dates,
  per-operator bots, probes and cost). Defects live in tests/fixture_site.py.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixture_site import QA, FixtureSite  # noqa: E402

SKILL_DIR = Path(os.environ.get("SKILL_DIR", Path(__file__).resolve().parent.parent))
COLLECT = SKILL_DIR / "scripts" / "collect.py"


def run_collect(url: str, out: Path, *extra: str, env_drop: tuple = ("CRUX_API_KEY",)) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in env_drop}
    proc = subprocess.run(
        [sys.executable, str(COLLECT), url, "--out", str(out), "--timeout", "5", *extra],
        capture_output=True, text=True, timeout=300, env=env,
    )
    if proc.returncode != 0:
        raise AssertionError(f"collect.py failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    return json.loads((out / "evidence.json").read_text(encoding="utf-8"))


def path_of(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url).path or "/"


class _Base(unittest.TestCase):
    site: FixtureSite
    tmp: tempfile.TemporaryDirectory

    @classmethod
    def setUpClass(cls):
        cls.site = FixtureSite().__enter__()
        cls.tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.site.__exit__(None, None, None)
        cls.tmp.cleanup()

    def page(self, ev: dict, path: str) -> dict:
        for p in ev["pages"]:
            if path_of(p["url"]) == path:
                return p
        self.fail(f"{path} not in sampled pages: {[path_of(p['url']) for p in ev['pages']]}")


class CollectRegression(_Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.out = Path(cls.tmp.name) / "full"
        cls.ev = run_collect(cls.site.url, cls.out, "--max-pages", "25")

    def test_outputs_exist(self):
        self.assertTrue((self.out / "evidence.md").exists())
        self.assertTrue((self.out / "pages").is_dir())

    def test_all_sitemap_urls_sampled_when_budget_allows(self):
        self.assertEqual(self.ev["sitemap"]["url_count"], 19)
        self.assertGreaterEqual(len(self.ev["pages"]), 19)

    def test_duplicate_titles_detected(self):
        groups = self.ev["duplicates"]["titles"]
        self.assertTrue(any(len(g) >= 10 for g in groups), groups)

    def test_lang_mismatch_on_en(self):
        self.assertTrue(self.page(self.ev, "/en")["lang_mismatch"])

    def test_js_shell_suspected(self):
        self.assertTrue(self.page(self.ev, "/tools/l")["js_shell_suspected"])

    def test_canonical_mismatch(self):
        self.assertTrue(self.page(self.ev, "/tools/b")["canonical_mismatch"])
        self.assertFalse(self.page(self.ev, "/tools/c")["canonical_mismatch"])

    def test_llms_txt_404_recorded(self):
        self.assertEqual(self.ev["endpoints"]["llms.txt"]["status"], 404)

    def test_robots_policy_parsed(self):
        policy = self.ev["robots"]["ai_bot_policy"]
        self.assertFalse(policy["GPTBot"]["allowed"])
        self.assertFalse(policy["PerplexityBot"]["allowed"])
        self.assertTrue(policy["OAI-SearchBot"]["allowed"])

    def test_analytics_detected_from_scripts_not_link_text(self):
        self.assertEqual(self.page(self.ev, "/pricing")["analytics_detected"], [])
        self.assertIn("Plausible", self.page(self.ev, "/docs/start")["analytics_detected"])

    def test_noindex_not_confused_with_nosnippet(self):
        self.assertFalse(self.page(self.ev, "/pricing")["noindex"])
        self.assertFalse(self.page(self.ev, "/blog/post-1")["noindex"])


class CollectAgoraChanges(_Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.full = run_collect(cls.site.url, Path(cls.tmp.name) / "full", "--max-pages", "25")

    # A01 — snippet eligibility
    def test_max_snippet_zero_blocks_snippet(self):
        p = self.page(self.full, "/blog/post-1")
        self.assertTrue(p["snippet"]["blocked"], p.get("snippet"))

    def test_x_robots_nosnippet_blocks_snippet(self):
        p = self.page(self.full, "/pricing")
        self.assertTrue(p["snippet"]["blocked"], p.get("snippet"))

    def test_data_nosnippet_is_partial_not_blocked(self):
        p = self.page(self.full, "/docs/start")
        self.assertFalse(p["snippet"]["blocked"])
        self.assertGreaterEqual(p["snippet"]["data_nosnippet_count"], 1)

    def test_snippet_blocked_pages_summarised(self):
        blocked = {path_of(u) for u in self.full["snippet_blocked_pages"]}
        self.assertEqual(blocked, {"/blog/post-1", "/pricing"})

    # A02/A04 — bot roles
    def test_bot_matrix_has_roles_and_new_agents(self):
        bots = {b["bot"]: b for b in self.full["ai_bots"]}
        for name in ("Claude-SearchBot", "Claude-User", "Perplexity-User", "OAI-SearchBot", "ChatGPT-User"):
            self.assertIn(name, bots)
        self.assertEqual(bots["GPTBot"]["role"], "training")
        self.assertEqual(bots["OAI-SearchBot"]["role"], "search")
        self.assertEqual(bots["ChatGPT-User"]["role"], "user")
        self.assertEqual(bots["Claude-SearchBot"]["status"], 403)

    def test_search_vs_training_block_summary(self):
        s = self.full["ai_bots_summary"]
        self.assertIn("PerplexityBot", s["search_or_user_blocked"])
        self.assertIn("Claude-SearchBot", s["search_or_user_blocked"])
        self.assertNotIn("GPTBot", s["search_or_user_blocked"])
        self.assertIn("GPTBot", s["training_blocked"])

    # Sampling
    def test_stratified_sampling_covers_sections(self):
        ev = run_collect(self.site.url, Path(self.tmp.name) / "strat", "--max-pages", "5")
        paths = {path_of(p["url"]) for p in ev["pages"]}
        self.assertIn("/", paths)
        for section in ("/blog/", "/docs/", "/pricing"):
            self.assertTrue(any(p.startswith(section) for p in paths), f"{section} missing from {paths}")

    def test_low_value_sections_sampled_last(self):
        ev = run_collect(self.site.url, Path(self.tmp.name) / "lowvalue", "--max-pages", "6")
        paths = {path_of(p["url"]) for p in ev["pages"]}
        self.assertFalse(any(p.startswith(("/jobs/", "/legal/")) for p in paths), paths)
        for section in ("/blog/", "/docs/", "/pricing"):
            self.assertTrue(any(p.startswith(section) for p in paths), f"{section} missing from {paths}")

    def test_missing_forced_url_is_404_not_noindex_blocker(self):
        ev = run_collect(self.site.url, Path(self.tmp.name) / "missing", "--max-pages", "2", "--urls", "/does-not-exist")
        flags = " ".join(ev["flags"])
        self.assertIn("Status 404", flags)
        self.assertNotIn("BLOCKER noindex", flags)

    def test_forced_urls(self):
        ev = run_collect(self.site.url, Path(self.tmp.name) / "forced", "--max-pages", "3",
                         "--urls", "/en,/docs/start")
        paths = [path_of(p["url"]) for p in ev["pages"]]
        self.assertIn("/en", paths)
        self.assertIn("/docs/start", paths)

    # P05 — response time
    def test_root_response_time_is_median_of_three(self):
        rt = self.full["root_response_ms"]
        self.assertEqual(len(rt["samples"]), 3)
        self.assertEqual(rt["median"], sorted(rt["samples"])[1])




def load_collect():
    import importlib.util
    spec = importlib.util.spec_from_file_location("collect_under_test", COLLECT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["collect_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod


class CollectV3(_Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ev = run_collect(cls.site.url, Path(cls.tmp.name) / "v3", "--max-pages", "40",
                             "--urls", ",".join(QA), "--alt-host", f"localhost:{cls.site.port}")
        cls.flags = " | ".join(cls.ev["flags"])

    # probes and cost
    def test_probes_recorded_with_purpose(self):
        probes = self.ev["probes"]
        self.assertTrue(probes)
        for p in probes:
            self.assertTrue(p["url"] and p["purpose"], p)
        purposes = {p["purpose"] for p in probes}
        for needed in ("forged-404", "mobile-home", "favicon", "alt-host", "robots.txt", "bot:Applebot"):
            self.assertIn(needed, purposes)

    def test_cost_matches_probes(self):
        cost = self.ev["cost"]
        self.assertEqual(cost["probes"], len(self.ev["probes"]))
        self.assertGreaterEqual(cost["http_requests"], cost["probes"])

    # SEO-02
    def test_forged_url_is_real_404(self):
        s = self.ev["soft404"]
        self.assertEqual(s["status"], 404)
        self.assertFalse(s["soft_404"])
        self.assertTrue(s["noindex_meta"])

    # SEO-20 / SEO-24
    def test_alt_host_redirect_is_permanent(self):
        a = self.ev["alternative_host"]
        self.assertTrue(a["checked"])
        self.assertEqual(a["statuses"], [301])
        self.assertTrue(a["permanent"])
        self.assertTrue(a["converges"])

    def test_http_plain_has_redirect_summary(self):
        h = self.ev["http_plain"]
        self.assertIn("hops", h)
        self.assertIn("permanent", h)
        self.assertIn("ends_https", h)

    def test_trailing_slash_variant_probed(self):
        self.assertIn("trailing_slash", self.ev["url_variants"])

    def test_temporary_redirect_typed(self):
        p = self.page(self.ev, "/pricing")  # /moved-temp lands here
        moved = [x for x in self.ev["pages"] if path_of(x["url"]) == "/moved-temp"][0]
        self.assertEqual(moved["redirect_types"]["temporary"], 1)
        self.assertEqual(moved["redirect_types"]["permanent"], 0)
        self.assertIn("Temporary redirect", self.flags)
        self.assertIsNotNone(p)

    # SEO-13
    def test_page_size_and_limit_offsets(self):
        big = self.page(self.ev, "/big-page")["size"]
        self.assertTrue(big["over_2mb"])
        self.assertIn("canonical", big["past_limit"])
        self.assertIn("jsonld", big["past_limit"])
        self.assertNotIn("title", big["past_limit"])
        home = self.page(self.ev, "/")["size"]
        self.assertGreater(home["total_bytes"], home["body_bytes"])
        self.assertFalse(home["over_2mb"])
        self.assertIn("2 MB", self.flags)

    def test_big_js_over_limit_and_pdf_content_type(self):
        res = {r["url"].rsplit("/", 1)[-1]: r for r in self.ev["resources"]["assets"]}
        self.assertTrue(res["big.js"]["over_2mb"])
        self.assertEqual(res["app.js"]["status"], 200)
        files = {r["url"].rsplit("/", 1)[-1]: r for r in self.ev["resources"]["files"]}
        self.assertTrue(files["guide.pdf"]["content_type_ok"])
        self.assertFalse(files["bad.pdf"]["content_type_ok"])

    # SEO-03/04/05/06/14
    def test_robots_file_facts(self):
        r = self.ev["robots"]
        self.assertEqual(r["status"], 200)
        self.assertEqual(r["status_semantics"], "parsed")
        self.assertFalse(r["over_500kib"])
        self.assertFalse(r["bom"])
        self.assertTrue(r["utf8_valid"])
        self.assertTrue(r["noindex_lines"])
        self.assertEqual(r["crawl_delay"]["perplexitybot"], "5")
        self.assertIn("search=yes", " ".join(r["ai_preferences"]["content_signal"]))
        self.assertEqual(r["bingbot_group"]["missing_wildcard_rules"], ["disallow /private/"])
        self.assertTrue(r["sitemap_declared_absolute"])

    def test_robots_named_group_per_bot(self):
        g = self.ev["robots"]["bot_groups"]
        self.assertTrue(g["gptbot"]["disallows"] == ["/"])
        self.assertIn("/private/", g["*"]["disallows"])
        self.assertEqual(g["bingbot"]["disallows"], ["/bing-only/"])

    def test_noindex_page_disallowed_in_robots(self):
        hits = {path_of(h["url"]) for h in self.ev["robots"]["noindex_and_disallowed"]}
        self.assertEqual(hits, {"/private/hidden"})
        self.assertIn("noindex cannot be seen", self.flags)

    def test_blocked_resources_for_googlebot(self):
        blocked = [(path_of(b["page"]), path_of(b["resource"]), b["bot"]) for b in self.ev["robots"]["blocked_resources"]]
        self.assertIn(("/qa/resources", "/private/app.js", "Googlebot"), blocked)

    # SEO-19
    def test_mobile_parity(self):
        m = self.ev["mobile"]
        self.assertEqual(m["status"], 200)
        diffs = set(m["differences"])
        for d in ("meta_robots", "jsonld", "text_chars", "links"):
            self.assertIn(d, diffs)
        self.assertTrue(m["mobile"]["noindex"])
        self.assertIn("BLOCKER mobile", self.flags)
        self.assertTrue(self.page(self.ev, "/")["viewport"])

    # SEO-27/29/30/77
    def test_link_quality(self):
        q = self.page(self.ev, "/qa/links")["link_quality"]
        self.assertEqual(q["nohref_count"], 1)
        self.assertEqual(q["javascript_count"], 1)
        self.assertEqual(q["hash_only_count"], 2)
        self.assertEqual(q["onclick_count"], 1)
        self.assertGreaterEqual(q["empty_anchor_count"], 1)
        self.assertEqual(q["generic_anchor_count"], 2)
        self.assertEqual(q["img_link_without_alt"], 1)

    def test_external_rel_counts(self):
        e = self.page(self.ev, "/qa/links")["external_rel"]
        self.assertEqual((e["total"], e["nofollow"], e["sponsored"], e["ugc"], e["no_rel"]), (4, 1, 1, 1, 1))

    def test_internal_link_to_redirect_detected(self):
        redirected = {path_of(r["url"]) for r in self.ev["internal_link_checks"]["redirected"]}
        self.assertIn("/old-url", redirected)

    # SEO-47 / 51
    def test_favicon(self):
        f = self.ev["favicon"]
        self.assertTrue(f["declared"])
        self.assertEqual(f["status"], 200)
        self.assertEqual((f["width"], f["height"]), (32, 32))
        self.assertTrue(f["same_host"])
        self.assertTrue(f["square"])

    def test_og_image_and_main_images_fetched(self):
        imgs = {path_of(i["url"]): i for i in self.ev["images_checked"]}
        og = imgs["/img/og.png"]
        self.assertEqual((og["status"], og["width"], og["height"]), (200, 1200, 630))
        self.assertIn("og:image", og["declared_in"])
        self.assertEqual(imgs["/img/missing.png"]["status"], 404)
        self.assertIn("Image not fetchable", self.flags)

    # SEO-38/40
    def test_hreflang_checks(self):
        h = {path_of(x["url"]): x for x in self.ev["hreflang_check"]["pages"]}
        bad = h["/qa/hreflang-bad"]
        self.assertEqual(set(bad["invalid_codes"]), {"en-UK", "pt_BR", "xx"})
        self.assertFalse(bad["self_ref"])
        self.assertIn("/en", {path_of(m["to"]) for m in bad["reciprocal_missing"]})
        ok = h["/"]
        self.assertTrue(ok["self_ref"])
        self.assertEqual(ok["reciprocal_missing"], [])
        self.assertFalse(ok["x_default"])
        self.assertFalse(self.ev["hreflang_check"]["x_default_anywhere"])

    # SEO-21/22/23
    def test_canonical_target_checks(self):
        c = {path_of(x["page"]): x for x in self.ev["canonical_checks"]}
        self.assertTrue(c["/qa/canon-redirect"]["redirected"])
        self.assertEqual(c["/qa/canon-404"]["status"], 404)
        self.assertTrue(c["/qa/canon-to-noindex"]["target_noindex"])
        self.assertTrue(c["/tools/b"]["in_sitemap"])
        self.assertIn("/tools/b", {path_of(u) for u in self.ev["sitemap"]["sample_issues"]["non_canonical"]})
        self.assertTrue(self.page(self.ev, "/qa/noindex-canon")["noindex_canonical_other"])

    def test_canonical_target_flags(self):
        self.assertIn("Canonical target", self.flags)

    # SEO-54/55/46/56
    def test_structured_data_required_props(self):
        blog = self.page(self.ev, "/blog/post-1")["structured_data"]
        post = [i for i in blog["items"] if i["type"] == "BlogPosting"][0]
        self.assertEqual(post["missing_required"], [])
        self.assertIn("author", post["missing_recommended"])
        self.assertIn("image", post["missing_recommended"])
        price = self.page(self.ev, "/pricing")["structured_data"]
        prod = [i for i in price["items"] if i["type"] == "Product"][0]
        self.assertTrue(prod["missing_one_of"])
        agg = [i for i in price["items"] if i["type"] == "AggregateRating"][0]
        self.assertIn("ratingCount|reviewCount", agg["missing_required"])

    def test_jsonld_parse_error_and_self_serving_review(self):
        bad = self.page(self.ev, "/qa/jsonld-bad")["structured_data"]
        self.assertGreaterEqual(len(bad["parse_errors"]), 1)
        lb = [i for i in bad["items"] if i["type"] == "LocalBusiness"][0]
        self.assertIn("address", lb["missing_required"])
        self.assertTrue(bad["self_serving_review"])

    def test_website_node_on_home(self):
        w = self.page(self.ev, "/")["structured_data"]["website_node"]
        self.assertTrue(w["present"] and w["has_name"] and w["has_url"])

    # SEO-48/35
    def test_dates_consistency(self):
        d = self.page(self.ev, "/blog/post-1")["dates"]
        self.assertEqual(d["visible"], ["2026-11-01"])
        self.assertEqual(d["date_published"][:10], "2026-11-03")
        self.assertTrue(d["last_modified_header"])
        self.assertEqual(d["sitemap_lastmod"], "2026-12-07")
        for issue in ("modified_before_published", "visible_vs_published", "published_no_timezone"):
            self.assertIn(issue, d["issues"])

    # SEO-41/44
    def test_title_and_description_quality(self):
        q = self.ev["meta_quality"]
        self.assertGreaterEqual(q["titles"]["duplicate_pages"], 10)
        suffix = {s["text"]: s["pages"] for s in q["titles"]["suffixes"]}
        self.assertEqual(suffix.get("| Acme Analytics"), 3)
        boiler = q["descriptions"]["boilerplate"]
        self.assertTrue(any(len(g["urls"]) == 3 for g in boiler), boiler)

    # SEO-09 / GEO-07 / GEO-10
    def test_robots_directives_and_ai_prefs(self):
        p = self.page(self.ev, "/qa/directives")
        d = p["robots_directives"]
        for token in ("noimageindex", "notranslate", "max-snippet:50"):
            self.assertIn(token, d["restrictive"])
        self.assertTrue(d["unavailable_after_expired"])
        self.assertTrue(d["conflicts"])
        self.assertIn("ai-training", " ".join(p["ai_prefs"]["x_robots_ai"]))
        self.assertEqual(p["ai_prefs"]["bingbot_meta"], "noarchive")

    # GEO-08..10, B.3.1.1
    def test_operator_bot_rows(self):
        bots = {b["bot"]: b for b in self.ev["ai_bots"]}
        expect = {"Applebot": ("Apple", "search"), "Applebot-Extended": ("Apple", "training"),
                  "Meta-WebIndexer": ("Meta", "search"), "Meta-ExternalAgent": ("Meta", "training"),
                  "Amzn-SearchBot": ("Amazon", "search"), "Amazonbot": ("Amazon", "training"),
                  "Googlebot": ("Google", "search"), "ClaudeBot": ("Anthropic", "training")}
        for name, (op, role) in expect.items():
            self.assertEqual((bots[name]["operator"], bots[name]["role"]), (op, role), name)
        self.assertEqual(bots["Applebot"]["status"], 200)
        self.assertFalse(bots["ChatGPT-User"]["robots_authoritative"])
        self.assertTrue(bots["OAI-SearchBot"]["robots_authoritative"])
        ops = self.ev["ai_bots_summary"]["by_operator"]
        self.assertIn("Apple", ops)
        self.assertIn("search", ops["Apple"])

    def test_googlebot_page_checks(self):
        rows = self.ev["bot_page_checks"]
        self.assertTrue(rows)
        self.assertTrue(all(r["status"] == 200 for r in rows))

    # SEO-28/31/33
    def test_sitemap_checks(self):
        sm = self.ev["sitemap"]
        self.assertTrue(sm["checks"]["declared_in_robots"])
        self.assertEqual(sm["checks"]["relative_urls"], 0)
        self.assertEqual(sm["hygiene"]["issues_total"], 0)
        self.assertIn("possible_orphans", self.ev["orphans"])

    # SEO-39
    def test_language_probe_no_redirect_by_default(self):
        self.assertFalse(self.ev["language_probe"]["redirected"])

    # misc extras
    def test_video_and_background_images(self):
        p = self.page(self.ev, "/qa/resources")
        self.assertEqual(p["video"]["video_tags"], 1)
        self.assertEqual(p["video"]["embeds"], 1)
        self.assertEqual(p["images"]["css_background_inline"], 1)
        self.assertEqual(p["images"]["srcset_without_src"], 1)

    def test_headless_and_crux_degrade(self):
        h = self.ev["headless"]
        self.assertTrue(h == "unavailable" or isinstance(h, dict))
        self.assertEqual(self.ev["crux"], "unverifiable (no key)")

    def test_blockers_only_for_status_200(self):
        for p in self.ev["pages"]:
            if p["status"] != 200:
                self.assertNotIn(f"BLOCKER noindex: {p['url']}", self.ev["flags"])


class CollectV3Defects(unittest.TestCase):
    """Site-wide defects that need their own server: soft 404, robots 5xx/404/huge, no favicon,
    temporary www redirect, language redirect."""

    def run_cfg(self, tmp, name, cfg, *extra):
        with FixtureSite(**cfg) as site:
            ev = run_collect(site.url, Path(tmp) / name, "--max-pages", "3",
                             "--alt-host", f"localhost:{site.port}", *extra)
        return ev

    def test_site_defects(self):
        with tempfile.TemporaryDirectory() as tmp:
            ev = self.run_cfg(tmp, "d", {"soft404": True, "alt_status": 302, "favicon": False, "lang_redirect": True})
            self.assertTrue(ev["soft404"]["soft_404"])
            self.assertIn("Soft 404", " ".join(ev["flags"]))
            self.assertFalse(ev["alternative_host"]["permanent"])
            self.assertIn("Alternative host", " ".join(ev["flags"]))
            self.assertTrue(ev["language_probe"]["redirected"])
            self.assertIn("language", " ".join(ev["flags"]).lower())

    def test_no_favicon_declared(self):
        with tempfile.TemporaryDirectory() as tmp:
            ev = self.run_cfg(tmp, "nf", {"favicon": False})
            self.assertFalse(ev["favicon"]["declared"])
            self.assertEqual(ev["favicon"]["fallback_status"], 404)
            self.assertIn("No <link rel=icon>", " ".join(ev["flags"]))

    def test_robots_5xx_is_full_disallow(self):
        with tempfile.TemporaryDirectory() as tmp:
            ev = self.run_cfg(tmp, "r5", {"robots": 500})
            r = ev["robots"]
            self.assertEqual(r["status_semantics"], "full_disallow")
            self.assertFalse(r["ai_bot_policy"]["OAI-SearchBot"]["allowed"])
            self.assertIn("robots.txt returned 500", " ".join(ev["flags"]))

    def test_robots_4xx_is_allow_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            ev = self.run_cfg(tmp, "r4", {"robots": 404})
            self.assertEqual(ev["robots"]["status_semantics"], "allow_all")
            self.assertTrue(ev["robots"]["ai_bot_policy"]["GPTBot"]["allowed"])

    def test_robots_over_500kib(self):
        with tempfile.TemporaryDirectory() as tmp:
            ev = self.run_cfg(tmp, "rb", {"robots": "big"})
            self.assertTrue(ev["robots"]["over_500kib"])
            self.assertIn("500 KiB", " ".join(ev["flags"]))


class CollectV3Gaps(_Base):
    """Evidence added so every rubric check has a place to read from (reference/seo.md "Evidence:" lines)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.out = Path(cls.tmp.name) / "gaps"
        cls.ev = run_collect(cls.site.url, cls.out, "--max-pages", "40", "--urls", ",".join(QA),
                             "--alt-host", f"localhost:{cls.site.port}")

    def test_hidden_text_and_term_repetition(self):
        ts = self.page(self.ev, "/qa/text")["text_signals"]
        self.assertGreaterEqual(ts["hidden"]["elements"], 2)
        self.assertGreaterEqual(ts["hidden"]["links"], 1)
        self.assertIn("cheap pills", " ".join(ts["hidden"]["samples"]))
        self.assertEqual(ts["top_terms"][0]["term"], "pills")
        self.assertGreater(ts["top_terms"][0]["share"], 0.1)

    def test_paragraph_stats(self):
        pg = self.page(self.ev, "/qa/text")["text_signals"]["paragraphs"]
        self.assertGreaterEqual(pg["count"], 4)
        self.assertGreater(pg["short_share"], 0.3)

    def test_clean_page_has_no_hidden_text(self):
        ts = self.page(self.ev, "/pricing")["text_signals"]
        self.assertEqual(ts["hidden"]["elements"], 0)

    def test_near_duplicate_groups(self):
        groups = self.ev["duplicates"]["near_content"]
        self.assertTrue(groups)
        urls = {path_of(u) for g in groups for u in g["urls"]}
        self.assertTrue({"/jobs/engineer", "/jobs/support"} <= urls, urls)
        self.assertGreaterEqual(groups[0]["min_similarity"], 0.8)

    def test_head_extras(self):
        he = self.page(self.ev, "/qa/text")["head_extras"]
        self.assertTrue(he["rel_next"].endswith("page=2"))
        self.assertIsNone(he["rel_prev"])
        self.assertEqual(he["geo_meta"]["geo.region"], "BR-PE")
        self.assertIn("icbm", he["geo_meta"])
        self.assertEqual(self.page(self.ev, "/pricing")["head_extras"]["geo_meta"], {})

    def test_url_variants_uppercase_and_tracking(self):
        v = self.ev["url_variants"]
        self.assertIn("status", v["uppercase_path"])
        self.assertIn("behaviour", v["uppercase_path"])
        self.assertEqual(v["tracking_param"]["status"], 200)
        self.assertIn("utm_source", v["tracking_param"]["variant"])

    def test_conditional_get_304(self):
        c = self.ev["conditional_get"]
        self.assertTrue(c["validators"]["etag"])
        self.assertEqual(c["status"], 304)
        self.assertTrue(c["supports_304"])

    def test_sitemap_image_entries(self):
        self.assertGreaterEqual(self.ev["sitemap"]["image_entries"], 1)

    def test_evidence_md_is_compact_on_default_sample(self):
        out = Path(self.tmp.name) / "compact"
        run_collect(self.site.url, out, "--max-pages", "10")
        md = (out / "evidence.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(md.encode("utf-8")), 20_000, len(md))
        heads = [l for l in md.splitlines() if l.startswith("## ")]
        self.assertEqual(heads[0], "## Flags")
        self.assertTrue(any(h.startswith("## Pages") for h in heads))
        self.assertIn("OK:", md)  # all-clear sections collapse to one line
        self.assertIn("evidence.json", md)  # bulky detail is pointed to, not repeated
        self.assertIn("/blog/post-1", md)


class CollectV3Cost(_Base):
    def test_default_run_cost_bounded_and_reported(self):
        out = Path(self.tmp.name) / "cost"
        ev = run_collect(self.site.url, out, "--alt-host", f"localhost:{self.site.port}")
        self.assertLessEqual(ev["cost"]["http_requests"], 110, ev["cost"])
        md = (out / "evidence.md").read_text(encoding="utf-8")
        self.assertIn("HTTP requests", md)
        self.assertLess(len(md), 70_000)


class CollectV3Units(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = load_collect()

    def test_valid_hreflang(self):
        v = self.c.valid_hreflang
        for ok in ("en", "pt-BR", "x-default", "zh-Hant", "es-419"):
            self.assertTrue(v(ok), ok)
        for bad in ("en-UK", "pt_BR", "xx", "english", ""):
            self.assertFalse(v(bad), bad)

    def test_url_hygiene(self):
        h = self.c.url_hygiene
        self.assertEqual(h("https://a.com/good-slug"), [])
        self.assertIn("underscore", h("https://a.com/my_page"))
        self.assertIn("uppercase", h("https://a.com/MyPage"))
        self.assertIn("session_id", h("https://a.com/p?PHPSESSID=abc"))
        self.assertIn("fragment", h("https://a.com/p#x"))
        self.assertIn("many_params", h("https://a.com/p?a=1&b=2&c=3&d=4"))

    def test_parse_crux(self):
        resp = {"record": {"metrics": {
            "largest_contentful_paint": {"percentiles": {"p75": 2300}},
            "interaction_to_next_paint": {"percentiles": {"p75": 180}},
            "cumulative_layout_shift": {"percentiles": {"p75": "0.05"}}}}}
        self.assertEqual(self.c.parse_crux(resp), {"lcp_p75_ms": 2300, "inp_p75_ms": 180, "cls_p75": 0.05})
        self.assertIsNone(self.c.parse_crux({"error": {"code": 404}}))

    def test_schema_check_required_and_recommended(self):
        blocks = ['{"@type":"Event","name":"x","startDate":"2027-01-01"}',
                  '{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"a","item":"/"}]}']
        res = self.c.schema_check(blocks)
        event = [i for i in res["items"] if i["type"] == "Event"][0]
        self.assertIn("location", event["missing_required"])
        crumb = [i for i in res["items"] if i["type"] == "BreadcrumbList"][0]
        self.assertIn("itemListElement(>=2)", crumb["missing_required"])

    def test_headless_unavailable_without_playwright(self):
        self.assertEqual(self.c.headless_collect(["http://x/"], pw_factory=lambda: (_ for _ in ()).throw(ImportError("no")))["status"],
                         "unavailable")

    def test_headless_with_fake_playwright(self):
        class Page:
            url = "http://x/"
            def goto(self, url, **kw): self.url = url
            def content(self): return '<html><head><meta name="robots" content="noindex"><link rel="canonical" href="http://x/c"></head><body><h1>Hi</h1><a href="/a">a</a></body></html>'
            def inner_text(self, sel): return "Hi there"
            def close(self): pass
        class Browser:
            def new_page(self, **kw): return Page()
            def close(self): pass
        class PW:
            class chromium:
                @staticmethod
                def launch(**kw): return Browser()
        class Ctx:
            def __enter__(self): return PW()
            def __exit__(self, *a): return False
        res = self.c.headless_collect(["http://x/a"], pw_factory=lambda: Ctx())
        self.assertEqual(res["status"], "ok")
        row = res["pages"][0]
        self.assertEqual(row["text_chars"], len("Hi there"))
        self.assertEqual(row["links"], 1)
        self.assertTrue(row["noindex"])
        self.assertEqual(row["canonical"], "http://x/c")


if __name__ == "__main__":
    unittest.main()


class NearDuplicateRepetitiveText(unittest.TestCase):
    """Pages built from the same repeated boilerplate that differ by one word are near-duplicates (seo_escala)."""

    def test_repeated_boilerplate_with_one_word_changed_is_grouped(self):
        sys.path.insert(0, str(SKILL_DIR / "scripts"))
        import collect as c
        base = "Acme Analytics is a privacy-first web analytics tool used by many teams. " * 12
        pages = [{"url": f"/tools/{t}", "status": 200, "_shingles": c.shingles(f"Calculator {t} Details " + base)}
                 for t in "abc"]
        groups = c.near_duplicate_groups(pages)
        self.assertEqual(len(groups), 1)
        self.assertEqual(sorted(groups[0]["urls"]), ["/tools/a", "/tools/b", "/tools/c"])

    def test_different_pages_are_not_grouped(self):
        sys.path.insert(0, str(SKILL_DIR / "scripts"))
        import collect as c
        pages = [{"url": "/a", "status": 200, "_shingles": c.shingles("pricing plans start at nine dollars a month for ten thousand pageviews " * 3)},
                 {"url": "/b", "status": 200, "_shingles": c.shingles("our blog post explains how cookies work and why we avoid them entirely " * 3)}]
        self.assertEqual(c.near_duplicate_groups(pages), [])


class SitemapDiscovery(unittest.TestCase):
    def test_sitemap_index_found_by_probe_when_not_in_robots(self):
        with FixtureSite(sitemap_alt=True) as site, tempfile.TemporaryDirectory() as tmp:
            ev = run_collect(site.url, Path(tmp) / "o", "--max-pages", "5", "--alt-host", f"localhost:{site.port}")
        sm = ev["sitemap"]
        self.assertEqual(sm["discovered_via"], "probe:/sitemap-index.xml")
        self.assertFalse(sm["declared_in_robots"])
        self.assertTrue(sm["is_index"])
        self.assertEqual(sm["url_count"], 5)
        flags = " ".join(ev["flags"])
        self.assertIn("Info: sitemap found at /sitemap-index.xml but not declared in robots.txt", flags)
        self.assertNotIn("/sitemap.xml returned", flags)
        self.assertIn("/blog/post-1", {path_of(u) for u in ev["pages_analyzed"]})

    def test_sitemap_from_robots_first(self):
        with FixtureSite() as site, tempfile.TemporaryDirectory() as tmp:
            ev = run_collect(site.url, Path(tmp) / "o", "--max-pages", "3", "--alt-host", f"localhost:{site.port}")
        self.assertEqual(ev["sitemap"]["discovered_via"], "robots")
        self.assertTrue(ev["sitemap"]["declared_in_robots"])


class MetaRefreshRoot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = FixtureSite(root_refresh=True).__enter__()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ev = run_collect(cls.site.url, Path(cls.tmp.name) / "o", "--max-pages", "6", "--alt-host", f"localhost:{cls.site.port}")

    @classmethod
    def tearDownClass(cls):
        cls.site.__exit__(None, None, None)
        cls.tmp.cleanup()

    def test_root_meta_refresh_recorded_and_followed(self):
        root = self.ev["pages"][0]
        self.assertEqual(path_of(root["url"]), "/")
        self.assertEqual(root["meta_refresh"]["delay"], 0)
        self.assertEqual(root["meta_refresh"]["target"], "/docs/start")
        self.assertEqual(self.ev["effective_home"]["url"], self.site.url + "/docs/start")
        paths = {path_of(u) for u in self.ev["pages_analyzed"]}
        self.assertIn("/docs/start", paths)
        self.assertGreater(len(paths), 2)

    def test_root_meta_refresh_flag(self):
        self.assertIn("root uses meta refresh instead of a server 301/308 redirect", " ".join(self.ev["flags"]))

    # v5 fix 3: page checks that only fail on the stub are not reported against the root
    def test_stub_only_page_flags_collapsed(self):
        root = self.site.url + "/"
        flags = self.ev["flags"]
        for key in ("No <title>", "No meta description", "No canonical", "No H1", "No JSON-LD", "Page without outgoing links"):
            for f in flags:
                if f.startswith(key) or f.startswith("Info: " + key):
                    self.assertNotIn(repr(root), f, f)
        self.assertFalse([f for f in flags if f.startswith("Content may depend on JavaScript") and f.endswith(root)], flags)
        stub = [f for f in flags if f.startswith("Info: root is a meta-refresh stub")]
        self.assertEqual(len(stub), 1, flags)
        self.assertIn("/docs/start", stub[0])

    def test_stub_row_marked_in_evidence_md(self):
        md = (Path(self.tmp.name) / "o" / "evidence.md").read_text(encoding="utf-8")
        self.assertIn("| / (redirect stub → /docs/start) |", md)
        self.assertIn("root uses meta refresh", md)


class AnchorAccessibleText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = FixtureSite().__enter__()
        cls.tmp = tempfile.TemporaryDirectory()
        ev = run_collect(cls.site.url, Path(cls.tmp.name) / "o", "--max-pages", "3", "--urls", "/qa/anchors",
                         "--alt-host", f"localhost:{cls.site.port}")
        cls.lq = next(p for p in ev["pages"] if path_of(p["url"]) == "/qa/anchors")["link_quality"]

    @classmethod
    def tearDownClass(cls):
        cls.site.__exit__(None, None, None)
        cls.tmp.cleanup()

    def test_empty_only_when_no_accessible_name(self):
        # empty: the fixture nav's "/" link (no text), /a1 (bare svg), /a6 (empty), /a7 (img with empty alt);
        # /a2 aria-label, /a3 title, /a4 img alt, /a5 aria-labelledby are named
        self.assertEqual(self.lq["empty_anchor_count"], 4)
        self.assertEqual(self.lq["samples"]["empty"], ["/", "/a1", "/a6"])
        self.assertEqual(self.lq["named_without_visible_text"], 4)

    def test_generic_reported_separately(self):
        self.assertEqual(self.lq["generic_anchor_count"], 2)
        self.assertEqual(len(self.lq["samples"]["generic"]), 2)


class LocaleAwareSampling(unittest.TestCase):
    """On sites with locale prefixes (/en/, /pt-br/), sections are the segment after the locale,
    taken from the primary locale; other locales give only a few URLs for hreflang checks."""

    def test_sections_skip_locale_prefix_and_use_primary_locale(self):
        sys.path.insert(0, str(SKILL_DIR / "scripts"))
        import collect as c
        base = "https://docs.example.com"
        locs = [f"{base}/{lang}/{p}/" for lang in ("en", "de", "ja", "pt-br")
                for p in ("guides/actions", "guides/routing", "reference/config", "tutorial/0-intro")]
        sections, alternates = c.sitemap_sections(locs, f"{base}/en/getting-started/")
        self.assertEqual(sorted(sections), ["guides", "reference", "tutorial"])
        self.assertTrue(all("/en/" in u for urls in sections.values() for u in urls))
        self.assertTrue(alternates and all("/en/" not in u for u in alternates))

    def test_sites_without_locale_prefix_keep_first_segment(self):
        sys.path.insert(0, str(SKILL_DIR / "scripts"))
        import collect as c
        base = "https://example.com"
        locs = [f"{base}/blog/a", f"{base}/blog/b", f"{base}/pricing", f"{base}/docs/start"]
        sections, alternates = c.sitemap_sections(locs, f"{base}/")
        self.assertEqual(sorted(sections), ["_top", "blog", "docs"])
        self.assertEqual(alternates, [])


class CollectV4Sampling(_Base):
    """v4: --urls is additive, link quality separates JS-bound and #fragment links, nav links outside the sample."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.out = Path(cls.tmp.name) / "v4"
        cls.ev = run_collect(cls.site.url, cls.out, "--max-pages", "3", "--urls", "/qa/spa,/qa/links",
                             "--alt-host", f"localhost:{cls.site.port}")
        cls.md = (cls.out / "evidence.md").read_text(encoding="utf-8")

    # fix 1
    def test_forced_urls_do_not_consume_max_pages(self):
        s = self.ev["sampling"]
        self.assertEqual([path_of(u) for u in s["forced"]], ["/qa/spa", "/qa/links"])
        forced = {path_of(u) for u in s["forced"]}
        alts = {path_of(u) for u in s["locale_alternates"][:1]}
        regular = [path_of(p["url"]) for p in self.ev["pages"] if path_of(p["url"]) not in forced | alts]
        self.assertEqual(len(regular), 3, regular)
        self.assertEqual(regular[0], "/")

    # fix 7
    def test_js_bound_href_counted_separately(self):
        q = self.page(self.ev, "/qa/spa")["link_quality"]
        jb = q["js_bound_href"]
        self.assertEqual(jb["count"], 5)
        self.assertEqual(len(jb["examples"]), 5)
        self.assertTrue(any(":href" in e and "item.url" in e for e in jb["examples"]), jb["examples"])
        self.assertEqual(q["nohref_count"], 1)  # only the plain <a> without href or binding

    def test_fragment_only_links_counted_separately(self):
        q = self.page(self.ev, "/qa/spa")["link_quality"]
        self.assertEqual(q["fragment_only"]["count"], 2)
        self.assertEqual(q["fragment_only"]["examples"], ["#about", "#work"])
        self.assertEqual(q["hash_only_count"], 1)  # bare "#" stays non-crawlable
        links = self.page(self.ev, "/qa/links")["link_quality"]
        self.assertEqual((links["hash_only_count"], links["fragment_only"]["count"], links["js_bound_href"]["count"]), (2, 0, 0))

    # fix 5
    def test_nav_links_outside_sample_checked(self):
        n = self.ev["nav_link_check"]
        self.assertFalse(n["capped"])
        sampled = {path_of(u) for u in self.ev["pages_analyzed"]}
        broken = {path_of(b["url"]): b for b in n["broken"]}
        self.assertIn("/vs-matomo", broken)
        self.assertEqual(broken["/vs-matomo"]["status"], 404)
        self.assertEqual(path_of(broken["/vs-matomo"]["from"]), "/")
        self.assertFalse(sampled & set(broken))
        self.assertGreaterEqual(n["checked"], 2)
        # targets already fetched by internal_link_checks are reused, not fetched twice
        nav_probes = {path_of(p["url"]) for p in self.ev["probes"] if p["purpose"] == "nav-link"}
        self.assertFalse(nav_probes & {path_of(r["url"]) for r in self.ev["internal_link_checks"]["results"]})

    # fix 6 (negative): fixture sitemap lastmods differ, no shared dateModified
    def test_no_identical_dates_on_varied_site(self):
        self.assertIsNone(self.ev["dates"]["identical_across_pages"])

    # fix 9
    def test_evidence_md_mentions_new_fields(self):
        self.assertIn("forced", self.md)
        self.assertIn("Nav links outside the sample", self.md)
        self.assertIn("js-bound", self.md)


class CollectV4BigNav(unittest.TestCase):
    """A nav longer than the per-page link cap: nav links still count as inbound, and the nav check is capped at 30."""

    @classmethod
    def setUpClass(cls):
        with FixtureSite(big_nav=True) as site, tempfile.TemporaryDirectory() as tmp:
            cls.ev = run_collect(site.url, Path(tmp) / "o", "--max-pages", "25", "--alt-host", f"localhost:{site.port}")

    def test_pages_linked_from_nav_are_not_orphans(self):
        orphans = {path_of(u) for u in self.ev["orphans"]["possible_orphans"]}
        self.assertFalse({p for p in orphans if p.startswith("/tools/")}, orphans)
        self.assertIn("/jobs/engineer", orphans)  # still a hint for pages no sampled page links to

    def test_nav_link_check_capped(self):
        n = self.ev["nav_link_check"]
        self.assertTrue(n["capped"])
        self.assertEqual(n["checked"], 30)
        self.assertTrue(all(b["status"] == 404 for b in n["broken"]))
        nav_probes = [p for p in self.ev["probes"] if p["purpose"] == "nav-link"]
        self.assertTrue(nav_probes)
        self.assertLessEqual(len(nav_probes), 30)
        self.assertTrue(all(p["method"] == "HEAD" for p in nav_probes))
        self.assertEqual(self.ev["cost"]["probes"], len(self.ev["probes"]))


class CollectV4HostAndDates(unittest.TestCase):
    """Target host redirects to the canonical host; every page carries the same build-time date."""

    STAMP = "2026-12-01T00:00:00Z"

    @classmethod
    def setUpClass(cls):
        with FixtureSite(sitemap_alt=True, sitemap_extra=["/old-url"], build_stamp=cls.STAMP) as site, \
                tempfile.TemporaryDirectory() as tmp:
            cls.ev = run_collect(f"http://localhost:{site.port}", Path(tmp) / "o", "--max-pages", "10")

    # v5 fix 2: links on the final host are internal even though the target host was different
    def test_site_host_follows_final_host(self):
        home = self.ev["pages"][0]
        self.assertEqual(path_of(home["url"]), "/")
        self.assertNotIn("127.0.0.1", home["links"]["external_hosts"])
        self.assertIn("/pricing", home["links"]["internal_paths_all"])
        self.assertEqual(self.ev["final_host"], "127.0.0.1")

    # fix 4
    def test_sitemap_redirect_only_when_that_url_redirects(self):
        red = {path_of(u) for u in self.ev["sitemap"]["sample_issues"]["redirected"]}
        self.assertNotIn("/", red)  # the redirect belonged to the localhost target, not the sitemap URL
        self.assertIn("/old-url", red)

    # fix 6
    def test_identical_modified_date_across_pages(self):
        same = self.ev["dates"]["identical_across_pages"]
        self.assertIsNotNone(same)
        self.assertEqual(same["value"], self.STAMP)
        self.assertGreaterEqual(same["pages"], 3)
        self.assertEqual(same["source"], "article:modified_time, dateModified")  # /blog/post-1 has JSON-LD, the rest the meta


class MetaRefreshMobile(unittest.TestCase):
    # fix 2
    def test_mobile_parity_follows_root_meta_refresh(self):
        with FixtureSite(root_refresh=True) as site, tempfile.TemporaryDirectory() as tmp:
            ev = run_collect(site.url, Path(tmp) / "o", "--max-pages", "3", "--alt-host", f"localhost:{site.port}")
        m = ev["mobile"]
        self.assertEqual(path_of(m["url"]), "/docs/start")
        self.assertEqual(m["differences"], [])
        self.assertEqual(m["meta_refresh_followed"]["target"], "/docs/start")


class CollectV5EvidenceFixes(unittest.TestCase):
    """v5: exact hrefs in link checks, bot table, JSON-LD as written, UA-only block severity, csv pointer."""

    @classmethod
    def setUpClass(cls):
        cls.site = FixtureSite(slash_link=True, long_jsonld=True).__enter__()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "o"
        cls.ev = run_collect(cls.site.url, cls.out, "--max-pages", "2", "--bot-pages", "0", "--no-headless",
                             "--alt-host", f"localhost:{cls.site.port}")
        cls.md = (cls.out / "evidence.md").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.site.__exit__(None, None, None)
        cls.tmp.cleanup()

    # fix 1
    def test_internal_link_checked_as_written(self):
        res = {path_of(r["url"]): r for r in self.ev["internal_link_checks"]["results"]}
        self.assertIn("/qa/slash/", res, list(res))
        self.assertNotIn("/qa/slash", res)
        self.assertEqual(res["/qa/slash/"]["status"], 200)
        self.assertFalse(res["/qa/slash/"]["redirect_history"])
        self.assertNotIn("#", res["/qa/slash/"]["url"])
        self.assertNotIn("/qa/slash/", {path_of(r["url"]) for r in self.ev["internal_link_checks"]["redirected"]})

    # fix 4
    def test_bot_table_in_evidence_md(self):
        self.assertIn("## AI and search bots", self.md)
        sec = self.md.split("## AI and search bots", 1)[1].split("\n## ", 1)[0]
        self.assertIn("| bot | operator | purpose | robots / (group) | HTTP | same HTML |", sec)
        rows = {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[1:-1]] for l in sec.splitlines() if l.startswith("| ") and not l.startswith("| bot")}
        self.assertEqual(rows["Claude-SearchBot"], ["Claude-SearchBot", "Anthropic", "search", "yes (*)", "403", "no"])
        self.assertEqual(rows["PerplexityBot"][3], "no (PerplexityBot)")
        self.assertEqual(rows["GPTBot"][2], "training")
        self.assertEqual(rows["Googlebot"][4:], ["200", "yes"])
        self.assertEqual(rows["Google-Extended"][4:], ["not fetched", "—"])

    # fix 5
    def test_jsonld_values_as_written_and_untruncated(self):
        sec = self.md.split("### JSON-LD nodes", 1)[1].split("\n## ", 1)[0]
        self.assertIn(f'"url": "{self.site.url}"', sec)
        self.assertNotIn('"url": ""', sec)
        self.assertIn('"name": "Acme Analytics International Holdings"', sec)
        for i in range(8):
            self.assertIn(f"https://social{i}.example/acme-analytics-official-profile-page-{i}", sec)

    # fix 6
    def test_ua_only_block_is_warn_robots_block_is_blocker(self):
        flags = self.ev["flags"]
        blockers = " | ".join(f for f in flags if f.startswith("BLOCKER"))
        self.assertIn("PerplexityBot", blockers)
        self.assertNotIn("Claude-SearchBot", blockers)
        warns = [f for f in flags if f.startswith("WARN") and "Claude-SearchBot" in f]
        self.assertEqual(len(warns), 1, flags)
        self.assertIn("403", warns[0])
        self.assertIn("PerplexityBot", self.ev["ai_bots_summary"]["search_or_user_blocked"])
        self.assertIn("Claude-SearchBot", self.ev["ai_bots_summary"]["search_or_user_blocked"])

    def test_search_engine_ua_block_stays_blocker(self):
        c = load_collect()
        rows = [
            {"bot": "Googlebot", "role": "search", "blocked": True, "block_reason": "HTTP 403", "robots_policy": {"allowed": True}},
            {"bot": "Claude-User", "role": "user", "blocked": True, "block_reason": "HTTP 403", "robots_policy": {"allowed": True}},
            {"bot": "OAI-SearchBot", "role": "search", "blocked": True, "block_reason": "robots.txt", "robots_policy": {"allowed": False}},
            {"bot": "GPTBot", "role": "training", "blocked": True, "block_reason": "robots.txt", "robots_policy": {"allowed": False}},
        ]
        flags = c.bot_block_flags(rows)
        blockers = " ".join(f for f in flags if f.startswith("BLOCKER"))
        warns = " ".join(f for f in flags if f.startswith("WARN"))
        self.assertIn("Googlebot", blockers)
        self.assertIn("OAI-SearchBot", blockers)
        self.assertIn("Claude-User", warns)
        self.assertNotIn("Claude-User", blockers)
        self.assertNotIn("GPTBot", blockers + warns)

    def test_blocker_then_warn_order_in_md(self):
        sec = self.md.split("## Flags", 1)[1].split("\n## ", 1)[0]
        sev = [l[2:].split(" ", 1)[0] for l in sec.splitlines() if l.startswith("- ")]
        firsts = [x for x in sev if x in ("BLOCKER", "WARN")]
        self.assertEqual(firsts, sorted(firsts))  # BLOCKER before WARN
        self.assertEqual(sev[:len(firsts)], firsts)

    # fix 7
    def test_prompt_tracking_pointer_last_line(self):
        last = self.md.rstrip("\n").splitlines()[-1]
        self.assertIn("prompt-tracking.csv", last)
        self.assertIn("reference/prompt-tracking.md", last)


class DefaultOutDir(unittest.TestCase):
    # fix 8
    def test_default_out_dir_uses_system_temp(self):
        with FixtureSite() as site, tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if k != "CRUX_API_KEY"}
            env["TMPDIR"] = tmp
            proc = subprocess.run([sys.executable, str(COLLECT), site.url, "--max-pages", "1", "--bot-pages", "0",
                                   "--timeout", "5", "--no-headless"], capture_output=True, text=True, timeout=300, env=env)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((Path(tmp) / "seo-audit" / "127.0.0.1" / "evidence.json").exists(), proc.stdout)
        helptext = subprocess.run([sys.executable, str(COLLECT), "--help"], capture_output=True, text=True).stdout
        self.assertNotIn("/tmp/opencode", helptext)
        self.assertNotIn("/tmp/opencode", COLLECT.read_text(encoding="utf-8"))
