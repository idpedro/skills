# SEO checks: the page and its presentation

Anchors for the categories Aparência, Mídia, Dados, Experiência and Spam. Read `seo.md` first: it holds how to judge, the profile and the evidence conventions.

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
- Evidence: `§ Dates, authors and trust` · `pages[].dates.{visible,date_published,date_modified,last_modified_header,sitemap_lastmod,issues}`, `pages[].{time_count,time_datetimes}`; one shared value across pages: `dates.identical_across_pages`
- Pass: visible dates match the markup, with time zone, none in the future.
- Partial 0.5: visible date without markup, or markup without a visible date, or no time zone, or every article carries the same modified date (the build time, `dates.identical_across_pages`) while their content is clearly of different ages. Partial 0.25: visible date and markup disagree.
- Fail: future dates, or dates that change on every load or match today's date on old content (artificial refresh).
- FP: evergreen landing pages need no date. Docs that state currency with a version ("Astro v5", "API 2024-10") instead of a date carry the signal through the version; judge the version marker.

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

### Experiência de página

**`seo_cwv`** · SEO-57 · W6
- Look at: CrUX field data at p75, phone and desktop separately, for the origin or key URLs: LCP, INP, CLS.
- Evidence: `§ Site` (CrUX) · `crux`; without `CRUX_API_KEY` the field data is `unverifiable` (state it, never `fail`)
- Pass: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 on both form factors.
- Partial 0.5: any metric in "needs improvement" (LCP ≤ 4 s, INP ≤ 500 ms, CLS ≤ 0.25).
- Fail: any metric poor (LCP > 4 s, INP > 500 ms, CLS > 0.25).
- No field data → `unverifiable`, and point to `own_seo_cwv_campo`. Lab scores (Lighthouse) are never the result; quote them in the note at most.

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
- Evidence: `§ Text and content` (excerpts to quote); the exact-phrase web search is run by the agent with whatever web search tool the harness offers (load it if it is deferred). Without one the check is `unverifiable`
- Pass: no earlier copies elsewhere, or copies that point back to this site.
- Partial 0.5: quotes or syndicated passages with attribution but little added value.
- Fail: main content found verbatim on older pages of other domains without added value here.
- FP: the site's own syndication, press releases, legal boilerplate, manufacturer specs on ecommerce. Without a web search tool → `unverifiable`.

**`seo_malware`** · SEO-83 · W9 · exclusion
- Look at: Google Safe Browsing site status (transparencyreport.google.com/safe-browsing); injected spam (pharma, casino, hidden link blocks); scripts from unexpected hosts; redirects to unrelated domains; back-button hijacking scripts.
- Evidence: `§ Page anomalies` (hidden text), `§ Flags`, `§ Page signals` (scripts) · `pages[].{links.external_hosts,resource_urls.scripts,text_signals.hidden,meta_refresh,js_redirect_suspected}`; the Safe Browsing status is an external lookup (owner or web fetch), otherwise `unverifiable`
- Pass: no flag, nothing injected. Without the Safe Browsing lookup, judge the page signals alone and say "Safe Browsing não consultado" in the note; the owner confirms in Search Console → Security issues.
- Partial 0.5: suspicious third-party scripts from unknown hosts with no other sign.
- Fail: a Safe Browsing flag, or visible injected content or malicious redirects.
- FP: common analytics, tag managers, chat widgets and CDNs.
