---
name: audit-seo-geo
description: Audit a website's SEO (Google/Bing search) or GEO (AI answers — AI Overviews, ChatGPT, Claude, Perplexity, Copilot) from public evidence. Each mode gets its own 0–100 score, and every finding cites evidence and a primary source. The HTML report ends with a fix-it prompt for the owner's coding agent. Use it when someone asks to audit, analyse, score or compare a site's search or AI visibility, or asks why a site isn't found or cited. Typical asks: "analisa o SEO desse site", "como esse site aparece no ChatGPT", "auditoria GEO".
---

# SEO / GEO audit

An external audit built from what the site serves publicly. Every scored check traces back to a criterion in a source-backed spec, and every claim in the report points at evidence the collector recorded. Rankings, traffic and AI citations that were not measured stay out of the report; they belong in the owner checklist.

## Steps

Script and reference paths below are relative to this skill's folder.

1. **Pick the mode.**
   - `seo` covers search engines: "SEO", "Google", "busca", "indexação".
   - `geo` covers AI answers: "GEO", "AEO", "IA", "ChatGPT", "citado".
   - `both` applies when both are named or a full audit is asked for.
   - If the ask fits neither, ask one question.
   - When the user asks how the site ranks or whether Google has indexed it, say that an external audit shows whether Google can crawl, index and present it; real index state, queries and positions live in Search Console (owner checklist).
   - When the user asks whether or how often the site is cited, say up front that GEO measures access and eligibility, not citations, and offer the prompt-tracking protocol in `reference/prompt-tracking.md` as the way to measure citations.

   Done when the mode is set.
2. **Set the target.** Normalise the URL: add `https://` when only a domain is given; with no URL, use the site in the current directory. The evidence dir is the collector's default, `<system temp>/seo-audit/<host>/`, unless the user names one; `report.json` lives in it. The report is `./seo-geo-report-<host>.html`, unless the user names a path.
3. **Collect.** Run `python3 scripts/collect.py <url> --out <dir> --max-pages 10`.
   - When pages that matter for the site's type are missing from the sample, rerun with `--urls /a,/b`, taking the paths from the home's navigation links in the first evidence rather than guessing; these pages are added on top of the sample, and the rerun rewrites the evidence dir, so read the new `evidence.md`. By type: saas → pricing, a feature page, the docs home, a comparison or alternatives page; ecommerce → a category and a product; local → contact or locations; docs → a guide and an API reference page; blog/news → two recent articles; portfolio → two case pages.
   - When `evidence.md` reports no headless render and the site may be `js_heavy`, the render checks become `unverifiable`. Tell the user that `pip install playwright && playwright install chromium` enables them; leave the install to them.
   - Read `evidence.md` in full; it opens with the flags, blockers first.
   - Open `evidence.json` or `pages/` only to quote a detail.
4. **Profile the site.** Using the evidence and the home page's copy, choose:
   - the type: blog, ecommerce, local, docs, portfolio, news, saas or institucional;
   - YMYL yes/no;
   - the features that turn on conditional checks: `js_heavy`, `multilingual`, `article_pages`, `has_video`, `has_structured_data`, `has_review_markup`, `has_ads_or_modals`, `faceted_or_paginated`, `paid_or_ugc_links`, `sitemap_relevant`, `large_site`, `has_documents`.

   The profile rules are in the mode file. Done when each choice has a one-line reason grounded in the evidence.
5. **Scaffold.** Run `python3 scripts/scaffold_report.py <dir> --mode <mode> --profile-type <type> [--ymyl] [--features a,b] --site-name "<Name>"` (`multilingual` goes in `--features`). Non-applicable checks come prefilled as `na`, and each check carries a read-only `_rubric` hint with its weight and exclusion flag. Rerunning it after a profile change keeps what is already filled; `--fresh` starts over.
6. **Evaluate.**
   - Read the mode files:
     - `seo`: `reference/seo.md`, `reference/seo-checks-crawl.md`, `reference/seo-checks-page.md`, and the blocks of `reference/seo-conditional.md` that the profile turns on;
     - `geo`: `reference/geo.md`, which says which SEO blocks it inherits;
     - `both`: all of the above.

     Then read `reference/popular.md` and `reference/report-schema.md`.
   - Fill every check, indicator, popular item and owner item in `report.json`:
     - scored checks get a `result` with evidence quoted from the collector;
     - indicators get a `signal` and a quote, and never a score;
     - popular practices are worded as the file shows.
   - Write the actions last, from the failed and partial checks, ranked by weight × gap ÷ effort. At most 3 are `agora`.
   - Write everything into one patch file that mirrors `report.json` and apply it with `python3 scripts/fill_report.py <dir>/report.json <patch.json>`. It merges entries by `id`, runs verify, and lists what is still pending (null results, failed checks that need an action) without failing, so the checks can go in one patch and the actions in the next. Each check's `_rubric` hint names its source keys; `--list-sources` prints them all.

   Done when the scaffold has no `null` left.
7. **Verify.**
   1. Run `python3 scripts/verify_report.py <dir>/report.json` and fix every error until it exits 0.
   2. Then do a sceptical pass. For every failed check of weight ≥ 8 and every action, reopen the evidence and confirm that the quoted `observed` text is really there. Correct whatever isn't.

   Done when verify passes and every such item has been re-read against the evidence.
8. **Render.** Run `python3 scripts/render_report.py <dir>/report.json --out <report.html>`. It writes the report plus `metodologia.html`, and computes every score itself. Reply with:
   - both paths;
   - each mode's score and band, and any "Bloqueio";
   - the coverage;
   - the first actions;
   - a note that the report ends with a prompt to paste into the owner's coding agent.

## Judgement

- **Evidence over belief.**
  - A check scores only what the collector or a quoted page shows.
  - When the probe could not run, or the signal needs owner access, the result is `unverifiable`, never `fail`. A missing analytics tag in the HTML is unverifiable, not absent.
- **Indicators are judgement.** Content quality, E-E-A-T and relevance are reported as signals with quotes. No study validates an LLM as a scorer for them, so they stay out of every score.
- **Training bots are a business decision.** Blocking GPTBot, ClaudeBot, Google-Extended or CCBot leaves the site in search and AI answers. Only the search and user-fetch bots gate access.
- **Popular practices get an answer, not a grade.** `llms.txt`, FAQ markup, word counts, title lengths and similar items are evaluated in their own section, outside the mode scores, with the evidence for why. That way a reader who believes in them sees the question taken seriously.

## Files

| File | When |
|---|---|
| `reference/seo.md`, `reference/geo.md` | Step 4 for the profile rules; step 6 for judging, for the selected mode only. |
| `reference/seo-checks-crawl.md`, `reference/seo-checks-page.md` | Step 6, SEO anchors (all of them in `seo`/`both`; only the inherited blocks in `geo`). |
| `reference/seo-conditional.md` | Step 6, only the blocks whose feature or type the profile turned on. |
| `reference/popular.md` | Step 6. |
| `reference/report-schema.md` | Step 6: the `report.json` contract and good/bad action examples. |
| `reference/prompt-tracking.md` | When proposing how to measure AI visibility (GEO owner checklist), or when asked. |
| `reference/rubric.json`, `reference/sources.json` | Machine data for the scripts; no need to read. |
| `MAINTAINING.md` | Only when changing the skill itself. |

## Output language

Write `report.json` prose in the user's language, pt-BR by default, with full diacritics; verify rejects stripped accents. The report template is pt-BR.
