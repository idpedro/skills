# SEO mode

Scores how well Google and Bing can fetch, render, index and present the site, from public HTML/HTTP only. Every check, weight and spec id lives in `rubric.json`; this file says how to judge each one. Spec ids (SEO-nn) point to the spec `research/audit-seo-geo/criteria-spec.md` in the source repository.

## Judging a check

- **Result → score.** `pass` = 1, `fail` = 0, `partial` = the fraction in the anchor (0.5 when the anchor names none). `na` when the profile or `applies_when` rules the check out. `unverifiable` when the evidence that would decide it is missing (collector gap, no headless render, no CrUX data); it lowers coverage, so name what is missing in the note.
- **Site-level verdict from a sample.** Judge the sampled pages (≤ 10, stratified by section). A defect on the home or on a page meant to rank decides the result; the same defect only on secondary pages is usually `partial`. Quote the URL and what was observed.
- **Indexable pages only.** Login, cart, account, search-results and thank-you pages may legitimately be 401, `noindex` or blocked; leave them out of every "page meant to rank" test.
- **Intent.** A restriction the owner asked for (staging, private section, opt-out) is not a defect: record `pass` with a note, and keep it out of actions.
- **Exclusion checks** (`exclusion: true`) cap their category at 49 when they fail. Fail them only on clear evidence; when evidence is ambiguous, use `partial` or `unverifiable` and say what would settle it.
- **Spam category.** Fail only on an unambiguous, quotable pattern. Suspicion goes in the note with `pass` or `partial`.

## Profile

Decide before scoring and write the reason in `profile.notes`.

**Type** (one): the purpose of the home plus the largest sitemap sections.
- `blog`: dated articles are most URLs. `news`: frequent dated reporting, bylines, sections like politics or sport.
- `ecommerce`: product and category pages with prices and cart. `local`: a physical business serving an area (address, hours, phone).
- `docs`: reference, guides, API pages. `saas`: product marketing for software sold by subscription, often with docs and blog under it.
- `portfolio`: a person or studio showing their work. `institucional`: an organization's presence without any of the above as the main purpose.
- Mixed sites: pick the type that matches the home's purpose and switch on the other type's conditional checks through `applies_when` (a SaaS blog still has `article_pages`).

**YMYL** (true/false): the topic can affect health, money, safety, legal rights or civic life, or the site takes payments or sensitive personal data. YMYL raises the bar for the quality indicators (expertise, trust, accuracy). It changes no scored anchor.

**Features** (`applies_when` ids, defined in `rubric.json`): set each from evidence and name the evidence. `js_heavy` is the important one: set it when the raw HTML lacks the main text, links or head tags that the rendered page or the visible page has.

**What each type turns on** (core checks apply everywhere):

| type | conditional checks and indicators switched on |
|---|---|
| blog | `seo_datas`, `seo_rel_links` (if paid/UGC links), `seo_facetas_paginacao` (archives); `ind_experiencia`, `ind_atualidade`, `ind_reviews_produto` |
| news | `seo_news`, `seo_datas`, `seo_imagens_descoberta`, `seo_sitemap` (always relevant); `ind_atualidade` |
| ecommerce | `seo_facetas_paginacao`, `seo_categorias_vazias`, `seo_imagens_descoberta`, `seo_schema_reviews` (if review markup); `ind_experiencia`, `ind_atualidade`, `ind_reviews_produto` |
| local | `seo_nap_local`, `seo_schema_reviews` (self-serving stars); `ind_atualidade`; owner `own_seo_perfil_empresa` |
| docs | `seo_formato_tamanho` covers PDFs; `ind_experiencia`, `ind_atualidade`, `ind_docs` |
| portfolio | `seo_imagens_descoberta`; `ind_experiencia`, `ind_portfolio` (contact by e-mail or social link is enough unless YMYL) |
| saas | `ind_docs`, `ind_comparativos_saas`; `ind_confianca` weighs payment and password handling |
| institucional | core only |

Small, well-linked sites (≤ ~500 pages): `seo_sitemap` is `na` when no sitemap exists; `seo_orcamento_rastreio` is `na`.

## Category weights

Acesso 25 · Renderização 10 · Canônica 12 · Links 10 · Internacional 4 · Aparência 10 · Mídia 5 · Dados 5 · Experiência 5 · Spam 10 · Tipo 4.
Eligibility comes first (spec P1: only what can be fetched, rendered and indexed competes), then the signals that settle which URL competes (P2), then spam, whose consequence is removal (P4). Appearance, media and structured data decide eligibility for presentation features, not ranking (P5). Page experience is small because only field Core Web Vitals reach ranking directly and relevance comes first (P6). A category whose checks are all `na` drops out and the others are re-weighted.

## Checks

Each block: what to look at in the evidence, where it lives (`Evidence:`), then the anchors, then the usual false positives (FP). `Evidence:` names `evidence.md` section headings as `§ Heading` and `evidence.json` paths for quoting (`pages[]` = every sampled page); a part marked `unverifiable` or read from `pages/` is not in the collector output.

### Acesso e indexação

**`seo_status_http`** · SEO-01, 11 · W10 · exclusion
- Look at: final status of the home and of each sampled indexable URL; where redirects land; any 5xx or 429 and its Retry-After; whether a failed fetch was retried.
- Evidence: `§ Pages` (st), `§ Flags`, `§ Site` (Root, Plain http), `§ Page anomalies` (redirects, Retry-After) · `pages[].status`, `pages_failed`, `pages[].retry_after`, `http_root`, `root_response_ms`
- Pass: every indexable URL ends in 200 and no 5xx/429 appears.
- Partial 0.5: a single 5xx/429 that cleared on retry, or a 4xx on one secondary indexable page.
- Fail: the home or a page meant to rank ends in 4xx/5xx or redirects into an error page; 5xx/429 persists on retry; 4xx used to throttle bots.
- FP: removed content answering 404 is correct; one-off network timeouts from the collector. Latency is reported, not scored (the spec sets no threshold). Recurrence is owner-only (`own_seo_logs_googlebot`).

**`seo_404_real`** · SEO-02 · W5
- Look at: status and body size of the invented URL; for SPAs, whether the rendered page adds `noindex` or redirects to a 404 URL.
- Evidence: `§ Site` (Forged URL) · `soft404.{status,soft_404,noindex_meta,looks_like_not_found}`
- Pass: 404 or 410; or, in a SPA, a JS-added `noindex` or redirect to a real 404 URL.
- Partial 0.5: 404 status but a redirect to the home first, or 200 with `noindex`.
- Fail: 200 with a "not found" page or the home's content (soft 404).
- FP: 410 is fine; a branded 404 page with links is fine as long as the status is 404.

**`seo_robots_bloqueio`** · SEO-03, 14 · W10 · exclusion
- Look at: the robots.txt groups; the effective group for Googlebot and for Bingbot (most specific user-agent wins; paths are case-sensitive; `*` and `$` match; longest rule wins; on a tie the less restrictive wins); that group applied to each sampled URL and to the JS, CSS and images those pages load.
- Evidence: `§ robots.txt` (named groups, blocked resources), `§ AI bots` (Googlebot, Bingbot rows; Googlebot UA on inner pages) · `robots.{groups,bot_groups,bingbot_group,blocked_resources}`, `ai_bots[].robots_policy`, `bot_page_checks[].robots_allowed`
- Pass: no indexable URL and no rendering resource is disallowed for either bot.
- Partial 0.5: only non-critical resources blocked (analytics, ad scripts, tracking pixels), or a `bingbot` group exists that drops the default rules but blocks nothing important.
- Fail: an indexable URL or a resource needed to render the main content is disallowed for Googlebot or Bingbot; or `Disallow: /` for either.
- FP: blocked admin, cart, search-result and API paths are intended; a `bingbot` group that repeats the defaults is fine.

**`seo_robots_arquivo`** · SEO-04, 05 · W9 · exclusion
- Look at: robots.txt status, redirect chain, size, encoding and BOM, host.
- Evidence: `§ robots.txt` · `robots.{status,status_semantics,bytes,over_500kib,bom,utf8_valid,redirect_hops,same_host_as_site}`
- Pass: 2xx at the host root, UTF-8 without BOM, < 500 KiB, ≤ 5 redirects; or a 4xx other than 429 (means "no restrictions").
- Partial 0.5: BOM present (the first line is invalid), size over 500 KiB (rules after the cut are ignored), or more than 5 redirects.
- Fail: 5xx, 429 or network error on robots.txt (Google stops crawling the whole site).
- FP: a missing robots.txt (404) is a pass.

**`seo_noindex`** · SEO-07 · W10 · exclusion
- Look at: meta `robots` and `googlebot` and the `X-Robots-Tag` header on each sampled page; for `js_heavy`, the rendered DOM too.
- Evidence: `§ Page signals` (robots / x-robots), `§ Flags` · `pages[].{noindex,meta_robots,x_robots_tag,robots_directives.noindex}`, `mobile.differences`, `headless.pages[].noindex` vs `raw_noindex`
- Pass: no `noindex`/`none` on pages meant to be indexed.
- Partial 0.5: `noindex` on a secondary page that the site links in its main navigation or sitemap (likely unintended, low reach).
- Fail: `noindex`/`none` on the home or on any page meant to rank.
- FP: `noindex` on search results, tag archives, thank-you pages, staging. Bing-only or other-bot-only directives belong to GEO.

**`seo_diretivas_restritivas`** · SEO-09 · W8 · exclusion
- Look at: `nosnippet`, `max-snippet`, `noimageindex`, `unavailable_after` (compare the date with today), `notranslate` (meta or `translate="no"` on `<html>`), `data-nosnippet` spans; conflicts between meta and header, and between `robots` and `googlebot` (the most restrictive applies).
- Evidence: `§ Page anomalies` (directives), `§ Flags` · `pages[].robots_directives.{restrictive,conflicts,unavailable_after,unavailable_after_expired}`, `pages[].snippet`, `snippet_blocked_pages`
- Pass: none on key pages, or each one matches a stated intent (a `data-nosnippet` on a cookie banner or legal footnote).
- Partial 0.5: `max-snippet` with a small positive value, `noimageindex` on a site where images matter (portfolio, ecommerce), `notranslate` on a multilingual audience, or `data-nosnippet` around part of the main content.
- Fail: `nosnippet`, `max-snippet:0` or an expired `unavailable_after` on a key page with no stated intent.
- FP: `max-snippet:-1` means no limit. Ask the owner when the restriction looks deliberate.

**`seo_acesso_googlebot`** · SEO-10 · W8 · exclusion
- Look at: status and body for the Googlebot user-agent versus the browser on the home and sampled pages; challenge pages (captcha, JS challenge, "checking your browser").
- Evidence: `§ AI bots` (Googlebot row, "Googlebot UA on N inner pages") · `ai_bots[Googlebot]`, `bot_page_checks[]`, `pages[].challenge_suspected`
- Pass: same 200 content for Googlebot UA and browser.
- Partial 0.5: a challenge page or 403 for the spoofed UA only. Spoofed UAs are often blocked because they come from non-Google IPs, so this is weak evidence; say so and point to `own_seo_logs_googlebot`.
- Fail: 401/403/geoblock for both the Googlebot UA and a plain browser on indexable pages, or for Googlebot while the owner confirms the WAF rule.
- FP: rate-limited collector bursts. A pass is partial proof too: real Googlebot IPs are not tested.

**`seo_formato_tamanho`** · SEO-12, 13 · W8 · exclusion
- Look at: Content-Type of each page and linked document (PDF, DOCX); decompressed HTML size; byte offset of `<title>`, canonical, meta robots, JSON-LD and the start of the main text; size of each JS and CSS file; PDFs meant to be indexed not blocked; non-HTML files to hide carry `X-Robots-Tag`.
- Evidence: `§ Site` (Assets, Files), `§ Page signals` (bytes), `§ Page anomalies` (past 2 MiB) · `pages[].{content_type,size.{body_bytes,over_2mb,offsets,past_limit}}`, `resources.assets[]`, `resources.files[]`
- Pass: HTML served as `text/html`; HTML ≤ 2 MB with every key element before the cut; each JS/CSS < 2 MB; PDFs < 64 MB.
- Partial 0.5: HTML over 2 MB but every key element and the main text start before 2 MB; one JS/CSS file over 2 MB.
- Fail: an indexable page served with a non-HTML type (`text/plain`, `application/octet-stream`), or a key element after the 2 MB cut.
- FP: compressed transfer size is not the limit; decompressed size is.

**`seo_controle_indice`** · SEO-06, 23 · W5
- Look at: URLs that are both disallowed in robots.txt and carry `noindex` (the crawler never sees the `noindex`); `noindex:` or `crawl-delay` lines in robots.txt; duplicates using `noindex` (or a robots.txt block) instead of a canonical or redirect to pick the main version.
- Evidence: `§ robots.txt` (Findings) · `robots.{noindex_lines,noindex_and_disallowed,crawl_delay}`, `pages[].noindex_canonical_other`
- Pass: none of the above.
- Partial 0.5: `noindex:` or `crawl-delay` inside robots.txt (Google ignores both; Bing honours `crawl-delay`), with no page relying on it.
- Fail: pages meant to be removed are disallowed instead of `noindex`ed; or a duplicate set is "resolved" with `noindex` or a block on every version.
- FP: `crawl-delay` aimed at Bing or other bots is legitimate; report it as Google-ineffective only.

### Renderização e versão móvel

**`seo_render_js`** · SEO-08, 15, 16 · W9 · exclusion · headless · `js_heavy`
- Look at: raw HTML versus rendered DOM (no clicks, no scroll) for 3 sampled templates: main text, `<a href>` links, canonical, meta robots, JSON-LD; whether JS adds or removes `noindex` or changes the canonical; content behind tabs or "load more" that needs interaction; lazy-load that relies on scroll events.
- Evidence: `§ Page anomalies` (JS shell), `§ Site` (Headless), `§ Text and content` · `headless.pages[]` (rendered vs `raw_*`), `pages[].js_shell_suspected`; without Playwright only raw HTML exists, so the rendered comparison is `unverifiable` (read `pages/` for the raw side)
- Pass: rendered DOM has the main content, links, canonical, robots and structured data; JS changes neither `noindex` nor canonical; nothing important needs interaction.
- Partial 0.5: main content renders but secondary blocks (reviews, related items, later list pages) need a click or scroll.
- Fail: main content or navigation links missing after render; JS removes a `noindex` that is in the raw HTML (Google may skip rendering); JS changes the canonical to another URL.
- FP: content in tabs or accordions that is in the DOM is fine. No headless evidence → `unverifiable`, not pass.

**`seo_movel_paridade`** · SEO-19 · W8 · exclusion
- Look at: smartphone versus desktop fetch of the sampled pages: main text, title, description, meta robots, structured data, alt texts, status; the viewport meta; separate m-dot URLs and fragment-only mobile URLs.
- Evidence: `§ Site` (Mobile UA home) · `mobile.{differences,desktop,mobile}`, `pages[].viewport`; only the home is fetched as a phone, so other pages are `unverifiable` for parity
- Pass: equivalent content and tags, viewport present, same status.
- Partial 0.5: mobile drops secondary content or structured data, or lacks the viewport meta.
- Fail: mobile has `noindex` or an error status where desktop does not, or the mobile version lacks the main content.
- FP: responsive sites with identical HTML pass by construction; layout differences are not content differences.

**`seo_js_recursos`** · SEO-17, 18 · W2 · `js_heavy`
- Look at: JS/CSS file names (hash or version in the name); whether bot and browser user-agents get different HTML in a way that matches dynamic rendering (prerender service headers, a static snapshot only for bots).
- Evidence: `§ Page signals` (scripts ext/inline), `§ AI bots` (same HTML) · `pages[].assets.{fingerprinted,total}`, `ai_bots[].same_hash_as_browser`, `resources.assets[]`
- Pass: fingerprinted file names and one HTML for everyone (SSR, static or hydration).
- Partial 0.5: one of the two holds.
- Fail: unversioned bundles and dynamic rendering.
- FP: query-string versions (`app.js?v=123`) count as fingerprinting.

### URL canônica e redirects

**`seo_variantes_url`** · SEO-20 · W7
- Look at: http and https, www and apex, trailing slash, upper-case path, a tracking parameter (`?utm_source=x`) on the home and one sampled page; status codes on each hop; TLS certificate validity.
- Evidence: `§ Site` (Alt host, Variants, Plain http) · `alternative_host`, `http_plain`, `url_variants.{trailing_slash,uppercase_path,tracking_param}`; certificate validity is only visible as an https probe error (`probes[].status` null), no certificate details are collected
- Pass: every variant reaches one URL by 301/308, valid certificate, no HTTPS → HTTP.
- Partial 0.5: variants converge through 302/307, or one variant (trailing slash or case) serves 200 duplicate content with a correct canonical.
- Fail: invalid certificate; two hosts (www and apex) both serving 200 content without redirect; HTTPS redirecting to HTTP.
- FP: tracking parameters served 200 with a self-canonical to the clean URL are acceptable (partial at worst only if the canonical is missing).

**`seo_canonical`** · SEO-21, 22 · W5
- Look at: canonical tags per page (count, location, absolute, fragment) and the status of each canonical target; whether internal links, sitemap entries and hreflang targets use the canonical URL or a redirecting or duplicate one.
- Evidence: `§ Page signals` (canonical), `§ Cross-page` (Canonical targets), `§ Page anomalies` · `pages[].{canonical,canonical_info,link_header_canonical}`, `canonical_checks[]`, `sitemap.sample_issues.non_canonical`
- Pass: no canonical, or one valid canonical in `<head>` pointing to a 200 indexable URL; links, sitemap and hreflang use canonical URLs.
- Partial 0.5: some internal links or sitemap entries point to URLs that redirect (slash or host mismatch); relative canonical.
- Fail: multiple conflicting canonicals; canonical outside `<head>`; canonical pointing to a 404, redirect, `noindex` or blocked URL; canonical of every page pointing to the home.
- FP: missing canonical is not a defect (see `pop_canonical_toda_pagina`). Paginated pages canonical to themselves are correct.

**`seo_redirects`** · SEO-24 · W8 · exclusion
- Look at: every redirect chain seen (variants, sampled pages, internal link targets): hop count up to 10, loops, status types, `<meta http-equiv="refresh">`, JS redirects, and whether the target is relevant.
- Evidence: `§ Page anomalies` (redirects), `§ Site` (Plain http, Alt host, Variants), `§ Cross-page` (internal link targets) · `pages[].{redirect_types,meta_refresh,js_redirect_suspected}`, `http_plain.{hops,statuses}`, `internal_link_checks.redirected`
- Pass: server-side redirects, permanent moves as 301/308, chains ≤ 4 hops (≤ 3 ideal), relevant targets.
- Partial 0.75: 302/307 for what is clearly a permanent move. Partial 0.5: a chain of 5–10 hops, or meta refresh or JS redirect on an indexable URL. Partial 0.25: several old URLs redirect to the home instead of an equivalent page (Google treats these as soft 404).
- Fail: a loop, more than 10 hops, or a redirect ending in an error.
- FP: login redirects; language redirects are judged in `seo_idioma_redirect`.

**`seo_urls_legiveis`** · SEO-31 · W4
- Look at: the URL list from the sitemap and from links: words versus bare IDs, underscores, mixed case, session IDs, many parameters, fragments that change content, unencoded reserved characters.
- Evidence: `§ Sitemap` (URL hygiene, Paths) · `sitemap.hygiene`, `sitemap.entries_sample[].loc`, `pages[].links.internal_paths_all`
- Pass: readable, lowercase, hyphenated paths; at most a few parameters.
- Partial 0.5: IDs without words, underscores, or mixed case on part of the site.
- Fail: session IDs in URLs, or content addressed by `#` fragments.
- FP: product IDs next to words (`/shoe-red-123`) are fine; percent-encoded non-ASCII characters are correct.

### Links e descoberta

**`seo_links_rastreaveis`** · SEO-27 · W7
- Look at: navigation elements without a real `href` (`onclick`, `javascript:`, `<span href>`, `<div>` links, `#` as navigation); SPA routing without the History API.
- Evidence: `§ Page signals` (nohref/js/hash/empty/generic) · `pages[].link_quality.{nohref_count,javascript_count,hash_only_count,onclick_count,samples}`; SPA routing without the History API is read from `pages/`
- Pass: all navigation uses `<a href="real URL">`.
- Partial 0.5: secondary navigation (filters, "more" buttons, footer) uses non-crawlable links while the main navigation is fine.
- Fail: the main navigation or the links to key pages are not `<a href>`.
- FP: buttons for in-page actions (open menu, add to cart) are not navigation.

**`seo_orfas`** · SEO-28 · W5
- Look at: sitemap URLs (≤ 30, stratified) against the internal links found on the crawled pages (sample plus depth-limited link graph); for sites with ≤ ~50 URLs the full set is affordable.
- Evidence: `§ Cross-page` (Possible orphans) · `orphans.possible_orphans` (hint only; judge inside the sample)
- Pass: every sampled sitemap URL receives at least one internal link.
- Partial 0.5: a few "possible orphans", stated as possible because the link graph is a sample.
- Fail: key pages (products, services, main articles) receive no internal link anywhere in the crawl.
- FP: the sample cannot prove orphanhood on large sites; call them "possíveis órfãs". Paginated archives may link deep pages beyond the crawl depth.

**`seo_ancoras`** · SEO-29 · W4
- Look at: anchor texts of internal links: empty, generic ("clique aqui", "saiba mais", "leia mais"), very long; image links and their `alt`.
- Evidence: `§ Page signals` (empty/generic) · `pages[].link_quality.{empty_anchor_count,generic_anchor_count,long_anchor_count,img_link_without_alt,samples}`
- Pass: descriptive anchors; image links have alt.
- Partial 0.5: a pattern of generic anchors in cards or buttons, or icon/image links without alt.
- Fail: most internal links to key pages are empty or generic.
- FP: a generic "saiba mais" next to a descriptive heading link to the same URL is fine. Keyword-stuffed anchors belong to `seo_stuffing`.

**`seo_rel_links`** · SEO-30 · W2 · `paid_or_ugc_links`
- Look at: `rel` on affiliate, sponsored and user-generated outbound links; `nofollow` on internal links.
- Evidence: `§ Page signals` (ext rel tot/nf/sp/ugc/none) · `pages[].external_rel.{total,nofollow,sponsored,ugc,no_rel,sample_no_rel}`, `internal_nofollow`
- Pass: paid links carry `sponsored` (or `nofollow`), UGC links carry `ugc` (or `nofollow`); internal links are followed.
- Partial 0.5: some paid or UGC links lack `rel`, or `nofollow` on some internal links.
- Fail: affiliate or sponsored links systematically without `rel`, or `nofollow` on the main internal navigation.
- FP: editorial outbound links need no `rel`.

**`seo_sitemap`** · SEO-33, 34, 35, 36 · W3 · `sitemap_relevant`
- Look at: whether a sitemap is discoverable (`Sitemap:` line in robots.txt with an absolute URL, or the standard path); status, UTF-8, absolute escaped URLs, ≤ 50 MB / 50,000 URLs per file, index for more, children under the index's directory; a stratified sample of 10–20 entries: status, redirect, `noindex`, canonical; `lastmod` format (W3C Datetime) and whether it tracks real changes (not all equal to the generation date; compare 5 entries with the page's date or Last-Modified); IndexNow key file if the owner says the site uses IndexNow.
- Evidence: `§ Sitemap`, `§ robots.txt` · `sitemap.{status,url_count,is_index,checks,hygiene,lastmod_invalid,all_same_lastmod,sample_issues,duplicate_urls}`, `robots.sitemaps`; the IndexNow key file is not probed (owner-only)
- Pass: discoverable, valid, within limits, sampled entries are canonical 200 indexable, `lastmod` plausible or absent.
- Partial 0.5: dirty entries (redirects, 404, `noindex`, non-canonical) in the sample, or every `lastmod` equal to the generation time. Partial 0.75: sitemap valid but not declared in robots.txt and not at a standard path.
- Fail: a site that needs one (large, new, news) has none; or the sitemap returns non-200 or is invalid XML.
- FP: `priority` and `changefreq` are ignored (see `pop_sitemap_priority`). A small site without a sitemap is `na`.

**`seo_orcamento_rastreio`** · SEO-37 · W2 · `large_site`
- Look at: a conditional GET with the page's ETag or Last-Modified (does it return 304?); soft 404s and redirect chains in the sample.
- Evidence: `§ Site` (Conditional GET), `§ Flags` · `conditional_get.{validators,status,supports_304}` (home only), `soft404`, `pages[].redirect_types.chain_length`; real crawl-budget data (logs) is owner-only
- Pass: 304 supported; no soft 404s; short chains.
- Partial 0.5: no 304 support, the rest fine.
- Fail: soft 404s and long chains in volume.
- FP: the owner's Crawl Stats are the real measure (`own_seo_logs_googlebot`).

### Internacional

**`seo_hreflang`** · SEO-38, 40 · W3 · `multilingual`
- Look at: each language on its own URL (subfolder, subdomain or ccTLD, not parameter or cookie); hreflang cluster per sampled page (HTML, header or sitemap; several methods at once are allowed, they only must agree); reciprocity; self-reference; ISO 639-1 language and ISO 3166-1 region codes; absolute URLs that answer 200; each language's canonical pointing to itself; whether a "translated" version still carries untranslated main content.
- Evidence: `§ Cross-page` (hreflang), `§ Page signals` (hreflang), `§ Sitemap` (hreflang entries) · `hreflang_check.{pages[],methods,mixed_methods,x_default_anywhere}`, `canonical_checks[].points_to_other_language`; whether a translation still carries untranslated text is read from `pages/`
- Pass: own URLs, reciprocal valid cluster, self-canonical per language.
- Partial 0.5: missing self-reference, methods that disagree with each other, or one non-reciprocal pair.
- Fail: languages share one URL (parameter or cookie), hreflang mostly non-reciprocal or invalid, or translated versions canonical to another language.
- FP: `x-default` is optional. Declaring hreflang in both HTML and sitemap is fine when they agree: Google calls the methods equivalent and allows using them together ("no benefit", but no harm). `<html lang>` is not used by Google for language detection (see `pop_meta_geo`); report it as accessibility only.

**`seo_idioma_redirect`** · SEO-39 · W2 · `multilingual`
- Look at: the home fetched without and with several Accept-Language values; links to switch language or region.
- Evidence: `§ Site` (Language probe) · `language_probe.{applicable,redirected,final_url}`, `pages[].links` for the language switcher
- Pass: no automatic redirect; visible language links.
- Partial 0.5: automatic redirect only from the bare root, with visible switch links on every version.
- Fail: automatic redirect by Accept-Language or IP on content URLs, so some versions are unreachable without the header.
- FP: a suggestion banner without redirect is fine.

### Aparência no resultado

**`seo_title`** · SEO-41, 43 · W6
- Look at: `<title>` per sampled page: empty, duplicated across the sample, vague label ("Home", "Untitled"), repeated boilerplate taking most of the title, keyword repetition, wrong language, stale year; brand placement with a delimiter; `og:title` and `og:site_name` against the title.
- Evidence: `§ Pages` (title), `§ Cross-page` (Titles) · `pages[].{title,title_length,og}`, `meta_quality.titles`, `duplicates.titles`
- Pass: every page has a non-empty, unique title in its language, specific to the page.
- Partial 0.5: duplicates or vague titles on some pages, or boilerplate dominating. Partial 0.75: only `og:title`/`og:site_name` inconsistent (Bing fallback; single 2014 source).
- Fail: missing titles, or one title for the whole site.
- FP: character length is not judged (see `pop_comprimento_title_description`). Whether the title is "descriptive" is judgement; mention it in the note, do not fail on it.

**`seo_h1`** · SEO-42 · W4
- Look at: a visible main heading (H1, or the prominent first heading) and how it relates to `<title>`.
- Evidence: `§ Pages` (H1) · `pages[].{headings.h1,h1_count,heading_sequence}`
- Pass: a clear visible main heading consistent with the title.
- Partial 0.5: the main heading is a slogan or logo text unrelated to the page topic, or is visually hidden.
- Fail: no visible main heading on key pages.
- FP: more than one H1 or skipped levels are not defects (see `pop_h1_unico_ordem`).

**`seo_meta_description`** · SEO-44 · W4
- Look at: presence and duplication of meta description on key pages (home, section hubs, main content pages).
- Evidence: `§ Pages` (description), `§ Cross-page` (Titles line) · `pages[].{description,description_length}`, `meta_quality.descriptions`
- Pass: each key page has its own description; hubs describe the site or section.
- Partial 0.5: some key pages lack one or share one.
- Fail: missing on most key pages, or one description site-wide.
- FP: Google may write its own snippet anyway; length is not judged.

**`seo_nome_site`** · SEO-46 · W5
- Look at: JSON-LD on the root home (domain or subdomain root, not a subdirectory): `WebSite` with `name` and `url`; the name's consistency with the title, `og:site_name` and logo text; the same markup on home variants.
- Evidence: `§ Structured data` (Home WebSite node) · `pages[0].structured_data.website_node`, `site_overview`, `pages[].og`
- Pass: `WebSite` with `name` and `url`, concise and consistent; home indexable.
- Partial 0.5: `WebSite` present but the name conflicts with other signals, or `url` missing.
- Fail: no `WebSite` markup on the home.
- FP: `alternateName` is optional. A site served from a subdirectory is `na` ("not supported").

**`seo_favicon`** · SEO-47 · W4
- Look at: `<link rel="icon">` (or `shortcut icon`, `apple-touch-icon` as fallback) on the home; status, content type and pixel size of the file; robots.txt access; stable URL.
- Evidence: `§ Site` (Favicon) · `favicon.*`, `pages[].icons`; robots access to the icon file is read from `robots.groups`
- Pass: square, ≥ 8×8 px (better > 48×48), supported format, 200, crawlable.
- Partial 0.5: only `/favicon.ico` without a link tag, or a valid icon under 48×48, or non-square.
- Fail: no favicon, or the file 404s or is blocked.
- FP: SVG is supported.

**`seo_read_more`** · SEO-45 · W1 · headless
- Look at: on load, is the main content visible (not collapsed in tabs or "read more" toggles)? Does JS force a scroll on load or strip the `#` from the URL?
- Evidence: not in `evidence.md`; read `pages/` (tabs, accordions, scroll scripts in inline JS) and `headless.pages[]`; with no headless render the rendered state is `unverifiable`
- Pass: main content visible, no forced scroll, hash kept.
- Partial 0.5: main content partly collapsed.
- Fail: JS strips the hash or forces scroll on load.
- FP: accordions for secondary content are fine.

**`seo_datas`** · SEO-48 · W3 · `article_pages`
- Look at: visible, labelled publish and update dates on article, news and review pages; `datePublished`/`dateModified` in JSON-LD; time zone; future dates; dates in `<time>`.
- Evidence: `§ Dates, authors and trust` · `pages[].dates.{visible,date_published,date_modified,last_modified_header,sitemap_lastmod,issues}`, `pages[].{time_count,time_datetimes}`
- Pass: visible dates match the markup, with time zone, none in the future.
- Partial 0.5: visible date without markup, or markup without a visible date, or no time zone. Partial 0.25: visible date and markup disagree.
- Fail: future dates, or dates that change on every load or match today's date on old content (artificial refresh).
- FP: evergreen landing pages need no date.

### Imagens e vídeo

**`seo_imagens`** · SEO-49, 50 · W5
- Look at: content images in `<img src>` (also inside `<picture>`) versus CSS `background-image`; `alt` on informative images, empty `alt` on decorative ones; important text only inside images; `srcset` with a `src` fallback; file extension against the real type; descriptive file names.
- Evidence: `§ Page signals` (img n/noalt), `§ Page anomalies` (images), `§ Site` (Favicon/Images) · `pages[].images.*`, `images_checked[]`
- Pass: content images in `<img>`, informative ones with alt, valid `src`.
- Partial 0.5: some informative images without alt, or key images only as CSS backgrounds. Partial 0.75: only file names undescriptive or extension mismatches.
- Fail: most content images lack alt, or the main visual content is CSS-only.
- FP: decorative images with `alt=""` are correct. Alt quality (descriptive versus stuffed) is judgement: note it.

**`seo_imagem_preferida`** · SEO-51 · W5
- Look at: `og:image`, `primaryImageOfPage` or the `image` of the main entity; status, dimensions and aspect ratio of that file; every image URL in structured data answers 200 and is not blocked.
- Evidence: `§ Site` (Images), `§ Pages` · `images_checked[].{url,status,width,height,declared_in,ext_matches_type}`, `pages[].og`
- Pass: a preferred image declared, reachable, high resolution, sensible ratio, not a logo.
- Partial 0.5: declared but small, extreme ratio, or the logo used as the page image.
- Fail: a declared image or a structured-data image returns an error or is blocked.
- FP: none declared on utility pages is fine; judge key pages.

**`seo_imagens_descoberta`** · SEO-52 · W2 · ecommerce, portfolio, news
- Look at: image entries in the sitemap for hard-to-discover images; CDN image hosts reachable and not blocked; `ImageObject` with `contentUrl` plus one of `creator`, `creditText`, `copyrightNotice`, `license` when licensing matters.
- Evidence: `§ Sitemap` (image entries), `§ Structured data` · `sitemap.image_entries`, `pages[].jsonld.nodes` (ImageObject), `pages[].resource_urls.images` (CDN hosts)
- Pass: key images discoverable through HTML or sitemap and reachable; licence data where the owner sells or licenses images.
- Partial 0.5: images loaded only by JS without sitemap entries.
- Fail: the image CDN is blocked by its own robots.txt.
- FP: licence metadata is only needed when the owner wants the "Licensable" badge.

**`seo_video`** · SEO-53 · W8 · exclusion · headless · `has_video`
- Look at: whether the video is the main content of its own page; presence in the rendered DOM without a click; thumbnail reachable, ≥ 60×30 px, same URL across metadata; `VideoObject` with `name`, `thumbnailUrl`, `uploadDate`.
- Evidence: `§ Page anomalies` (video) · `pages[].video.{video_tags,embeds,jsonld_videoobject}`; presence after render and thumbnail size are not collected: read `pages/`, otherwise `unverifiable`
- Pass: watch page with the video in the rendered HTML and a complete `VideoObject` with a valid thumbnail.
- Partial 0.5: `VideoObject` missing a required property or no dedicated watch page.
- Fail: no valid thumbnail, or the video loads only after a click (not eligible for video features).
- FP: a background or decorative video is not "video content"; mark `na`.

### Dados estruturados

**`seo_schema_politicas`** · SEO-54 · W8 · exclusion · `has_structured_data`
- Look at: format (JSON-LD, microdata, RDFa) and schema.org vocabulary; parse errors; markup describing content that is not visible or not true; markup on a page other than the one it describes; the most specific type used; duplicates of a page carrying the same markup.
- Evidence: `§ Structured data`, `§ Text and content` (JSON-LD nodes) · `pages[].structured_data.parse_errors`, `pages[].jsonld.{blocks,errors,types}`, `pages[].counts.microdata_attrs`; RDFa and markup-versus-visible-content are read from `pages/`
- Pass: parses, schema.org, describes the visible page.
- Partial 0.5: a parse error in one block, or a generic type where a specific one exists.
- Fail: markup describing invisible or false content (hidden FAQs, invented ratings, prices that differ from the page).
- FP: markup the owner added for other consumers (Open Graph is not structured data) is not judged here.

**`seo_schema_obrigatorias`** · SEO-55 · W8 · exclusion · `has_structured_data`
- Look at: each type used against its required properties. Required: `WebSite` name, url · `BreadcrumbList` ≥ 2 `ListItem` with position, name, item (item optional on the last) · `LocalBusiness` name, address · Product snippet name + one of review, aggregateRating, offers · Merchant listing name, image, offers (price > 0, priceCurrency) · `Review` author, itemReviewed, reviewRating.ratingValue · `AggregateRating` itemReviewed, ratingValue, ratingCount or reviewCount · `Event` name, startDate, location (Place with address, name) · `ProfilePage` mainEntity (Person or Organization) · `DiscussionForumPosting` author.name, datePublished, one of text/image/video · `SoftwareApplication` name, offers.price, aggregateRating or review · `VideoObject` name, thumbnailUrl, uploadDate · `ImageObject` (licence) contentUrl + one of creator, creditText, copyrightNotice, license. `Article`, `BlogPosting`, `NewsArticle`, `Organization`: none required.
- Evidence: `§ Structured data` · `pages[].structured_data.items[].{type,missing_required,missing_one_of,missing_recommended}`
- Pass: every used type has its required properties.
- Partial 0.5: one type on secondary pages misses a required property.
- Fail: the main type of a key page misses a required property.
- FP: types with no Google feature (`Person`, `WebPage`) have no required set here; recommended properties are never failures.

**`seo_schema_reviews`** · SEO-56 · W8 · exclusion · `has_review_markup`
- Look at: `Review`/`AggregateRating` on `LocalBusiness` or `Organization` about the site's own business (self-serving), ratings imported from other sites, ratings not visible on the page.
- Evidence: `§ Structured data` · `pages[].structured_data.self_serving_review`, `pages[].jsonld.nodes`; whether the ratings are visible on the page is read from `pages/`
- Pass: reviews are visible, from real users, about a product or item, not self-serving.
- Partial 0.5: ratings marked up but not visible on the page.
- Fail: self-serving stars on `LocalBusiness`/`Organization` (including third-party widgets), or aggregated ratings from other sites.
- FP: product reviews collected on the site itself are allowed.

### Experiência de página

**`seo_cwv`** · SEO-57 · W6
- Look at: CrUX field data at p75, phone and desktop separately, for the origin or key URLs: LCP, INP, CLS.
- Evidence: `§ Site` (CrUX) · `crux`; without `CRUX_API_KEY` the field data is `unverifiable` (state it, never `fail`)
- Pass: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 on both form factors.
- Partial 0.5: any metric in "needs improvement" (LCP ≤ 4 s, INP ≤ 500 ms, CLS ≤ 0.25).
- Fail: any metric poor (LCP > 4 s, INP > 500 ms, CLS > 0.25).
- No field data → `unverifiable`, and point to `own_seo_cwv_campo`. Lab scores (Lighthouse) are never the result; quote them in the note at most.

**`seo_intersticios`** · SEO-58 · W2 · headless · `has_ads_or_modals`
- Look at: a phone-sized render on load: modals, interstitials, ads covering the main content; how much of the first screen is content.
- Evidence: not collected without headless; read `pages/` for dialog, modal and ad markup and `headless.pages[]`; otherwise `unverifiable`
- Pass: content visible on load; banners small and dismissible.
- Partial 0.5: a dismissible modal covering the content on load.
- Fail: ads or interstitials dominate the first screen or block access to the content.
- FP: legally required cookie consent and age gates are acceptable when they are small or required.

### Spam e manipulação

**`seo_cloaking`** · SEO-75, 82 · W9 · exclusion · headless
- Look at: content hash and main text for Googlebot UA, phone UA and browser; redirect chains per UA; text or links hidden with CSS (`display:none`, off-screen, same colour as background, zero size) that target bots or language models (including hidden instructions to AI).
- Evidence: `§ AI bots` (same HTML), `§ Site` (Mobile), `§ Page anomalies` (hidden text) · `ai_bots[].same_hash_as_browser`, `bot_page_checks[]`, `mobile.differences`, `pages[].text_signals.hidden.{elements,links,samples}`, `headless.pages[]`
- Pass: equivalent content and destinations for every UA; no hidden-for-bots text.
- Partial 0.5: hidden text that looks accidental (leftover SEO block, hidden keyword list in a template).
- Fail: different content or redirect target for bot UAs, or hidden text and links aimed at bots or models.
- FP: tabs, accordions, screen-reader text, A/B tests and personalisation that keep the main content are fine; geo and consent banners differ legitimately.

**`seo_stuffing`** · SEO-76 · W8 · exclusion
- Look at: term and n-gram repetition in visible text, titles, alt and anchors; lists of cities, ZIP codes or phone numbers without context; gibberish keyword blocks.
- Evidence: `§ Text and content` (top terms, paragraphs) · `pages[].text_signals.{top_terms,paragraphs}`, `pages[].{word_count,sample_numbers}`; city lists and gibberish are read from `pages/`
- Pass: natural language.
- Partial 0.5: a footer or sidebar block of keyword or city lists.
- Fail: main content or titles built from repeated keywords.
- FP: product spec tables, glossaries, and service-area lists with real content are not stuffing. No density target exists (see `pop_contagem_palavras` for the related myth).

**`seo_link_spam`** · SEO-77, 87 · W8 · exclusion
- Look at: outbound links without `rel` in patterns of sale or exchange (casino, loans, unrelated sites in footers or "partners" blocks), footer credit links distributed across client sites, comment and forum sections: moderation, `rel="ugc"`/`nofollow`, spam posts visible.
- Evidence: `§ Page signals` (ext rel), `§ Page anomalies` · `pages[].external_rel.{no_rel,sample_no_rel}`, `pages[].links.external_hosts`, `pages[].text_signals.hidden.links`; comments and footer credits are read from `pages/`
- Pass: editorial outbound links; UGC moderated and qualified.
- Partial 0.5: an unmoderated comment area with a few spam links, or a "partners" block of unrelated links without rel.
- Fail: clear link selling or exchange, or UGC full of spam links.
- FP: a "made by" credit to the site's developer is acceptable.

**`seo_escala`** · SEO-78, 81 · W9 · exclusion
- Look at: URL counts per sitemap section; for any section with hundreds of URLs, 5–8 pages compared by text similarity; pages per city or per query variation that differ only in the swapped term and lead to the same destination.
- Evidence: `§ Cross-page` (Near-duplicate text), `§ Sitemap` (sections) · `duplicates.{content,near_content}`, `sampling.sections`; the sample covers few pages per section, so say so
- Pass: no large near-duplicate clusters.
- Partial 0.5: a programmatic section with thin variation but real per-page data (prices, stock, schedules).
- Fail: many near-identical pages per city or query variant funnelling to one destination, or a mass of generated pages with no unique value.
- FP: real location pages with distinct address, staff and hours; product variants with their own data.

**`seo_scraping`** · SEO-79 · W8 · exclusion
- Look at: 2–3 distinctive sentences from the home and the two longest content pages, searched as exact phrases on the web.
- Evidence: `§ Text and content` (excerpts to quote); the exact-phrase web search is run by the agent, not the collector. Without a search tool the check is `unverifiable`
- Pass: no earlier copies elsewhere, or copies that point back to this site.
- Partial 0.5: quotes or syndicated passages with attribution but little added value.
- Fail: main content found verbatim on older pages of other domains without added value here.
- FP: the site's own syndication, press releases, legal boilerplate, manufacturer specs on ecommerce. Without a web search tool → `unverifiable`.

**`seo_malware`** · SEO-83 · W9 · exclusion
- Look at: Google Safe Browsing site status (transparencyreport.google.com/safe-browsing); injected spam (pharma, casino, hidden link blocks); scripts from unexpected hosts; redirects to unrelated domains; back-button hijacking scripts.
- Evidence: `§ Page anomalies` (hidden text), `§ Flags`, `§ Page signals` (scripts) · `pages[].{links.external_hosts,resource_urls.scripts,text_signals.hidden,meta_refresh,js_redirect_suspected}`; the Safe Browsing status is an external lookup (owner or web fetch), otherwise `unverifiable`
- Pass: no flag, nothing injected.
- Partial 0.5: suspicious third-party scripts from unknown hosts with no other sign.
- Fail: a Safe Browsing flag, or visible injected content or malicious redirects.
- FP: common analytics, tag managers, chat widgets and CDNs.

### Específicos do tipo de site

**`seo_facetas_paginacao`** · SEO-32, 89, 90, 91 · W3 · `faceted_or_paginated`
- Look at: filter, sort, calendar and internal-search links reachable by `<a href>` (do they multiply without end?); an invented empty filter combination and a page number past the last (status); whether facets meant to stay out are disallowed in robots.txt, with `&` as the separator; each paginated page with its own URL, `<a href>` links and self-canonical; "load more" and infinite scroll backed by crawlable page links; product variants with their own URLs.
- Evidence: `§ Page anomalies` (head extras) · `pages[].{links.internal_paths_all,head_extras.{rel_next,rel_prev}}`; links are read from `pages/`. The invented empty-filter and past-last-page probes are not run, so those parts are `unverifiable`
- Pass: bounded URL space, 404 for empty or out-of-range, crawlable pagination with self-canonicals.
- Partial 0.5: pagination canonicalised to page 1, or "load more" without page links, or facets crawlable but bounded.
- Fail: infinite calendar or filter combinations reachable by links, or empty combinations answering 200.
- FP: `rel=next/prev` is not needed (see `pop_rel_next_prev`).

**`seo_categorias_vazias`** · SEO-92 · W2 · ecommerce
- Look at: category pages with zero products or only boilerplate; their indexability.
- Evidence: `§ Pages` (words, JSON-LD), `§ Page signals` (robots) · read category pages in `pages/`
- Pass: empty categories are `noindex` or 404; categories have their own useful text or listing.
- Partial 0.5: a few empty categories indexable.
- Fail: many empty categories indexable and linked.
- FP: unique product descriptions are not required by Google; judge emptiness, not originality.

**`seo_nap_local`** · SEO-94 · W8 · exclusion · local
- Look at: visible business name, address, phone and hours against `LocalBusiness` (most specific subtype, hours format).
- Evidence: `§ Structured data`, `§ Text and content` · `pages[].jsonld.nodes` (LocalBusiness), visible name, address, phone and hours in `pages/`
- Pass: visible NAP and hours match the markup.
- Partial 0.5: generic `LocalBusiness` where a subtype exists, or hours missing from markup.
- Fail: markup NAP differs from the visible NAP, or `LocalBusiness` without `address`.
- FP: consistency across external directories is not checked (not a documented rule).

**`seo_news`** · SEO-95, 96 · W8 · exclusion · news
- Look at: bylines and dates on articles; author pages and `author.url`; publisher, company and contact information; ad density against content; sponsored content disclosed; opinion labelled; headline consistent with `<title>`, no date in the title.
- Evidence: `§ Dates, authors and trust` · `pages[].{author_signals,trust_links,dates}`; ad density and sponsorship labels are read from `pages/`
- Pass: all transparency elements present; ads secondary; sponsorship and opinion labelled.
- Partial 0.5: author pages or contact missing, or opinion unlabelled.
- Fail: no bylines or dates, or ads exceed the content, or undisclosed sponsorship.
- FP: the Google News policy pages could not be re-verified (404 in the research); say so in the note.

## Indicators (judgement, no score)

Indicators come from reading the page text; no study validates an LLM as a quality or E-E-A-T judge (only relevance labelling, LLM-JUDGE). Each indicator records a `signal` and quoted evidence (URL + exact quote ≤ 40 words) and never a score.

- **forte**: the quote shows the property directly and specifically (a named person with a linked bio, a measured result, an original photo with a caption saying who took it), on the home or the key page and on at least one more page.
- **moderado**: present but generic, on one page only, or partly contradicted elsewhere.
- **fraco**: absent where the page's purpose needs it, or the quote shows the opposite.
- **nao_avaliado**: the indicator does not apply, the text is too short to judge, or an input is missing (target queries, web search).

Raise the bar when YMYL is true. Name known limits in the note: fluency bias, no fact-checking of niche claims or credentials, no way to tell AI text from human text. Absence of external reputation on a small or personal site is neutral (`nao_avaliado`, not `fraco`).

| id | forte when the quote shows… | fraco when… |
|---|---|---|
| `ind_substancia` | enough original text to answer the page's purpose | thin, templated, near-duplicate or auto-generated text |
| `ind_proposito` | a clear purpose served for people; the main content first, findable without hunting | the page mainly exists to catch searches, or filler pushes content down |
| `ind_originalidade` | own data, research, analysis or a point of view not found elsewhere | rephrasing of common knowledge only |
| `ind_valor_comparativo` | something a reader would miss on the other top pages (needs a SERP look; otherwise `nao_avaliado`) | nothing beyond the common answer |
| `ind_experiencia` | first-hand use: own photos, measurements, details only a user knows | generic claims of use without detail |
| `ind_qualidade` | careful, readable, accurate on easily checked facts; claims backed by the body | easy factual errors, sloppy text, exaggerated or misleading claims, title promising what the body lacks |
| `ind_autoria_expertise` | a visible byline or owner, a bio that shows relevant knowledge, sources cited; YMYL agrees with expert consensus | no idea who wrote it or runs the site; YMYL with no credentials |
| `ind_confianca` | trust signals fit the risk: secure payment and support for shops, About and contact proportional (e-mail or social link is enough for a non-YMYL personal site), conflicts of interest disclosed | missing contact on a site handling money or sensitive data; hidden commercial interest |
| `ind_reputacao` | independent reviews, press or references in the topic (web search) | strongly negative independent reputation |
| `ind_atualidade` | time-sensitive pages updated or marked historical | stale prices, hours, versions or facts presented as current |
| `ind_automacao` | automated or AI text reviewed and adding value, disclosed when readers would expect it | mass text without visible curation; AI-written titles, alt or markup that are wrong |
| `ind_consultas_alvo` | the owner's target queries appear in title, main heading, alt and anchors with matching intent | target terms absent; needs a query list, otherwise `nao_avaliado` |
| `ind_spam_julgado` | none of: thin affiliate pages reusing merchant text (SEO-80), fake tools or impersonation (SEO-84), off-topic third-party sections riding the host (SEO-85), an expired domain reused for unrelated content per Wayback history (SEO-86) | any of those patterns, quoted |
| `ind_reviews_produto` | own use with photos or measurements, comparisons, pros and cons, links to several sellers | rewritten manufacturer text |
| `ind_portfolio` | real projects with detail, the owner's role and results | vague claims of skill without work shown |
| `ind_docs` | exact steps, versions stated, working-looking examples, current pages | missing steps, outdated versions, broken links |
| `ind_comparativos_saas` | "X vs Y" and "alternatives" pages with real comparison and declared bias | mass-produced comparison pages with no substance |

Evidence for indicators: `§ Text and content` plus the saved HTML in `pages/` (`pages[].saved_html`); quote from `pages/`, never from the 240-character excerpt. Specific inputs:
- `ind_substancia`: `pages[].word_count`, `duplicates.{content,near_content}`, `text_signals.paragraphs`.
- `ind_proposito`, `ind_originalidade`, `ind_qualidade`, `ind_automacao`: `pages/` text and `pages[].headings`.
- `ind_experiencia`: `pages[].images` (own photos need `pages/` captions) and the text in `pages/`.
- `ind_autoria_expertise`: `§ Dates, authors and trust` · `pages[].author_signals`, `jsonld.nodes` (Person), the bio page in `pages/`.
- `ind_confianca`: `§ Dates, authors and trust` · `pages[].trust_links`; payment and support signals from `pages/`.
- `ind_atualidade`: `pages[].dates`, `years_found`, stale prices or versions in `pages/`.
- `ind_portfolio`, `ind_docs`, `ind_reviews_produto`, `ind_comparativos_saas`: `§ Sitemap` (Paths) to pick pages, then `pages/`.
- `ind_valor_comparativo`, `ind_consultas_alvo`, `ind_reputacao`, and the SEO-84 to 86 parts of `ind_spam_julgado`: not collectable (SERP look, owner query list, web search, Wayback history). `nao_avaliado` unless the agent has that input.

## Owner checklist

These need the owner's tools. List them in "Confira com acesso de dono" with the exact path from `rubric.json` (`how`); they carry no score and do not affect coverage. When the owner shares a screenshot or export, quote it in the related check's note.

## Fora do escopo externo

No in-scope spec criterion is excluded from SEO mode. Parts of criteria that public signals cannot settle are routed instead of scored: recurrence of 5xx/429 and real Googlebot IPs (`own_seo_logs_googlebot`), actual index state and Google's chosen canonical (`own_seo_indexacao`), temporary removals (`own_seo_remocoes`), manual actions (`own_seo_acoes_manuais`), migration history (`own_seo_migracao`), Business Profile (`own_seo_perfil_empresa`), Bing engagement (`own_seo_engajamento_bing`).

## Popular practices

Meta keywords, title length, one H1, word count, sitemap priority, canonical everywhere and similar items are judged only in `popular.md`, never here.
