# SEO checks: crawling, indexing and URLs

Anchors for the categories Acesso, Renderização, Canônica, Links and Internacional. Read `seo.md` first: it holds how to judge, the profile and the evidence conventions.

### Acesso e indexação

**`seo_status_http`** · SEO-01, 11 · W10 · exclusion
- Look at: final status of the home and of each sampled indexable URL; where redirects land; any 5xx or 429 and its Retry-After; whether a failed fetch was retried.
- Evidence: `§ Pages` (st), `§ Flags`, `§ Site` (Root, Plain http), `§ Page anomalies` (redirects, Retry-After) · `pages[].status`, `pages_failed`, `pages[].retry_after`, `http_root`, `root_response_ms`; navigation links outside the sample: `nav_link_check.broken`
- Pass: every indexable URL ends in 200 and no 5xx/429 appears.
- Partial 0.5: a single 5xx/429 that cleared on retry, or a 4xx on one secondary indexable page, or a header/footer navigation link answering 4xx (`nav_link_check.broken`).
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
- Evidence: `§ Page signals` (nohref/js/hash/empty/generic) · `pages[].link_quality.{nohref_count,javascript_count,hash_only_count,onclick_count,samples,js_bound_href,fragment_only}`; SPA routing without the History API is read from `pages/`
- Pass: all navigation uses `<a href="real URL">`.
- Partial 0.5: secondary navigation (filters, "more" buttons, footer) uses non-crawlable links while the main navigation is fine.
- Fail: the main navigation or the links to key pages are not `<a href>`.
- Links whose URL lives only in a framework binding (`:href`, `x-bind:href`, `v-bind:href`, `ng-href`; `link_quality.js_bound_href`) count as non-crawlable in the raw HTML; when `js_heavy` and the headless render shows a real `href`, judge the rendered links.
- FP: buttons for in-page actions (open menu, add to cart) are not navigation. `#section` links on a single-page site jump within the page (`link_quality.fragment_only`); they are not missing navigation when the site has no other URLs to reach.

**`seo_orfas`** · SEO-28 · W5
- Look at: sitemap URLs (≤ 30, stratified) against the internal links found on the crawled pages (sample plus depth-limited link graph); for sites with ≤ ~50 URLs the full set is affordable.
- Evidence: `§ Cross-page` (Possible orphans) · `orphans.possible_orphans` (hint only; judge inside the sample)
- Pass: every sampled sitemap URL receives at least one internal link.
- Partial 0.5: a few "possible orphans", stated as possible because the link graph is a sample.
- Fail: key pages (products, services, main articles) receive no internal link anywhere in the crawl.
- FP: the sample cannot prove orphanhood on large sites; call them "possíveis órfãs". Paginated archives may link deep pages beyond the crawl depth. A page linked from the header, footer or menu is reachable; the collector counts those links.

**`seo_ancoras`** · SEO-29 · W4
- Look at: anchor texts of internal links: empty, generic ("clique aqui", "saiba mais", "leia mais"), very long; image links and their `alt`.
- Evidence: `§ Page signals` (empty/generic) · `pages[].link_quality.{empty_anchor_count,generic_anchor_count,long_anchor_count,img_link_without_alt,samples}`
- Pass: descriptive anchors; image links have alt.
- Partial 0.5: a pattern of generic anchors in cards or buttons, or icon/image links without alt.
- Fail: most internal links to key pages are empty or generic.
- FP: a generic "saiba mais" next to a descriptive heading link to the same URL is fine. Keyword-stuffed anchors belong to `seo_stuffing`.

**`seo_sitemap`** · SEO-33, 34, 35, 36 · W3 · `sitemap_relevant`
- Look at: whether a sitemap is discoverable (`Sitemap:` line in robots.txt with an absolute URL, or the standard path); status, UTF-8, absolute escaped URLs, ≤ 50 MB / 50,000 URLs per file, index for more, children under the index's directory; a stratified sample of 10–20 entries: status, redirect, `noindex`, canonical; `lastmod` format (W3C Datetime) and whether it tracks real changes (not all equal to the generation date; compare 5 entries with the page's date or Last-Modified); IndexNow key file if the owner says the site uses IndexNow.
- Evidence: `§ Sitemap`, `§ robots.txt` · `sitemap.{status,url_count,is_index,checks,hygiene,lastmod_invalid,all_same_lastmod,sample_issues,duplicate_urls}`, `robots.sitemaps`; the IndexNow key file is not probed (owner-only)
- Pass: discoverable, valid, within limits, sampled entries are canonical 200 indexable, `lastmod` plausible or absent.
- Partial 0.5: dirty entries (redirects, 404, `noindex`, non-canonical) in the sample, or every `lastmod` equal to the generation time. Partial 0.75: sitemap valid but not declared in robots.txt and not at a standard path.
- Fail: a site that needs one (large, new, news) has none; or the sitemap returns non-200 or is invalid XML.
- FP: `priority` and `changefreq` are ignored (see `pop_sitemap_priority`). A small site without a sitemap is `na`.

### Internacional

**`seo_hreflang`** · SEO-38, 40 · W3 · `multilingual`
- Look at: each language on its own URL (subfolder, subdomain or ccTLD, not parameter or cookie); hreflang cluster per sampled page (HTML, header or sitemap; several methods at once are allowed, they only must agree); reciprocity; self-reference; ISO 639-1 language and ISO 3166-1 region codes; absolute URLs that answer 200; each language's canonical pointing to itself; whether a "translated" version still carries untranslated main content.
- Evidence: `§ Cross-page` (hreflang), `§ Page signals` (hreflang), `§ Sitemap` (hreflang entries) · `hreflang_check.{pages[],methods,mixed_methods,x_default_anywhere}`, `canonical_checks[].points_to_other_language`; whether a translation still carries untranslated text is read from `pages/`
- Pass: own URLs, reciprocal valid cluster, self-canonical per language.
- Partial 0.5: missing self-reference, methods that disagree with each other, or one non-reciprocal pair.
- Fail: languages share one URL (parameter or cookie), hreflang mostly non-reciprocal or invalid, or translated versions canonical to another language.
- FP: `x-default` is optional. A version whose title, description or H1 stayed in another language is a translation gap, not a broken cluster: quote it in the note and in `seo_title` or `seo_meta_description`. Declaring hreflang in both HTML and sitemap is fine when they agree: Google calls the methods equivalent and allows using them together ("no benefit", but no harm). `<html lang>` is not used by Google for language detection (see `pop_meta_geo`); report it as accessibility only.

**`seo_idioma_redirect`** · SEO-39 · W2 · `multilingual`
- Look at: the home fetched without and with several Accept-Language values; links to switch language or region.
- Evidence: `§ Site` (Language probe) · `language_probe.{applicable,redirected,final_url}`, `pages[].links` for the language switcher
- Pass: no automatic redirect; visible language links.
- Partial 0.5: automatic redirect only from the bare root, with visible switch links on every version.
- Fail: automatic redirect by Accept-Language or IP on content URLs, so some versions are unreachable without the header.
- FP: a suggestion banner without redirect is fine.
