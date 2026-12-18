# SEO mode: conditional checks

Anchors for SEO checks that only a rare feature or a site type turns on. `seo.md` holds the rules for judging, the profile and every other check; read it first. Read here only the blocks whose gate (after the weight) matches `profile.features` or `profile.type`; the scaffold has already set the rest to `na`.

| check | gate |
|---|---|
| `seo_rel_links` | `paid_or_ugc_links` |
| `seo_orcamento_rastreio` | `large_site` |
| `seo_imagens_descoberta` | ecommerce, portfolio, news |
| `seo_video` | `has_video` |
| `seo_schema_reviews` | `has_review_markup` |
| `seo_intersticios` | `has_ads_or_modals` |
| `seo_facetas_paginacao` | `faceted_or_paginated` |
| `seo_categorias_vazias` | ecommerce |
| `seo_nap_local` | local |
| `seo_news` | news |

<!-- category: Links e descoberta -->
**`seo_rel_links`** · SEO-30 · W2 · `paid_or_ugc_links`
- Look at: `rel` on affiliate, sponsored and user-generated outbound links; `nofollow` on internal links.
- Evidence: `§ Page signals` (ext rel tot/nf/sp/ugc/none) · `pages[].external_rel.{total,nofollow,sponsored,ugc,no_rel,sample_no_rel}`, `internal_nofollow`
- Pass: paid links carry `sponsored` (or `nofollow`), UGC links carry `ugc` (or `nofollow`); internal links are followed.
- Partial 0.5: some paid or UGC links lack `rel`, or `nofollow` on some internal links.
- Fail: affiliate or sponsored links systematically without `rel`, or `nofollow` on the main internal navigation.
- FP: editorial outbound links need no `rel`.

<!-- category: Links e descoberta -->
**`seo_orcamento_rastreio`** · SEO-37 · W2 · `large_site`
- Look at: a conditional GET with the page's ETag or Last-Modified (does it return 304?); soft 404s and redirect chains in the sample.
- Evidence: `§ Site` (Conditional GET), `§ Flags` · `conditional_get.{validators,status,supports_304}` (home only), `soft404`, `pages[].redirect_types.chain_length`; real crawl-budget data (logs) is owner-only
- Pass: 304 supported; no soft 404s; short chains.
- Partial 0.5: no 304 support, the rest fine.
- Fail: soft 404s and long chains in volume.
- FP: the owner's Crawl Stats are the real measure (`own_seo_logs_googlebot`).

<!-- category: Imagens e vídeo -->
**`seo_imagens_descoberta`** · SEO-52 · W2 · ecommerce, portfolio, news
- Look at: image entries in the sitemap for hard-to-discover images; CDN image hosts reachable and not blocked; `ImageObject` with `contentUrl` plus one of `creator`, `creditText`, `copyrightNotice`, `license` when licensing matters.
- Evidence: `§ Sitemap` (image entries), `§ Structured data` · `sitemap.image_entries`, `pages[].jsonld.nodes` (ImageObject), `pages[].resource_urls.images` (CDN hosts)
- Pass: key images discoverable through HTML or sitemap and reachable; licence data where the owner sells or licenses images.
- Partial 0.5: images loaded only by JS without sitemap entries.
- Fail: the image CDN is blocked by its own robots.txt.
- FP: licence metadata is only needed when the owner wants the "Licensable" badge.

<!-- category: Imagens e vídeo -->
**`seo_video`** · SEO-53 · W8 · exclusion · headless · `has_video`
- Look at: whether the video is the main content of its own page; presence in the rendered DOM without a click; thumbnail reachable, ≥ 60×30 px, same URL across metadata; `VideoObject` with `name`, `thumbnailUrl`, `uploadDate`.
- Evidence: `§ Page anomalies` (video) · `pages[].video.{video_tags,embeds,jsonld_videoobject}`; presence after render and thumbnail size are not collected: read `pages/`, otherwise `unverifiable`
- Pass: watch page with the video in the rendered HTML and a complete `VideoObject` with a valid thumbnail.
- Partial 0.5: `VideoObject` missing a required property or no dedicated watch page.
- Fail: no valid thumbnail, or the video loads only after a click (not eligible for video features).
- FP: a background or decorative video is not "video content"; mark `na`.

<!-- category: Dados estruturados -->
**`seo_schema_reviews`** · SEO-56 · W8 · exclusion · `has_review_markup`
- Look at: `Review`/`AggregateRating` on `LocalBusiness` or `Organization` about the site's own business (self-serving), ratings imported from other sites, ratings not visible on the page.
- Evidence: `§ Structured data` · `pages[].structured_data.self_serving_review`, `pages[].jsonld.nodes`; whether the ratings are visible on the page is read from `pages/`
- Pass: reviews are visible, from real users, about a product or item, not self-serving.
- Partial 0.5: ratings marked up but not visible on the page.
- Fail: self-serving stars on `LocalBusiness`/`Organization` (including third-party widgets), or aggregated ratings from other sites.
- FP: product reviews collected on the site itself are allowed.

<!-- category: Experiência de página -->
**`seo_intersticios`** · SEO-58 · W2 · headless · `has_ads_or_modals`
- Look at: a phone-sized render on load: modals, interstitials, ads covering the main content; how much of the first screen is content.
- Evidence: not collected without headless; read `pages/` for dialog, modal and ad markup and `headless.pages[]`; otherwise `unverifiable`
- Pass: content visible on load; banners small and dismissible.
- Partial 0.5: a dismissible modal covering the content on load.
- Fail: ads or interstitials dominate the first screen or block access to the content.
- FP: legally required cookie consent and age gates are acceptable when they are small or required.

<!-- category: Específicos do tipo de site -->
**`seo_facetas_paginacao`** · SEO-32, 89, 90, 91 · W3 · `faceted_or_paginated`
- Look at: filter, sort, calendar and internal-search links reachable by `<a href>` (do they multiply without end?); an invented empty filter combination and a page number past the last (status); whether facets meant to stay out are disallowed in robots.txt, with `&` as the separator; each paginated page with its own URL, `<a href>` links and self-canonical; "load more" and infinite scroll backed by crawlable page links; product variants with their own URLs.
- Evidence: `§ Page anomalies` (head extras) · `pages[].{links.internal_paths_all,head_extras.{rel_next,rel_prev}}`; links are read from `pages/`. The invented empty-filter and past-last-page probes are not run, so those parts are `unverifiable`
- Pass: bounded URL space, 404 for empty or out-of-range, crawlable pagination with self-canonicals.
- Partial 0.5: pagination canonicalised to page 1, or "load more" without page links, or facets crawlable but bounded.
- Fail: infinite calendar or filter combinations reachable by links, or empty combinations answering 200.
- FP: `rel=next/prev` is not needed (see `pop_rel_next_prev`).

<!-- category: Específicos do tipo de site -->
**`seo_categorias_vazias`** · SEO-92 · W2 · ecommerce
- Look at: category pages with zero products or only boilerplate; their indexability.
- Evidence: `§ Pages` (words, JSON-LD), `§ Page signals` (robots) · read category pages in `pages/`
- Pass: empty categories are `noindex` or 404; categories have their own useful text or listing.
- Partial 0.5: a few empty categories indexable.
- Fail: many empty categories indexable and linked.
- FP: unique product descriptions are not required by Google; judge emptiness, not originality.

<!-- category: Específicos do tipo de site -->
**`seo_nap_local`** · SEO-94 · W8 · exclusion · local
- Look at: visible business name, address, phone and hours against `LocalBusiness` (most specific subtype, hours format).
- Evidence: `§ Structured data`, `§ Text and content` · `pages[].jsonld.nodes` (LocalBusiness), visible name, address, phone and hours in `pages/`
- Pass: visible NAP and hours match the markup.
- Partial 0.5: generic `LocalBusiness` where a subtype exists, or hours missing from markup.
- Fail: markup NAP differs from the visible NAP, or `LocalBusiness` without `address`.
- FP: consistency across external directories is not checked (not a documented rule).

<!-- category: Específicos do tipo de site -->
**`seo_news`** · SEO-95, 96 · W8 · exclusion · news
- Look at: bylines and dates on articles; author pages and `author.url`; publisher, company and contact information; ad density against content; sponsored content disclosed; opinion labelled; headline consistent with `<title>`, no date in the title.
- Evidence: `§ Dates, authors and trust` · `pages[].{author_signals,trust_links,dates}`; ad density and sponsorship labels are read from `pages/`
- Pass: all transparency elements present; ads secondary; sponsorship and opinion labelled.
- Partial 0.5: author pages or contact missing, or opinion unlabelled.
- Fail: no bylines or dates, or ads exceed the content, or undisclosed sponsorship.
- FP: the Google News policy pages could not be re-verified (404 in the research); say so in the note.
