# Práticas populares

Practices users often ask about that the evidence does not support (spec tier "Sem respaldo"). Read this in every mode. They are evaluated so the owner gets a straight answer, and they stay out of every mode score.

## How the section works

- **The gauge measures adoption, not quality.** `pass` = the site does the practice, `partial` = on some pages, `fail` = it does not, `na` = the practice cannot apply (no pagination for `pop_rel_next_prev`). The renderer computes a 0–100 gauge with the usual formula and shows it only in this section. A high gauge is neither good nor bad; say so in the section intro.
- **Evidence** is the same as for any check: URL plus what was observed.
- **Wording.** One neutral sentence per item, in pt-BR, from the template:
  - "Você tem X. Isso não afeta a nota porque …"
  - "Você não tem X. Isso não afeta a nota porque …"
  Complete the "porque" with the item's `why_not_scored` from `rubric.json`, then link its sources. Describe; do not tell the owner to add or remove the practice, and do not praise or blame it.
- **Actions.** Popular items never become actions. If the owner asks about one, answer in the note; the handoff prompt tells the coding agent to leave them alone.
- **Cost exceptions.** When a practice has a real side effect, state it as fact in the same sentence, still without scoring: FAQ or HowTo markup that describes content not visible on the page breaks the structured-data guidelines (that defect is scored in `seo_schema_politicas`, not here).

## Items

| id | evaluate | pass / partial / fail | evidence |
|---|---|---|---|
| `pop_llms_txt` | `/llms.txt` status and whether the body is text | 200 with content / 200 but empty or HTML / 404 | `§ Endpoints` · `endpoints["llms.txt"]` |
| `pop_markdown_ia` | `llms-full.txt`, `.md` page variants, JSON profiles or other "for AI" endpoints | one or more exist with content / exist but stale or empty / none | `§ Endpoints` (llms-full, profile.json, resume.md, curriculo.md, alternates) · `endpoints.*`, `declared_alternates` |
| `pop_faq_howto_schema` | `FAQPage`, `HowTo` and other retired types (sitelinks search box, data-vocabulary.org, SpecialAnnouncement) in JSON-LD | on key pages / on some pages / none | `§ Structured data` (FAQ/HowTo) · `pages[].jsonld.{faq_count,howto_step_count,type_counts}` |
| `pop_formatacao_respostas` | Q&A blocks, lists, tables or a summary box at the top of key pages | on most key pages / some / none | `§ Text and content` (details/summary, '?') · `pages[].{details_count,question_marks,counts.{ul,ol,table}}`, `pages/` |
| `pop_blocos_curtos` | main text deliberately cut into very short paragraphs or sections (most paragraphs one or two sentences) | most key pages / some / none | `§ Text and content` (paragraphs, short share) · `pages[].text_signals.paragraphs` |
| `pop_estatisticas_citacoes` | numbers, quotations and named sources per key page | several per page / a few / none | `§ Text and content` (numbers, years) · `pages[].{numbers_count,years_found,sample_numbers,links.external_hosts}` |
| `pop_schema_ia` | types or properties no Google rich result asks for (`knowsAbout`, `alumniOf`, large `@graph` entity sets) | present on key pages / some / none | `§ Structured data`, `§ Text and content` (JSON-LD nodes) · `pages[].jsonld.{types,same_as,nodes}` |
| `pop_meta_keywords` | `<meta name="keywords">` | on most pages / some / none | `§ Page anomalies` (meta keywords) · `pages[].meta_tags.keywords` |
| `pop_comprimento_title_description` | titles within 60 characters and descriptions within 155 | ≥ 80% of sampled pages / some / few | `§ Pages` (title (len), description (len)) · `pages[].{title_length,description_length}` |
| `pop_h1_unico_ordem` | exactly one H1 per page and no skipped heading levels | all sampled pages / some / none | `§ Pages` (H1 count), `§ Page anomalies` (heading skips) · `pages[].{h1_count,heading_skips}` |
| `pop_contagem_palavras` | words in the main text of content pages against the 300-word minimum tools ask for | all content pages ≥ 300 / some / none (`na` on sites with no content pages) | `§ Pages` (words) · `pages[].word_count` |
| `pop_sitemap_priority` | `<priority>` and `<changefreq>` in the sitemap | both filled / one / neither (`na` without a sitemap) | `§ Sitemap` (priority/changefreq filled) · `sitemap.entries_sample[].{priority,changefreq}` |
| `pop_sitemap_sempre` | a sitemap on a small, well-linked site | present / — / absent (`na` when `seo_sitemap` applies) | `§ Sitemap` · `sitemap.{status,url_count}`, `robots.sitemaps` |
| `pop_canonical_toda_pagina` | `rel=canonical` on every sampled page | all / some / none | `§ Page signals` (canonical) · `pages[].canonical` |
| `pop_rel_next_prev` | `<link rel="next">`/`"prev"` on paginated pages | present / partial / absent (`na` without pagination) | `§ Page anomalies` (head extras) · `pages[].head_extras.{rel_next,rel_prev}` |
| `pop_meta_geo` | `geo.region`, `geo.placename`, `ICBM` meta tags | present / — / absent | `§ Page anomalies` (head extras) · `pages[].head_extras.geo_meta` |

Examples of the tone:
- "Você não tem `/llms.txt`. Isso não afeta a nota porque o Google diz que o arquivo não ajuda nem prejudica e estudos com centenas de milhares de domínios não acharam efeito."
- "Você tem um único H1 por página. Isso não afeta a nota porque o Google diz que quantidade e ordem de headings não importam; o que a nota olha é haver um título principal claro (`seo_h1`)."

## Não avaliamos

Popular claims that public HTML/HTTP cannot check. If the owner asks, answer with the reason; they get no row and no gauge weight.

- Keyword density as a target (SEO-107): no source gives a percentage; only stuffing is condemned, and that is scored in `seo_stuffing`.
- "E-E-A-T score" or mandatory author bio (SEO-116): E-E-A-T is a rater lens, not a ranking factor; authorship is an indicator (`ind_autoria_expertise`).
- HTTPS, mobile-friendliness or no interstitials as direct ranking factors (SEO-117): they are judged as trust and access in `seo_variantes_url`, `seo_movel_paridade`, `seo_intersticios`.
- Perfect Lighthouse score (SEO-118): only field Core Web Vitals count (`seo_cwv`).
- Requesting recrawls repeatedly (SEO-112) and crawl budget on a small site (SEO-115): owner actions with no effect.
- AI-text detectors or "AI origin" (SEO-120): quality counts, not origin.
- Backlinks, "domain authority" (SEO-121) and backlinks as a cause of AI citation (GEO-33): no source defines the metric, and link counts measured after citations cannot show cause.
- Exact-match domain (SEO-122), NAP consistency across directories (SEO-123), Bing claims about AI-triggering text or offensive content (SEO-125, 126): unverified or secondary sources only.
- Keyword stuffing as a GEO tactic (GEO-34): scored as spam in `seo_stuffing`.
- Writing for "query fan-out" (GEO-35): a vendor hypothesis; targeting it on purpose risks the scaled-content policy (`seo_escala`).
- A single engine-independent "GEO score" (GEO-36): the GEO score here measures access and eligibility only (see `geo.md`).
- AI crawler 404 rates (GEO-38), Google top 10 = AI Overview citation (GEO-39), `utm_source=chatgpt.com` as an official referral (GEO-40), the Perplexity publisher program (GEO-41): need logs or measurement, or the claim is unverified.
