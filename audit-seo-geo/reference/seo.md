# SEO mode

Scores how well Google and Bing can fetch, render, index and present the site, from public HTML/HTTP only. Every check, weight and spec id lives in `rubric.json`; this file says how to judge each one. Spec ids (SEO-nn) point to the spec `research/audit-seo-geo/criteria-spec.md` in the source repository.

## Judging a check

- **Result → score.** `pass` = 1, `fail` = 0, `partial` = the fraction in the anchor (0.5 when the anchor names none). `na` when the profile or `applies_when` rules the check out. `unverifiable` when the evidence that would decide it is missing (collector gap, no headless render, no CrUX data); it lowers coverage, so name what is missing in the note.
- **Site-level verdict from a sample.** Judge the sampled pages (≤ 10, stratified by section). A defect on the home or on a page meant to rank decides the result; the same defect only on secondary pages is usually `partial`. Quote the URL and what was observed.
- **Indexable pages only.** Login, cart, account, search-results and thank-you pages may legitimately be 401, `noindex` or blocked; leave them out of every "page meant to rank" test.
- **Intent.** A restriction the owner asked for (staging, private section, opt-out) is not a defect: record `pass` with a note, and keep it out of actions.
- **Exclusion checks** (`exclusion: true`) cap their category at 49 when they fail. Fail them only on clear evidence; when evidence is ambiguous, use `partial` or `unverifiable` and say what would settle it.
- **Spam category.** Fail only on an unambiguous, quotable pattern. Suspicion goes in the note with `pass` or `partial`.
- **Staging and local targets** (localhost, a private IP, a `staging.`/`preview.` host, or the user says so). Audit the build, not its exposure: a site-wide restriction that keeps the whole environment out of search (`noindex` on every page for every agent, `Disallow: /` for all, auth) is intended (`pass` with a note). A restriction that targets one agent, one device or some pages (a mobile-only `noindex`, one bot blocked, `nosnippet` on a page) would ship to production, so judge it as a defect. What the environment cannot show (HTTPS, the production host, CrUX, Search Console) is `unverifiable`. Say in the summary which results will change in production.
- **Redirect-stub root.** When the root only redirects (HTTP or meta refresh) to a locale or section, judge home-level checks (title, H1, site name, favicon, structured data) on `evidence.effective_home`; the stub itself is judged only in `seo_redirects`.

## Profile

Decide before scoring and write the reason in `profile.notes`.

**Type** (one): the purpose of the home plus the largest sitemap sections.
- `blog`: dated articles are most URLs. `news`: frequent dated reporting, bylines, sections like politics or sport.
- `ecommerce`: product and category pages with prices and cart. `local`: a physical business serving an area (address, hours, phone).
- `docs`: reference, guides, API pages. `saas`: product marketing for software sold by subscription, often with docs and blog under it.
- `portfolio`: a person or studio showing their work. `institucional`: an organization's presence without any of the above as the main purpose.
- Mixed sites: pick the type that matches the home's purpose and switch on the other type's conditional checks through `applies_when` (a SaaS blog still has `article_pages`).

**YMYL** (true/false): the topic can affect health, money, safety, legal rights or civic life, or the site takes payments or sensitive personal data. YMYL raises the bar for the quality indicators (expertise, trust, accuracy). It changes no scored anchor.

**Features** (`applies_when` ids, defined in `rubric.json`): set each from evidence and name the evidence. `sitemap_relevant` is on whenever the site publishes a sitemap (it is then judged as published), and on for large, new or news sites without one. Look for sponsor, affiliate and comment blocks before deciding `paid_or_ugc_links`. `js_heavy` is the important one: set it when the raw HTML lacks the main text, links or head tags that the rendered page or the visible page has.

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

The anchors are in three files; read all that apply before scoring:
- `seo-checks-crawl.md`: Acesso, Renderização, Canônica, Links, Internacional.
- `seo-checks-page.md`: Aparência, Mídia, Dados, Experiência, Spam.
- `seo-conditional.md`: rare features and site types, only the blocks the profile turns on.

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
