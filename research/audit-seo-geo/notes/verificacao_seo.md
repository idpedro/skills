# Verificação independente das trilhas SEO (seo_1 a seo_4)

Data: 2026-12-17. Método: as páginas citadas foram baixadas com `curl` (HTML bruto), convertidas em texto e consultadas com `grep`. Isso evita o resumo por modelo pequeno do WebFetch. O QRG foi lido em PDF bruto com `pdftotext`. Nenhuma nota foi editada.

Escopo: critérios VALIDADO com severidade de exclusão ou inelegibilidade, todas as afirmações com número, limite ou data, os CONTESTADO e os critérios duplicados. Veredictos: CONFIRMADO, DISTORCIDO, NÃO ENCONTRADO NA FONTE, FONTE INACESSÍVEL.

## 1. Distorções encontradas (o que corrigir)

| id | veredito | versão correta (citação da página) |
|---|---|---|
| S1-17 | DISTORCIDO (desatualizado e em conflito com S2-38) | O Googlebot busca 2 MB por URL, não 15 MB. googlebot: "Googlebot crawls the first 2MB of a supported file type, and the first 64MB of a PDF file". Blog 2026/03: "Googlebot currently fetches up to 2MB for any individual URL (excluding PDFs). This means it crawls only the first 2MB of a resource, including the HTTP header." O padrão de 15 MB vale para os demais rastreadores: "For any other crawler that doesn't specify a limit, the default is 15MB". A página overview-google-crawlers ainda diz "only crawl the first 15MB of a file" e cita "for example, 2MB" como limite menor. Usar S2-38. |
| S1-13 | DISTORCIDO (citação e severidade) | A frase "may never be indexed" não está em javascript-seo-basics. Texto real: "The following example is a bad practice, because Googlebot can't reliably resolve the URLs". Em mobile-first indexing, URL móvel com fragmento: "URL fragments are not indexable, these pages will be missing from the index". |
| S1-15 | DISTORCIDO (citação) | Texto real (mobile-first): "Google won't load content that requires user interactions (for example, swiping, clicking, or typing) to load." Não há "may never be indexed". O sentido se mantém: o conteúdo não é carregado. |
| S1-10 | DISTORCIDO (citação) | Texto real: "Conflicting or multiple rel="canonical" link tags may lead to unexpected results." (não "Duplicate or modified tags lead to unpredictable results"). Também: "you shouldn't use JavaScript to change the canonical URL to something else than the URL you specified as the canonical URL in the original HTML". |
| S2-25 | DISTORCIDO (citação) | "Google may stop trusting a site's dates" não existe. Fonte real é o post de 2023-06-26, não build-sitemap: "if your page changed 7 years ago, but you're telling us in the lastmod element that it changed yesterday, eventually we're not going to believe you anymore". Em build-sitemap: "Google uses the <lastmod> value if it's consistently and verifiably ... accurate." |
| S3-28 | CONFIRMADO com ressalva de severidade | 60x30 está correto ("Minimum 60x30 pixels, larger preferred"). A severidade real é inelegibilidade para recursos de vídeo: "To be eligible to appear in video features, a video must have a valid thumbnail image". Não encontrei "não é indexado". |
| S2-23 | CONFIRMADO em parte | Limites corretos (50 MB / 50.000 URLs; sitemaps.org: "Sitemap index files may not list more than 50,000 Sitemaps"; Bing: "Up to 50,000 child sitemap files"). "Sem aninhamento" NÃO ENCONTRADO NA FONTE nos textos lidos. O escopo por diretório está em build-sitemap ("affects only descendants of the parent directory"). |
| S4-33 | CONFIRMADO com ressalva | O texto é "generally won't show more than two web page listings ... we may still show more than two listings in cases where our systems determine it's especially relevant". A nota omite o "generally". |
| S1-12 | CONFIRMADO com paráfrase | Texto real: "Generally, Google can only crawl your link if it's an <a> HTML element". A frase "vast majority of the new pages Google finds every day [are through links]" existe no starter guide. |

## 2. Itens com exclusão ou inelegibilidade (VALIDADO)

| id | veredito | citação exata da página |
|---|---|---|
| S1-01 | CONFIRMADO | technical: "Google receives an HTTP 200 (success) status code." |
| S1-02 | CONFIRMADO | technical: "Googlebot isn't blocked." |
| S1-03 | CONFIRMADO | technical: "The textual content is in a file type that Google Search supports." |
| S1-04 | CONFIRMADO | how-search-works: "Robots meta rules disallow indexing" (lista de causas de não indexação) |
| S1-05, S2-40 | CONFIRMADO | js-seo: "When Google encounters the noindex tag, it may skip rendering and JavaScript"; "If you do want the page indexed, don't use a noindex tag in the original page code" |
| S1-07 | CONFIRMADO | how-search-works: "Google doesn't guarantee that it will crawl, index, or serve your page"; "Indexing isn't guaranteed" |
| S1-08, S2-54 | CONFIRMADO (Google); Bing FONTE INACESSÍVEL | how-search-works: "The quality of the content on page is low" |
| S1-11, S2-41 | CONFIRMADO | js-seo: "Add a <meta name="robots" content="noindex"> to error pages using JavaScript" (estratégia contra soft 404 em SPA) |
| S1-14 | CONFIRMADO | js-seo: "Google Search won't render JavaScript from blocked files or on blocked pages." |
| S1-16 | CONFIRMADO | starter guide: "they might not show up in search results or rank well" |
| S1-19 | CONFIRMADO | js-seo: "WRS may ignore caching headers. This may lead WRS to use outdated JavaScript or CSS resources." |
| S1-20, S2-44 | CONFIRMADO | mobile-first: "you can expect some traffic loss"; "Google may fail to crawl and index your page" (meta robots divergente); "this page will be missing from the index" (status de erro divergente) |
| S1-42 a S1-58 (spam) | CONFIRMADO (consequência geral) | spam-policies: "Sites that violate our policies may rank lower in results or not appear in results at all." Não reverifiquei cada definição individual. |
| S1-54, S4-24 | CONFIRMADO | spam-policies: política separada no EEE; fora do EEE "manual action". |
| S1-36 | CONFIRMADO | mobile-first: "Don't let ads harm your mobile page ranking." |
| S1-33 | CONFIRMADO | starter guide: "helps avoid potential negative consequences in your rankings in Google Search" |
| S1-26 | CONFIRMADO | helpful content: "While E-E-A-T itself isn't a specific ranking factor"; "trust is most important" |
| S1-28, S4-07 | CONFIRMADO | helpful content: "large amounts of text without manual oversight or curation represents little to no effort"; "Is the use of automation, including AI-generation, self-evident to visitors" |
| S2-02 | CONFIRMADO | robots_txt: "For the first 12 hours, Google stops crawling the site"; "for up to 30 days Google uses the last good version"; "If there's no cached version available, Google stops crawling the site." RFC 9309 §2.3.1.4: "MUST assume complete disallow". |
| S2-03 | CONFIRMADO | robots_txt: "Google's crawlers treat all 4xx errors, except 429, as if a valid robots.txt file didn't exist" (versão curta lida: "as if a ..."). |
| S2-05 | CONFIRMADO | js-seo: "Google Search won't render JavaScript from blocked files or on blocked pages." |
| S2-07 | CONFIRMADO | robots/intro: "its URL can still be indexed"; block-indexing: "the crawler will never see the noindex rule" (texto: "robots.txt file or the crawler can't access the page, the crawler will never see the ..."). |
| S2-09, S2-10, S2-11 | CONFIRMADO | robots-meta-tag: "Do not show this page, media, or resource in search results."; "the more restrictive rule applies"; `unavailable_after` e `noimageindex` existem. |
| S2-21 | CONFIRMADO | pagination: "In the past, Google used <link rel="next" ...> and <link rel="prev" ...>" (hoje não usa). |
| S2-27 | CONFIRMADO | post 2023-06-26: "the endpoint will stop functioning in 6 months"; "will result in a 404 error". |
| S2-31 | CONFIRMADO | consolidate-duplicate-urls: "it will completely block the page" (noindex). |
| S2-34, S2-36, S2-37 | CONFIRMADO | http-status-codes: "URLs that are already indexed and return a 4xx status code are removed from the index"; "removes from the index URLs that persistently return a server error". dont-404: "All 4xx HTTP status codes (again, except 429) will cause your content to be removed from Google Search." |
| S2-35 | CONFIRMADO | Page indexing report (support.google.com/webmasters/answer/7440203): "Blocked due to access forbidden (403)"; "Googlebot never provides credentials ... The page will not be indexed." |
| S2-38 | CONFIRMADO | Blog 2026/03: "Any bytes that exist after that 2MB threshold are entirely ignored. They aren't fetched, they aren't rendered, and they aren't indexed." Limite inclui cabeçalhos: "the limit includes HTTP request response headers". googlebot: "The file size limit is applied on the uncompressed data". |
| S2-39 | CONFIRMADO | js-seo: "Google also uses the rendered HTML to index the page." |
| S2-42 | CONFIRMADO | dynamic-rendering: "Dynamic rendering was a workaround and not a long-term solution" (passado: a página trata o recurso como histórico). |
| S2-43 | CONFIRMADO | mobile-first: "Google won't load content that requires user interactions". |
| S2-46 | CONFIRMADO | localized-versions: "If two pages don't both point to each other, the tags will be ignored." |
| S2-50 | CONFIRMADO | remove-information: "Requests made in the Removals tool last for about 6 months." |
| S3-39 | CONFIRMADO | sd-policies: "Items that are missing required properties are not eligible for rich results." |
| S3-38 | CONFIRMADO | sd-policies: "a page loses eligibility" (manual action de dados estruturados). |
| S3-42 | CONFIRMADO | sd-policies: "Google does not guarantee that your structured data will show up in search results". |
| S3-48 | CONFIRMADO | review-snippet: ineligible para estrelas em avaliações autoproduzidas; "then Google may take manual action" para avaliações falsas ou incentivadas sem divulgação; changelog jul/2026 sobre incentivadas. Dia 24 não confirmado (changelog agrupa por mês). |
| S3-20 | CONFIRMADO | google-images: "Google doesn't index CSS images." |
| S3-36 | CONFIRMADO | page-experience: "Beyond Core Web Vitals, other page experience aspects don't directly help your website rank higher". |
| S3-33 | CONFIRMADO | core-web-vitals: "Google Search always seeks to show the most relevant content, even if the page experience is sub-par". |
| S4-37 | CONFIRMADO | ai-optimization-guide: "You don't need to create new machine readable files, AI text files, markup, or Markdown to appear in Google Search"; "There's no requirement to break your content into tiny ..." |

## 3. Afirmações com número, limite ou data

| id | veredito | citação exata |
|---|---|---|
| S1-21, S2-22 | CONFIRMADO | sitemaps overview: "By small, we mean about 500 pages or fewer on your site." |
| S2-01 | CONFIRMADO | robots_txt: "Google enforces a robots.txt file size limit of 500 kibibytes (KiB). Content which is after the maximum file size is ignored." BOM: "Byte Order Mark (BOM) at the beginning" é tratado como linha inválida. |
| S2-04 | CONFIRMADO | robots_txt: "Google follows at least five redirect hops ... and then stops and treats it as a 404". |
| S2-23 | ver seção 1 | build-sitemap: "limit a single sitemap to 50MB (uncompressed) or 50,000 URLs". |
| S2-26 | CONFIRMADO | build-sitemap: "Google ignores <priority> and <changefreq> values." Bing: "changefreq and priority are ignored by Bing". |
| S2-32 | CONFIRMADO | 301-redirects/site-move: "follow up to 10 hops"; "ideally no more than 3 and fewer than 5". |
| S2-33 | CONFIRMADO | site-move: "Keep the redirects for as long as possible, generally at least 1 year." |
| S2-36 | CONFIRMADO | reduce-crawl-rate: duração de 500/503/429 "1-2 days"; maior que isso "may have a negative effect on how your site appears". |
| S2-52 | CONFIRMADO | large-site: "Large sites (1 million+ unique pages)"; "Medium or larger sites (10,000+ unique pages) with very rapidly changing content (daily)". |
| S2-55 | CONFIRMADO | ask-google: "Crawling can take anywhere from a few days to a few weeks"; "multiple times for the same URL won't get it crawled any faster". |
| S2-56 | CONFIRMADO | indexnow: "a minimum of 8 and a maximum of 128 hexadecimal characters"; "up to 10,000 URLs per post"; arquivo "{your-key}.txt". A inconsistência hexadecimal vs. letras/dígitos/hífen é real (a página diz as duas coisas). |
| S2-57 | CONFIRMADO como ausência | indexnow não menciona o Google; apenas "participating search engines". |
| S2-12 | CONFIRMADO | Bing 2012: "BingBot honors only one set of directives"; "you are also blocking BingBot altogether as a side effect". |
| S2-06 | CONFIRMADO (Bing) | Bing 2012 tem seção "Does BingBot honor the Crawl-delay directive?". Data de 2012: pode estar defasado. |
| S2-02 (RFC) | CONFIRMADO | RFC 9309: "500 kibibytes"; "Unreachable" Status. |
| S3-10 | CONFIRMADO | snippet: "There's no limit on how long a meta description can be". |
| S3-12 | CONFIRMADO | snippet: "Last updated 2026-04-20 UTC"; changelog abr/2026: "Added a new section on 'read more' deep links". |
| S3-16 | CONFIRMADO | favicon: "at least 8x8px"; "larger than 48x48px"; "A favicon isn't guaranteed to appear". |
| S3-13 | CONFIRMADO | site-names: subdiretório "Not supported". |
| S3-29 | CONFIRMADO (mês) | changelog set/2026: "Added creator property ... in VideoObject". O dia 24 não aparece. |
| S3-30 | CONFIRMADO | breadcrumb: "define a BreadcrumbList that contains at least two" ListItem. |
| S3-30 (desktop) | CONFIRMADO | changelog: "Breadcrumbs will continue to appear on desktop search results." |
| S3-33 a S3-35 | CONFIRMADO | web.dev: LCP "2.5 seconds or less" (poor ">4.0 seconds" só aparece no texto alternativo da imagem de web.dev/lcp); INP "above 500 milliseconds means a page has poor responsiveness"; CLS "Poor values are greater than 0.25"; p75: "75th percentile of page loads". |
| S3-34 (data) | NÃO ENCONTRADO NA FONTE | A data de 12/mar/2024 não está em web.dev/vitals nem em web.dev/inp ("stable Core Web Vital"); a nota já marcava como NÃO VERIFICADO. |
| S3-43 | CONFIRMADO | article: "There are no required properties"; "minimum of 50K pixels"; ISO 8601 e fuso do Googlebot. |
| S3-45 | CONFIRMADO | local-business: seção "Required properties"; casas decimais para `geo` aparecem. |
| S3-47 | CONFIRMADO | changelog: `EnergyConsumptionDetails` substituído por `Certification`; `hasAdultConsideration` em mai/2026. |
| S3-49 | CONFIRMADO (parcial) | changelog jun/2025: "Also removed the online event properties." |
| S3-53 | CONFIRMADO | dataset: "The summary must be between 50 and 5000 characters long"; changelog nov/2025: "Clarified that Dataset structured data is only used by Dataset Search". |
| S3-37, S3-section 3 (FAQ, HowTo, data-vocabulary, Critic Review etc.) | FAQ: CONFIRMADO. Demais: NÃO VERIFICADO | changelog: "This feature will no longer appear in Google Search starting May 7, 2026"; doc removido em jun/2026. Os registros de 2020-2023 ficam fora da página de changelog baixada (ela retorna até out/2023 e nem tudo aparece). |
| S4-30 | CONFIRMADO | Bing: "Generally, Bing prefers fresh content." |
| S4-57, S4-59, S1-39 a S1-41 | CONFIRMADO | support.microsoft.com (atualizada em dez/2026): fatores "listed in general order of importance"; "User engagement"; "Freshness"; "Page load time". |
| S4-12 e QRG | CONFIRMADO | QRG de "December 10, 2026". "Trust is the most important member of the E-E-A-T family"; "Any site that handles personal, private or sensitive data must provide extensive contact information"; "reputation research is required for all PQ rating tasks"; "small websites may have little or no reputation information. This is not indicative of high or low quality"; "an email address or social media link alone may be sufficient"; "Updating a page often does not make a page High Quality"; "Pages with fake dates that trick readers into thinking old content is new". |
| S4-17, S4-18 | CONFIRMADO | QRG, trechos acima. |
| S1-24 | FONTE INACESSÍVEL | Fonte é Botify (secundária); não reverificada. Observação: o prazo de "pelo menos 3 meses" é do Bing, enquanto o Google diz "generally at least 1 year" (contextos distintos). |
| S3-07, S3-02 (Bing 2014) | CONFIRMADO | blog Bing 2014: "OpenGraph annotations, or prominent text extracted from the page"; títulos vagos como "Home" evitados. Artigo de 2014. |
| S2-08 / S2-25 (Bing jul/2025) | CONFIRMADO | Bing: "IndexNow" e `lastmod` ISO 8601 no blog de jul/2025. |

## 4. CONTESTADO

| id | veredito | observação |
|---|---|---|
| S2-06 (Crawl-delay) | CONFIRMADO como divergência entre buscadores | O Google não usa `crawl-delay`; o Bing honra (post de 2012, sem fonte atual). |
| S4-35 | CONFIRMADO como tensão, não como contradição | ranking-systems-guide: "Passage ranking is an AI system we use to identify individual sections or 'passages'". ai-optimization-guide: "no requirement to break your content into tiny pieces". As duas frases coexistem; a reconciliação é inferência da nota. |
| S3 (FAQ 7/mai vs 15/jun) | CONFIRMADO | O changelog explica as duas datas (aviso e efeito em 2026-05-07, doc removido em jun/2026). |
| S1-17 vs S2-38 | DISTORCIDO em S1-17 | Ver seção 1. |

## 5. Não reverificados

- FONTE INACESSÍVEL: Bing Webmaster Guidelines e ajuda do BWT (carregam por JS). Isso afeta S1-08 (Bing), S1-22, S1-61 a S1-63, S2-58, S3-11 (Bing), S3-39 (Bing), S4-29 e S4-58 (BING-GEO, "Prompt Injection and AI Manipulation"). Todos continuam FONTE ÚNICA ou NÃO VERIFICADO.
- FONTE INACESSÍVEL: políticas e best practices do Google News (as URLs de `/specialty/news/...` e `/appearance/google-news-policies` devolvem 404), então S4-48 a S4-51 (inclui limites de título "10 caracteres, 2 a 22 palavras, <110") não foram reverificados.
- Não reverificados por falta de tempo: páginas Local Business Profile, e-commerce (EC-REV, EC-URL), e a definição individual de cada política de spam (apenas a consequência geral e o EEE foram confirmados).
- O QRG não contém "word count" nem "keyword density" nas buscas feitas (S4 seção 6): não reverifiquei a contagem exata, só a existência das citações acima.

## 6. Critérios duplicados entre as notas (para o merge)

Pares com mesma condição de teste:

- 200/erro/soft 404: S1-01 ~ S2-34; S1-11 ~ S2-34 ~ S2-41
- Bloqueio por robots/noindex: S1-02 ~ S2-05; S1-23 ~ S2-07 ~ S3-08; S1-04 ~ S2-09; S1-05 ~ S2-40; S3-14 ~ S1-02
- Canonical e duplicatas: S1-09 ~ S2-28 ~ S2-29 ~ S2-30; S1-10 ~ S2-28 ~ S2-40
- Redirects: S1-24 ~ S2-32; S1-50 ~ S2-32
- Links e âncoras: S1-12 ~ S2-13 ~ S2-14; S1-13 ~ S2-13 ~ S2-41; S1-33 ~ S2-15 ~ S2-16
- JS e renderização: S1-14 ~ S2-39; S1-15 ~ S2-43; S1-19 sem par
- Mobile: S1-20 ~ S2-44 ~ S2-45
- Tamanho de arquivo: S1-17 ~ S2-38 (CONFLITO: 15 MB vs 2 MB; vale S2-38)
- Sitemap: S1-21 ~ S2-22; S1-22 ~ S2-56; S1-24 ~ S2-32
- Pontos de multilíngue: S1-40 ~ S2-46 ~ S2-47 ~ S3-05 ~ S3-32
- Paginação e e-commerce: S2-21 ~ S4-41; S2-18/19/20 ~ S4-41/S4-42
- Título: S1-29 ~ S3-01 ~ S3-02 ~ S3-03; S1-27 ~ S3-02
- Meta description: S1-30 ~ S3-09 ~ S3-10
- Imagens: S1-34 ~ S3-21 ~ S3-20; S1-32 ~ S2-17
- Dados estruturados: S1-35 ~ S3-38 ~ S3-39 ~ S3-40 ~ S4-20
- Core Web Vitals e page experience: S1-38 ~ S3-33 a S3-36
- Anúncios: S1-36 ~ S4-15
- Datas e frescor: S1-37 ~ S3-18 ~ S3-19 ~ S4-17 ~ S4-18 ~ S4-30
- Qualidade e originalidade: S1-25 ~ S4-02 ~ S4-03; S1-26 ~ S4-04 ~ S4-10 ~ S4-12; S1-27 ~ S4-09; S1-37 ~ S4-18; S1-08 ~ S2-54
- IA e escala: S1-28 ~ S4-07 ~ S4-19; S1-46 ~ S4-21; S1-47 ~ S4-22; S1-48 ~ S4-23; S1-28 ~ S4-58; S4-21 ~ S4-26 ~ S4-47 (doorway)
- Spam: S1-42 ~ S4-27 (cloaking); S1-43 ~ S4-27 (texto oculto); S1-44 ~ S4-28; S1-49 ~ S4-26 ~ S4-47; S1-54 ~ S4-24; S1-55 ~ S4-25; S1-62 ~ S4-29
- Local: S3-45 ~ S4-46; S3-31 sem par
- Pontos de contato e autoria: S3-43 (author) ~ S4-05; S3-50 ~ S4-52
- Status/diagnóstico: S2-54 ~ S2-55 ~ S1-07

Pares com conclusões diferentes ou tensão:

- S1-17 (15 MB) contra S2-38 (2 MB): S1-17 está desatualizado.
- S1-24 (301 por "3 meses", Bing, secundário) contra S2-33 (Google "generally at least 1 year"): contextos distintos, não conflito real.
- S1-21 / S2-22 (sitemap condicional) contra S1-22 (Bing destaca sitemap + IndexNow): Google diz opcional para sites pequenos, Bing recomenda. Sem conflito factual, mas a recomendação final deve distinguir os dois.
- S2-32 (saltos: 10, "ao menos 5" em robots.txt, ideal ≤ 3): confirmado como números diferentes para contextos diferentes.
- S4-35 (passage ranking vs. sem chunking): ver seção 4.
