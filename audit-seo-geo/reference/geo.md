# GEO mode

Scores whether AI answer engines (Google AI Overviews and AI Mode, Bing/Copilot, ChatGPT search, Claude, Perplexity, Apple, Meta, Amazon) can retrieve and cite the site, from public HTML/HTTP only. Checks, weights and spec ids live in `rubric.json`; this file says how to judge them. Spec ids (GEO-nn, SEO-nn) point to the spec `research/audit-seo-geo/criteria-spec.md` in the source repository.

**What the GEO score is.** It measures eligibility and access: can each engine fetch, read and use the pages. It is not a visibility score. Visibility differs per engine and changes between runs (spec G-P5, G-P6), and only repeated measurement shows it (`own_geo_recuperabilidade`, `reference/prompt-tracking.md`). Say this in the summary whenever the GEO score is shown.

**What GEO does not reward.** Google says AI features need no special files, markup or Markdown (G-P4), and formatting, schema and `llms.txt` show no measurable causal effect on citation (G-P3). Those live in `popular.md`.

## Judging a check

- **Result → score.** `pass` = 1, `fail` = 0, `partial` = the fraction in the anchor (0.5 when none is named). `na` when the profile rules the check out or the owner deliberately opts out of that engine. `unverifiable` when the evidence that would decide it is missing; name it.
- **Sample.** Judge the home and the sampled pages meant to be cited. A defect on the home or a key page decides the result.
- **Exclusion checks** cap their category at 49 when they fail; fail only on clear evidence.
- **Robots matching.** For each bot, the effective robots.txt group is the most specific user-agent group that names it; with none, `*` applies. Apply that group to each sampled URL.
- **Three kinds of bot, never mixed.** Search/citation bots decide whether an engine can cite the site (scored). User-triggered fetchers act for a person and are mostly outside robots.txt (reported; firewall is owner-only, `own_geo_firewall_fetchers`). Training bots decide model training only (`geo_bots_treino`, informational, never a failure).

## Profile

GEO needs only three facts, recorded in `profile.notes` with their evidence:
- **Type** (same list and rules as SEO mode: blog, ecommerce, local, docs, portfolio, news, saas, institucional; pick by the home's purpose and the largest sections). It switches on `geo_data_visivel` (blog, news, ecommerce, docs) and the indicator `ind_geo_especificidade` (ecommerce, local, docs).
- **`js_heavy`**: the raw HTML lacks the main text, links or head tags that the visible page has. Switches on `geo_html_inicial` and the inherited `seo_render_js`.
- **`has_documents`**: the site serves PDFs or document files as content. Switches on `geo_tipo_conteudo`.

YMYL does not change any GEO anchor.

## Category weights

Portões herdados 40 · Acesso por operador 45 · Formato e atualidade 15.
Being retrieved is the precondition for being cited (G-P1), and access is decided per operator and per purpose (G-P2), so the gates and per-operator access carry 85. Format and freshness carry 15 because their evidence is a single vendor measurement (GEO-14) or a controlled-benchmark association (GEO-17), not a platform rule. A category whose checks are all `na` drops out and the others are re-weighted.

## Portões herdados do SEO

Spec B.2: a page outside the engine's index, blocked or unrenderable is not cited. These SEO checks are part of GEO with their SEO result and weight.

| spec (B.2) | inherited check |
|---|---|
| SEO-01, 11 | `seo_status_http` |
| SEO-02 | `seo_404_real` |
| SEO-07 | `seo_noindex` |
| SEO-10 | `seo_acesso_googlebot` |
| SEO-12, 13 | `seo_formato_tamanho` |
| SEO-03, 04, 05, 06 | `seo_robots_bloqueio`, `seo_robots_arquivo`, `seo_controle_indice` |
| SEO-15, 16 | `seo_render_js` |
| SEO-27, 28 | `seo_links_rastreaveis`, `seo_orfas` |
| SEO-36 | `seo_sitemap` |
| SEO-48 | `seo_datas` |
| SEO-75, 76, 78 | `seo_cloaking`, `seo_stuffing`, `seo_escala` |

- **Mode `both`:** reuse the SEO result; judge nothing twice.
- **Mode `geo` alone:** read the "Judging a check" section of `seo.md`, then judge exactly these checks with their anchors: `seo_datas`, `seo_cloaking`, `seo_stuffing` and `seo_escala` are in `seo-checks-page.md`, the rest in `seo-checks-crawl.md`. Read only those blocks (each starts with the bold check id), then continue here.
- **SEO-09** is the one B.2 gate scored on the GEO side: `geo_google_ia` reads the same snippet directives as AI-input controls, so inheriting `seo_diretivas_restritivas` too would count `nosnippet` twice.
- **SEO-60–67, 72, 74** (content quality) are SEO indicators with no score. They do not change the GEO score; run mode `both` to see them.

## Acesso por operador de IA

For every operator check, quote the effective robots.txt group and the result for the home and one key URL. When the collector also fetched with the bot's user-agent, quote status and whether the content matched the browser's. A UA fetch proves little either way (real crawlers come from published IPs), so it can lower a pass to partial but never turn a robots.txt allow into a fail.

| operator | search / citation (scored) | user-triggered fetch (reported) | training (informational) |
|---|---|---|---|
| Google | Googlebot, via the SEO gates + snippet controls | Google-Agent (firewall) | Google-Extended |
| Microsoft | Bingbot, via `seo_robots_bloqueio` + Bing preferences | n/d | `ai-training` preference |
| OpenAI | OAI-SearchBot | ChatGPT-User ("rules may not apply") | GPTBot |
| Anthropic | Claude-SearchBot | Claude-User (honours robots.txt, scored with search); Claude-Agent (firewall) | ClaudeBot |
| Perplexity | PerplexityBot | Perplexity-User ("generally ignores") | none |
| Apple | Applebot (no own group → follows Googlebot's rules) | n/d | Applebot-Extended |
| Meta | Meta-WebIndexer | Meta-ExternalFetcher ("may bypass") | meta-externalagent |
| Amazon | Amzn-SearchBot | Amzn-User ("may not follow all") | Amazonbot (`noarchive`) |
| Common Crawl | n/a | n/a | CCBot |

**`geo_google_ia`** · GEO-01 · W9 · exclusion
- Look at: on key pages, `nosnippet`, `max-snippet` and `data-nosnippet` in meta `robots`/`googlebot` and `X-Robots-Tag`, read as limits on direct input to AI Overviews and AI Mode; how much of the main content sits inside `data-nosnippet`.
- Evidence: `§ Page anomalies` (directives), `§ Flags` · `snippet_blocked_pages`, `pages[].{snippet,robots_directives}`; share of text inside `data-nosnippet` from `pages/`
- Pass: no restriction on key pages, or only on parts the owner wants out of AI answers (cookie text, legal notes).
- Partial 0.5: `max-snippet` with a positive limit, or `data-nosnippet` around part of the main content.
- Fail: `nosnippet` or `max-snippet:0` on a key page, or `data-nosnippet` around most of the main content, with no stated intent.
- FP: `max-snippet:-1` is unlimited. The Search Console "Search generative AI" control is owner-only (`own_geo_controle_ia`).

**`geo_bing_copilot`** · GEO-07 · W5
- Look at: meta `bingbot`/`BingBot` and `X-Robots-Tag` values for `ai-grounding` and `ai-training`; `NoArchive`/`NoCache` used as the only AI control; `data-nosnippet` on main content. Bing preferences take effect on 2027-02-01; `NoArchive`/`NoCache` stop counting as a preference after 2027-03-01; quote the date in the note.
- Evidence: `§ Page anomalies` (AI prefs), `§ robots.txt` · `pages[].{ai_prefs,meta_tags.bingbot,robots_directives}`, `robots.bingbot_group`
- Pass: no grounding opt-out on key pages (or a stated one), and no reliance on `NoArchive`/`NoCache` alone.
- Partial 0.5: `NoArchive`/`NoCache` as the only AI control, or `data-nosnippet` around part of the main content.
- Fail: grounding disallowed on key pages with no stated intent.
- FP: `ai-training` disallowed is a training choice; report it in `geo_bots_treino`. Index presence in Bing is owner-only (Bing Webmaster Tools).

**`geo_openai`** · GEO-04 · W9 · exclusion
- Look at: the effective group for `OAI-SearchBot`; the UA fetch if present. Report `ChatGPT-User` separately (robots.txt may not apply to it).
- Evidence: `§ AI bots` · `ai_bots[OAI-SearchBot|ChatGPT-User]`, `robots.{ai_bot_policy,bot_groups}`
- Pass: allowed on the home and key URLs.
- Partial 0.5: allowed in robots.txt but the UA fetch gets 403 or a challenge (possible WAF block, confirm with `own_geo_firewall_fetchers`), or blocked on one content section only.
- Fail: disallowed on the home or key URLs, explicitly or through `*`.
- FP: a `GPTBot` block is training only and never counts here. Changes take about 24 h to apply on OpenAI's side.

**`geo_anthropic`** · GEO-06 · W6
- Look at: effective groups for `Claude-SearchBot` and `Claude-User`; `Crawl-delay` for them (honoured).
- Evidence: `§ AI bots` · `ai_bots[Claude-SearchBot|Claude-User]`, `robots.{ai_bot_policy,crawl_delay}`
- Pass: both allowed on key URLs.
- Partial 0.5: one of the two blocked, or a `Crawl-delay` so large it throttles a small sample.
- Fail: both blocked on key URLs.
- FP: a `ClaudeBot` block is training only. IP blocks "may not work correctly" for Anthropic; this is robots.txt-based.

**`geo_perplexity`** · GEO-05 · W8 · exclusion
- Look at: effective group for `PerplexityBot`; UA fetch if present. Report `Perplexity-User` separately (it generally ignores robots.txt).
- Evidence: `§ AI bots` · `ai_bots[PerplexityBot|Perplexity-User]`, `robots.{ai_bot_policy,crawl_delay}`
- Pass: allowed on the home and key URLs.
- Partial 0.5: allowed but the UA fetch is challenged, or blocked on one section.
- Fail: disallowed on the home or key URLs.
- FP: Perplexity does not train foundation models with PerplexityBot; a block here is a search opt-out.

**`geo_apple`** · GEO-08 · W5
- Look at: the effective group for `Applebot` (without its own group, Googlebot's rules apply); JS and CSS needed for rendering allowed for it; pages with `isAccessibleForFree: false` in JSON-LD (not used as AI context).
- Evidence: `§ AI bots` (Applebot), `§ robots.txt` (blocked resources), `§ Structured data` · `ai_bots[Applebot]`, `robots.blocked_resources` (Googlebot and Bingbot; Applebot without its own group follows Googlebot), `pages[].structured_data.paywall_markup`
- Pass: allowed, with rendering resources open.
- Partial 0.5: allowed but JS or CSS needed for the main content blocked.
- Fail: disallowed on key URLs.
- FP: `Applebot-Extended` is training only. Paywalled pages marked `isAccessibleForFree: false` are intended; note them.

**`geo_meta`** · GEO-09 · W4
- Look at: effective group for `Meta-WebIndexer`.
- Evidence: `§ AI bots` · `ai_bots[Meta-WebIndexer]`, `robots.ai_bot_policy`
- Pass: allowed. Fail: disallowed on key URLs. Partial 0.5: blocked on some sections.
- FP: `meta-externalagent` is the training and indexing bot, reported in `geo_bots_treino`.

**`geo_amazon`** · GEO-10 · W4
- Look at: effective group for `Amzn-SearchBot`; meta `noindex`/`none` (apply to all three Amazon agents); `noarchive` (keeps content out of training only).
- Evidence: `§ AI bots`, `§ Page signals` (robots) · `ai_bots[Amzn-SearchBot]`, `pages[].{noindex,ai_prefs.noarchive}`
- Pass: allowed and no `noindex`/`none` on key pages. Fail: disallowed on key URLs. Partial 0.5: blocked on some sections.
- FP: `noarchive` is a training choice. Amazon does not honour `crawl-delay`.

**`geo_bots_treino`** · GEO-03, 11, 13 · informational, weight 0
- Report, never score: the effective policy for GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, meta-externalagent, Amazonbot and CCBot (allowed, blocked, or decided by `*`); and emerging preference signals if present: user-agent `__usage_ai-training`, `Content-Usage` (IETF aipref, a draft that does "not reflect consensus"), `Content-Signal` (Cloudflare; "some companies might simply ignore them").
- Google-Extended: per Google it does not affect inclusion in Search, AI Overviews or AI Mode; it governs training and grounding outside Search (Gemini app). One observational study (data from Dec 2025, before the 2026 Search Console control) found sites blocking it less likely to be retrieved by AI Overviews. State both and call it contested.
- Evidence: `§ AI bots`, `§ robots.txt` (AI prefs), `§ Flags` · `ai_bots_summary.{training_blocked,by_operator}`, `robots.{ai_preferences,bot_groups}`, `pages[].ai_prefs.x_robots_ai`
- Record `result: "na"` and `score: null` (it has no weight, so coverage is untouched), the robots.txt groups as evidence, and the per-bot policy in the note. Keep it out of actions unless the owner asks about training.

## Formato e atualidade

**`geo_html_inicial`** · GEO-14 · W2 · `js_heavy`
- Look at: the raw HTML (before any JavaScript) of the key pages: main text, headings, links.
- Evidence: `§ Page anomalies` (JS shell), `§ Pages` (words) · `pages[].{js_shell_suspected,text_chars,links.anchor_count}`, `headless.pages[].raw_*`
- Pass: main content and links in the initial HTML.
- Partial 0.5: main text present but key blocks (pricing, project details, docs body) only after JS.
- Fail: an empty shell; the content appears only after JS.
- FP: the evidence is a vendor log study from Dec 2024 (ChatGPT and Claude fetch but do not execute JS) plus Anthropic's fetch tool and Common Crawl docs; say so in the note. Google and Apple render JS, so this check is about the other engines.

**`geo_tipo_conteudo`** · GEO-15 · W1 · `has_documents`
- Look at: Content-Type of documents and content files.
- Evidence: `§ Site` (Files), `§ Endpoints` · `pages[].content_type`, `resources.files[].content_type_ok`
- Pass: HTML, plain text or PDF. Fail: useful content only as images, Office files or other types without an HTML or PDF version. Partial 0.5: some documents only in other types.
- FP: the accepted set comes from one tool's docs and "can expand without notice".

**`geo_data_visivel`** · GEO-17 · W2 · blog, news, ecommerce, docs
- Look at: on time-sensitive pages (news, prices, versions, schedules, "best X in 2026"), a visible publish or update date, `<time>`, or `datePublished`/`dateModified`. Whether that date is correct is `seo_datas`.
- Evidence: `§ Dates, authors and trust` · `pages[].{dates.visible,time_count,dates.date_published,dates.date_modified}`
- Pass: time-sensitive pages show a date.
- Partial 0.5: date only in markup, not visible. Partial 0.25: visible date older than the facts it presents as current.
- Fail: time-sensitive pages without any date.
- FP: evergreen pages need no date; leave them out of the sample for this check. When no sampled page is time-sensitive, the result is `na` (nothing to judge), not `unverifiable`. On docs, a visible version marker ("v5", "API 2024-10") counts as the date signal.

## Indicators (judgement, no score)

Same rules and signal levels as SEO mode: `forte`, `moderado`, `fraco`, `nao_avaliado`; URL plus exact quote; no score. The studies behind these are observational or controlled benchmarks with 2–5 documents in context; none shows that editing a real site changes citation in production (spec B.6). Write that once in the indicators section.

| id | forte when the quote shows… | fraco when… |
|---|---|---|
| `ind_geo_relevancia` | the title and the best paragraph of the key page use the terms and intent of the owner's target queries (for ChatGPT the title effect was null; the paragraph matters more) | the page never states plainly what it answers for those queries; without target queries from the owner, Search Console or Bing AI Performance → `nao_avaliado` |
| `ind_geo_especificidade` | concrete facts in the text: prices, specs, coverage, evidence, neutral tone | marketing copy without specifics; prices or specs only in images or PDFs |
| `ind_geo_evidencia` | data, examples and entities consistent across text, images and video, and current | facts that contradict each other across pages, or stale facts presented as current |

Evidence for indicators: `§ Text and content` plus the saved HTML in `pages/` (`pages[].saved_html`); quote from `pages/`, never from the 240-character excerpt. `ind_geo_relevancia`: `§ Pages` (title) and the paragraphs in `pages/`; the owner's target queries are an input, otherwise `nao_avaliado`. `ind_geo_especificidade`: `pages[].{numbers_count,sample_numbers,years_found}` and the text in `pages/`. `ind_geo_evidencia`: `pages[].{numbers_count,links.external_hosts}`, `§ Dates, authors and trust`, `jsonld.nodes`; contradictions across pages are read from `pages/`.

## Owner checklist

List the `owner_checklist.geo` items from `rubric.json` in "Confira com acesso de dono" with their `how` path. They carry no score and do not lower coverage. OpenAI, Anthropic, Perplexity, Apple, Meta and Amazon document no citation report for owners; only Google (Search Console) and Bing (AI Performance) do, plus server logs.

## Medição

A single prompt run measures nothing: 9–27% of citation decisions change within minutes. When the owner wants visibility numbers, use `reference/prompt-tracking.md`: real queries with 3–5 paraphrases, each engine separately, repeated runs over 2–4 weeks, runs without citations in the denominator, results at brand level with intervals. Never put a measured visibility number in the score.

## Fora do escopo externo

No in-scope spec criterion is excluded from GEO mode. Owner-only and measurement items are routed to the owner checklist: Search Console AI control (GEO-02), firewall rules for user fetchers (GEO-12), Merchant Center and business listings (GEO-21), brand mentions (GEO-22), parametric knowledge (GEO-23), per-engine retrievability (GEO-24), Google and Bing AI reports (GEO-25, 26), AI crawler logs (GEO-27).
