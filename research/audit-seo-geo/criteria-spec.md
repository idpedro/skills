# Critérios de avaliação SEO e GEO: especificação

Data: 2026-12-17. Base: as seis notas de pesquisa (`seo_1` a `seo_4`, `geo_1`, `geo_2`) e as duas verificações (`verificacao_seo.md`, `verificacao_geo.md`) em `notes/`. As verificações prevalecem sobre as notas: DISTORCIDO foi trocado pela versão corrigida; NÃO ENCONTRADO NA FONTE virou NÃO VERIFICADO; SEGUNDA MÃO não conta como fonte independente.

A especificação tem duas partes independentes. A Parte A (SEO) roda sozinha. A Parte B (GEO) também roda sozinha: ela não repete critérios de acesso e indexabilidade, e sim lista na tabela B.2 os ids SEO que funcionam como portão, que devem ser executados junto quando só o GEO for pedido.

## Convenções

**Status** (protocolo): VALIDADO (duas fontes independentes concordam, ou a plataforma documenta o próprio comportamento); FONTE ÚNICA; CONTESTADO; NÃO VERIFICADO.

Harmonização aplicada: (1) Quando `seo_1` marcou "FONTE ÚNICA (Google)" uma política ou regra que é o Google descrevendo o próprio sistema, adotei VALIDADO. O cabeçalho da seção 2.5 de `seo_1` já declara isso para as políticas de spam, e é a regra do protocolo. (2) Itens que só existem no QRG (diretrizes para avaliadores) continuam FONTE ÚNICA, porque o próprio Google diz que essas notas "don't directly influence ranking". (3) Recomendações de plataforma sem mecanismo declarado, que as notas e a verificação mantiveram FONTE ÚNICA (por exemplo, G1-08, G1-16), continuam assim.

**Detecção:** S = script sobre HTML/HTTP público; S+ = script com navegador headless (DOM renderizado); L = julgamento por LLM sobre o conteúdo; D = só com ferramenta do dono (Search Console, Bing Webmaster Tools, logs, WAF, Perfil da Empresa); N = não detectável externamente; P = medição externa repetida (prompts repetidos, ferramentas de terceiros).

**Custo:** baixo = 1 a 2 fetches; médio = vários fetches, navegador headless ou os tokens de uma página; alto = crawl ou amostra de muitas páginas, buscas externas ou protocolo repetido.

**Tier:**
- **Núcleo**: VALIDADO e aplicável a todos os sites, ou VALIDADO com severidade de exclusão ou inelegibilidade.
- **Núcleo (se aplicável)**: VALIDADO com severidade de exclusão ou inelegibilidade, mas o critério só existe quando o site tem o recurso ou é do tipo indicado (por exemplo, SPA, vídeo ou dados estruturados). Nesse caso, a regra de exclusão vale antes do recorte por tipo.
- **Condicional**: restrito a tipos de site ou recursos, sem severidade de exclusão. Também recebe os itens FONTE ÚNICA de aplicação geral, que devem ser reportados como observação, sem peso de nota.
- **Só dono**: exige ferramenta do dono. Na Parte B, também medição externa repetida (P).
- **Sem respaldo**: recomendação popular sem suporte, contestada ou não verificada. A auditoria deve dizer explicitamente que o item não é pontuado.

**Origem:** ids das notas que foram fundidos (S1 a S4 = `seo_1` a `seo_4`; G1, G2 = `geo_1`, `geo_2`). Os pares de fusão são os listados nas verificações.

---

# PARTE A: SEO

## A.1 Princípios

| # | princípio | fontes mais fortes |
|---|---|---|
| P1 | Só compete o que o buscador consegue buscar, renderizar e indexar: resposta 200, rastreador não bloqueado, sem `noindex`, conteúdo presente no HTML renderizado e links em `<a href>`. Cumprir isso torna a página elegível, mas não garante nada ("Indexing isn't guaranteed"). | G-TECH; G-JS; G-LINKS; G-HSW |
| P2 | Sinais consistentes resolvem a URL canônica: redirect, `rel=canonical`, links internos, sitemap, hreflang e a versão móvel devem apontar para a mesma URL. O índice usa a versão móvel. | G-CANON; G-MFI |
| P3 | Os sistemas tentam premiar conteúdo feito para pessoas, original e confiável. E-E-A-T é uma lente de avaliação, não um fator ("isn't a specific ranking factor"); dentro dela, Trust é o elemento central. | G-HC; QRG; BING-HOW |
| P4 | Manipulação é penalizada independentemente do método, inclusive com IA: cloaking, texto oculto, stuffing, conteúdo em escala sem valor, scraping, doorways. A consequência é "may rank lower in results or not appear in results at all". | G-SPAM; QRG 4.6 |
| P5 | Aparência é elegibilidade, não garantia: título, snippet, favicon e rich results dependem de regras documentadas, e o Google reescreve ou omite quando elas falham. | G-SDPOL; G-TITLE; G-FAV |
| P6 | Da experiência de página, só os Core Web Vitals entram diretamente no ranking, e a relevância vem antes. HTTPS, versão móvel e interstícios "don't directly help your website rank higher". | G-PX; G-CWV |

## A.2 Regras de leitura (valem para toda a Parte A)

1. "Indexável" significa elegível, não indexado. A presença real no índice só se confirma com D (SEO-100). Fontes: G-HSW, G-SDPOL ("does not guarantee").
2. Antes de julgar o conteúdo, classificar o tema como YMYL ou não YMYL, para calibrar o rigor de SEO-64 a SEO-69 (S4-11; QRG 2.3: páginas YMYL "require the most scrutiny").
3. Critérios julgados por LLM (L) são reportados como indicador com a evidência citada, nunca como nota. Não há estudo que valide LLM como avaliador de qualidade ou de E-E-A-T (ver A.6).
4. Falta de reputação externa em site pequeno ou pessoal é neutra (QRG 3.3.5: "not indicative of high or low quality").
5. Orçamento de rastreio só importa para sites com 10 mil+ URLs e mudança diária, ou 1 milhão+ (G-BUDGET). Em sites pequenos, o tema não se aplica.
6. Crawl, sitemap e detecção de escala usam amostra (por seção, com profundidade limitada), e não varredura completa. Os critérios marcados "amostra" seguem isso (S2-14, S2-18, S2-24, S4-21, S4-42).

## A.3 Critérios

### A.3.1 Acesso e indexabilidade

| id | critério (condição testável) | por quê | fontes | status | aplica-se a | detecção | custo | severidade declarada | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-01 | Toda URL que deve ser indexada responde HTTP 200, sem redirecionar para página de erro | Só páginas 200 entram no índice; URLs já indexadas que passam a 4xx saem | G-TECH; G-HTTP | VALIDADO | todos | S | baixo | "aren't indexed"; "already indexed and return a 4xx ... are removed from the index" | Núcleo | S1-01, S2-34 |
| SEO-02 | URL inexistente (forjada) responde 404/410 real. Não há soft 404 (200 com "não encontrado"). Em SPA: 404 real, redirect para URL 404 ou `noindex` injetado por JS | Soft 404 continua sendo rastreado e é reportado como erro | G-JS; G-HTTP; G-PIR | VALIDADO | todos; SPA | S (URL forjada) + L (soft 404 com pouco conteúdo) | baixo | soft 404 reportado; consumo de rastreio | Núcleo | S1-11, S2-34, S2-41 |
| SEO-03 | `robots.txt` não bloqueia (para Googlebot e Bingbot) URLs que devem ser indexadas nem JS/CSS/imagens necessários para renderizar. Matching: grupo de user-agent mais específico, caminho case-sensitive, `*` e `$`, regra mais longa vence, empate fica com a menos restritiva | "Googlebot isn't blocked" é requisito técnico; o Google não renderiza JS bloqueado | G-TECH; G-RTXT; G-JS | VALIDADO | todos | S (parse + amostra de URLs) | médio | "Google Search won't render JavaScript from blocked files or on blocked pages"; "might not show up in search results or rank well" | Núcleo | S1-02, S2-05, S1-16, S3-14, S3-17 |
| SEO-04 | Se existe, `/robots.txt` fica na raiz do host, responde 2xx, é UTF-8 sem BOM, tem menos de 500 KiB e segue no máximo 5 redirects. Um 4xx (exceto 429) equivale a "sem restrições" e não é falha | Conteúdo além do limite é ignorado; a linha com BOM é inválida; depois de 5 saltos o Google trata como 404 | G-RTXT; RFC9309 | VALIDADO | todos | S | baixo | "Content which is after the maximum file size is ignored"; regras Disallow ignoradas com 4xx | Núcleo | S2-01, S2-03, S2-04 |
| SEO-05 | `/robots.txt` não responde 5xx, 429 nem erro de rede | O Google para de rastrear o site; o RFC manda assumir bloqueio total | G-RTXT; RFC9309 §2.3.1.4 | VALIDADO | todos | S (instantâneo); histórico só D | baixo | "For the first 12 hours, Google stops crawling the site"; depois usa a última versão boa por até 30 dias e, sem cache, para. RFC: "MUST assume complete disallow"; após cerca de 30 dias o crawler "MAY assume" que o arquivo está indisponível | Núcleo | S2-02, G1-40 (corrigido) |
| SEO-06 | `robots.txt` não é usado para tirar página do índice. Páginas a excluir têm `noindex` (ou autenticação) e continuam rastreáveis. Não há `noindex` dentro do robots.txt (não suportado), e `crawl-delay` não é tratado como efetivo no Google | `Disallow` impede o rastreador de ver o `noindex`, e a URL bloqueada ainda pode ser indexada sem conteúdo | G-RINTRO; G-BLOCK; G-RTXT | VALIDADO (Google). `crawl-delay`: divergência entre buscadores (Bing honra, fonte de 2012) | todos | S (cruzar Disallow com meta/header numa amostra) | baixo | "its URL can still be indexed"; "the crawler will never see the noindex rule" | Núcleo | S1-23, S2-06, S2-07, S3-08 |
| SEO-07 | Meta robots e `X-Robots-Tag` não contêm `noindex`/`none` em páginas a indexar. Checar HTML bruto, header e, se houver JS, o DOM renderizado | `noindex` remove a página dos resultados; `X-Robots-Tag` é o único meio para arquivos não HTML | G-RMETA; G-HSW | VALIDADO | todos | S (HTML + header); S+ (DOM) | baixo / médio | "Do not show this page, media, or resource in search results" | Núcleo | S1-04, S2-09 |
| SEO-08 | O JS não injeta nem remove `noindex` e não troca o `rel=canonical` por outra URL. Página a indexar não traz `noindex` no HTML original | Com `noindex` no HTML, o Google pode pular a renderização | G-JS; G-CANON | VALIDADO | JS-heavy, SPA | S+ (bruto × renderizado) | médio | "may skip rendering and JavaScript"; "don't use a noindex tag in the original page code" | Núcleo (se aplicável) | S1-05, S1-10, S2-40 |
| SEO-09 | Diretivas restritivas aparecem só quando são intencionais: `nosnippet`, `max-snippet:0`, `noimageindex`, `unavailable_after` vencida, `data-nosnippet`, `notranslate`. Regras conflitantes entre meta e header, ou entre `robots` e `googlebot`, são coerentes | Essas diretivas limitam snippet, imagem e tradução; em conflito, vale a mais restritiva. No Google, `nosnippet`/`max-snippet` também afetam AI Overviews (ver GEO-01) | G-RMETA; G-SNIP; G-TRANSL | VALIDADO | todos; multilíngue (`notranslate`) | S | baixo | sem snippet; página some após a data; imagens não indexadas; "the more restrictive rule applies" | Núcleo | S2-10, S2-11, S3-11, S3-32 |
| SEO-10 | Páginas indexáveis não devolvem 401/403 ao Googlebot (WAF, proteção contra bots, CDN, geobloqueio) | O Googlebot não envia credenciais; 403 vira "Blocked due to access forbidden" | G-PIR; G-HTTP; G-404 | VALIDADO | todos | S parcial (UA de Googlebot não prova que os IPs reais passam); confirmação D | médio | "The page will not be indexed" | Núcleo | S2-35 |
| SEO-11 | Sem 5xx/429 recorrentes e com latência baixa. O site não usa 4xx para limitar rastreio; usa 500/503/429 e só por pouco tempo | Erro persistente remove URLs; 4xx remove conteúdo | G-HTTP; G-RATE; G-404 | VALIDADO | todos | S (instantâneo); recorrência D | baixo | "removes from the index URLs that persistently return a server error"; 5xx/429 por mais de 1 a 2 dias "may have a negative effect"; "All 4xx ... will cause your content to be removed" | Núcleo | S1-18, S2-36, S2-37 |
| SEO-12 | O conteúdo textual está em tipo de arquivo suportado, com `Content-Type` correto. Arquivo não HTML que não deve ser indexado usa `X-Robots-Tag`; PDF a indexar não está bloqueado | O tipo é decidido pelo header | G-TECH; G-FILES | VALIDADO | todos; docs/PDF | S (HEAD) | baixo | conteúdo em tipo não suportado não é indexado | Núcleo | S1-03, S2-49 |
| SEO-13 | O HTML (headers incluídos, descomprimido) cabe em 2 MB, e conteúdo principal, canonical, meta robots e dados estruturados aparecem antes desse corte. Cada JS/CSS fica abaixo de 2 MB; PDF, abaixo de 64 MB | O Googlebot corta o download em 2 MB. A versão antiga com 15 MB (S1-17) estava DISTORCIDA: 15 MB é o padrão de outros rastreadores | G-2MB; G-BOT | VALIDADO | todos; JS-heavy; HTML inline pesado | S | baixo | "Any bytes that exist after that 2MB threshold are entirely ignored. They aren't fetched, they aren't rendered, and they aren't indexed." | Núcleo | S2-38, S1-17 (corrigido) |
| SEO-14 | Se o robots.txt tem grupo `bingbot`, esse grupo repete as regras padrão desejadas | O Bingbot obedece só ao grupo mais específico | BING-2012 | FONTE ÚNICA (2012, possível defasagem) | sites com grupos por bot | S | baixo | "you are also blocking BingBot altogether as a side effect" | Condicional | S2-12 |

### A.3.2 Renderização e versão móvel

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-15 | Conteúdo principal, links, canonical, meta robots e dados estruturados estão no HTML renderizado (de preferência já no inicial) e não dependem de recurso bloqueado | O Google indexa o HTML renderizado (WRS sem estado, em fila) | G-JS; G-2MB | VALIDADO | JS-heavy, SPA | S+ (bruto × renderizado) | alto | "If the content isn't visible in the rendered HTML, Google won't be able to index it" | Núcleo (se aplicável) | S1-14, S2-39 |
| SEO-16 | Conteúdo principal não depende de interação para carregar (clique, swipe, digitação, scroll ou hover), e o lazy-load usa mecanismo detectável | O Googlebot não interage com a página | G-MFI; G-PAG; G-JS | VALIDADO | JS-heavy; e-commerce | S+ sem interação | médio | "Google won't load content that requires user interactions" (citação corrigida de S1-15) | Núcleo (se aplicável) | S1-15, S2-43 |
| SEO-17 | Arquivos JS/CSS usam nome com fingerprint (hash) | O WRS pode ignorar headers de cache | G-JS | VALIDADO | JS-heavy | S | baixo | "may lead WRS to use outdated JavaScript or CSS resources" | Condicional | S1-19 |
| SEO-18 | O site não depende de dynamic rendering (HTML diferente para bot); usa SSR, estático ou hidratação | Hoje o Google trata o recurso como contorno histórico | G-DYN | VALIDADO | JS-heavy | S (HTML por UA) | médio | "workaround and not a long-term solution" (sem severidade de indexação) | Condicional | S2-42 |
| SEO-19 | Há paridade entre móvel e desktop: mesmo conteúdo, títulos, descrições, alt, meta robots, dados estruturados e status de erro; URL móvel sem fragmento. Viewport e resposta ao UA móvel funcionam | O índice usa só a versão móvel, e o Googlebot Smartphone faz a maior parte do rastreio | G-MFI; G-BOT | VALIDADO | todos (crítico com m-dot ou dynamic serving) | S (UA móvel × desktop) | médio | "you can expect some traffic loss"; "Google may fail to crawl and index your page" (meta robots divergente); "this page will be missing from the index" | Núcleo | S1-20, S2-44, S2-45 |

### A.3.3 Duplicatas e URL canônica

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-20 | As variantes (http/https, www/sem www, barra final, maiúsculas, parâmetros de rastreio) convergem por 301/308 para uma versão; HTTPS com certificado válido | Redirect é o sinal canônico mais forte. Com certificado inválido ou HTTPS→HTTP, o Google prefere HTTP. Duplicatas desperdiçam rastreio, e o Google "generally" mostra no máximo 2 resultados por site | G-CANON; G-301; G-RANK | VALIDADO | todos; e-commerce com filtros | S (variantes da home + amostra) | baixo | URL canônica escolhida pode não ser a desejada; rastreio desperdiçado | Núcleo | S1-09, S2-29, S4-33 |
| SEO-21 | Se usado, o `rel=canonical` é único, fica no `<head>`, tem URL absoluta e autorreferente, sem fragmento, e não aponta para URL com redirect, 404, `noindex` ou bloqueada | Canonical só é aceito no `<head>`. Ele não é obrigatório ("none of them are required") | G-CANON; G-CANON-TS | VALIDADO (formato); "não apontar para redirect/404/noindex" é inferência da regra de sinais consistentes | todos que usam canonical | S (+1 fetch por destino) | médio | "Conflicting or multiple rel="canonical" link tags may lead to unexpected results" (citação corrigida de S1-10) | Condicional | S1-10, S2-28 |
| SEO-22 | Links internos, sitemap e hreflang apontam para a versão canônica, não para a redirecionada ou duplicada | Isso reforça o sinal canônico | G-CANON; G-MOVE | VALIDADO | todos | S (links extraídos) | médio | sinal enfraquecido | Núcleo | S2-30 |
| SEO-23 | `noindex`, robots.txt e a ferramenta de remoção não são usados para "escolher" a URL canônica | Esses métodos podem remover todas as versões | G-CANON | VALIDADO | todos | S parcial (`noindex` + canonical em duplicatas) | baixo | `noindex`: "it will completely block the page" | Núcleo | S2-31 |

### A.3.4 Redirects e remoção

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-24 | Redirects são server-side e do tipo coerente com a intenção (301/308 permanente, 302/303/307 temporário). Sem loops; cadeia ideal de no máximo 3 saltos, menos de 5, e falha acima de 10. O destino é relevante. Evitar meta refresh e redirect por JS | 301/308 são sinal forte, 302/307 fraco. Redirect por JS pode nunca ser visto. O Bing, por fonte secundária, pede 301 por pelo menos 3 meses (FONTE ÚNICA) | G-301; G-MOVE; G-HTTP | VALIDADO | todos | S (seguir até 10 saltos) | baixo | "Redirect error" no Page indexing; redirect por JS: "Google might never see it"; destino irrelevante vira soft 404 | Núcleo | S1-24, S1-50, S2-32 |
| SEO-25 | Depois de mudar URLs ou domínio, os redirects ficam no ar "generally at least 1 year" | O Googlebot precisa revisitar cada URL antiga | G-MOVE | VALIDADO | migrações | N/D (histórico) | n/a | perda de URLs e sinais | Só dono | S2-33 |
| SEO-26 | Conteúdo removido sai de forma permanente (404/410, `noindex` ou autenticação), cobrindo todas as variantes de URL. A ferramenta de remoção é só temporária | O pedido de remoção expira | G-REMOVE | VALIDADO | sites com conteúdo removido | S (status/noindex); D (ferramenta) | baixo | "Requests made in the Removals tool last for about 6 months" | Condicional | S2-50 |

### A.3.5 Links, URLs e descoberta

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-27 | Links internos são `<a href="URL real">` resolvíveis. Nada de `onclick`, `javascript:`, `<span href>` ou fragmento `#` para navegar; rotas de SPA usam a History API | "Generally, Google can only crawl your link if it's an <a> HTML element"; fragmentos não são resolvidos | G-LINKS; G-JS; G-START | VALIDADO | todos; SPA | S (bruto); S+ (SPA) | médio | páginas "may be undiscovered"; "Googlebot can't reliably resolve the URLs" (citação corrigida de S1-13); "URL fragments are not indexable" (mobile) | Núcleo | S1-12, S1-13, S2-13, S2-41 |
| SEO-28 | Toda página que deve ser indexada recebe link interno de pelo menos uma outra página (não há órfãs). Em e-commerce, todos os produtos a indexar são alcançáveis por `<a href>` ou sitemap/feed | Links são o principal caminho de descoberta; o sitemap não garante. A estrutura de links também alimenta os sitelinks | G-LINKS; G-SMO; G-EC-EST | VALIDADO | todos | S (crawl da home + sitemap; órfã = está no sitemap e não tem inlink), com amostra | médio a alto | "Every page you care about should have a link from at least one other page" | Núcleo | S1-12, S2-14, S4-42, S3-31 |
| SEO-29 | O texto âncora existe e é descritivo (não vazio, não "clique aqui", não longo demais); imagem usada como link tem `alt` | A âncora é sinal de relevância; âncora vazia ou genérica é classificada como "Bad" | G-LINKS; G-START | VALIDADO (regra); impacto em ranking não medido | todos | S (vazio/genérico); L (qualidade) | baixo | "Bad"; stuffing na âncora viola spam | Núcleo | S1-33, S2-15 |
| SEO-30 | Links pagos e de UGC usam `sponsored`, `ugc` ou `nofollow`; `nofollow` não é aplicado em massa a links internos importantes | Qualifica links não editoriais | G-LINKS; G-START | VALIDADO | blogs, sites com UGC ou links pagos | S (atributo rel); L (saber se o link é pago) | baixo | "to avoid potential negative consequences in your rankings" | Condicional | S1-33, S2-16 |
| SEO-31 | URLs simples e legíveis: palavras em vez de só IDs, hífen em vez de underscore, minúsculas consistentes, sem ID de sessão, sem fragmento que muda conteúdo, poucos parâmetros, caracteres reservados com percent-encoding | Estrutura complexa gera duplicatas e espaços infinitos; `/APPLE` e `/apple` são URLs distintas | G-URL; G-START | VALIDADO | todos | S (URLs do sitemap/crawl) | baixo | "will likely crawl your site inefficiently"; "may be unable to completely index all the content" | Núcleo | S1-32, S2-17 |
| SEO-32 | Calendários, buscas internas e filtros não geram espaços infinitos de URL alcançáveis por links rastreáveis | Consomem rastreio e geram duplicatas | G-URL; G-FACET | VALIDADO | e-commerce; sites com busca ou calendário | S (amostra de profundidade limitada) | médio | overcrawling; URLs úteis descobertas mais tarde | Condicional | S2-18 |

### A.3.6 Sitemap, notificação e escala

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-33 | Há sitemap XML quando o site tem mais de cerca de 500 páginas, é novo, tem poucos links externos ou muita mídia/notícia. Se existir: é descoberto (linha `Sitemap:` absoluta no robots.txt ou submissão), responde 200, é UTF-8 com URLs absolutas e escapadas, tem até 50 MB descomprimido / 50.000 URLs e usa índice (até 50.000 sitemaps) quando passa disso; os filhos ficam no diretório do índice ou abaixo | Sitemap é dica, não garantia. "Sem aninhamento de índice" foi NÃO ENCONTRADO NA FONTE | G-SMO; G-SMB; BING-SM2023 | VALIDADO (limites; condicionalidade) | sites grandes, novos ou de mídia/notícia; opcional em site pequeno bem linkado | S (HEAD/GET; contagem por amostra) | baixo a médio | "By small, we mean about 500 pages or fewer"; "merely a hint" | Condicional | S1-21, S2-08, S2-22, S2-23 |
| SEO-34 | O sitemap lista só URLs canônicas, 200 e indexáveis (sem redirect, 404, `noindex` ou bloqueio, e uma só versão móvel/desktop) | Sitemap sujo envia sinal canônico conflitante | G-SMB; G-CANON; BING-SM2023 | VALIDADO | sites com sitemap | S (N fetches por amostra de seção) | médio | sinal conflitante | Condicional | S2-24 |
| SEO-35 | `<lastmod>` presente quando conhecido, em formato W3C Datetime válido e coerente com a modificação real (não igual à data de geração do arquivo) | Google e Bing só usam o `lastmod` se ele for confiável | G-SMB; G-LMOD; BING-SM2025 | VALIDADO | sites com sitemap | S (formato; comparação por amostra com `Last-Modified`/data na página) | médio | "Google uses the <lastmod> value if it's consistently and verifiably ... accurate"; "eventually we're not going to believe you anymore" (citação corrigida de S2-25) | Condicional | S2-25 |
| SEO-36 | Se o site usa IndexNow: arquivo de chave `{key}.txt` UTF-8 na raiz, chave de 8 a 128 caracteres, envios por POST de até 10.000 URLs com o mesmo host | O Bing recomenda IndexNow para avisar criação, atualização e remoção. A participação do Google NÃO VERIFICADA (a documentação não o cita) | INDEXNOW; BING-SM2025; BING-AIPERF | VALIDADO (protocolo); eficácia não medida | sites que mudam com frequência; e-commerce; news | S (existência do arquivo; a chave não é enumerável) | baixo | 200 confirma só o recebimento; 403 = chave inválida; 422 = host diferente | Condicional | S1-22, S2-56, S2-57, G1-17 |
| SEO-37 | Sites grandes (10 mil+ URLs com mudança diária, ou 1 milhão+) gerenciam o orçamento de rastreio: duplicatas consolidadas, 404/410 em removidas, sem soft 404 nem cadeias longas, `lastmod` correto e suporte a 304 (`ETag`/`Last-Modified`) | O rastreio é limitado por capacidade e demanda; os limiares "not exact thresholds" | G-BUDGET | VALIDADO (304: FONTE ÚNICA) | sites grandes | S parcial (304, status, cadeias); D (Crawl Stats) | médio | "Discovered - currently not indexed" em volume | Condicional | S1-18, S2-52, S2-53 |

### A.3.7 Internacional

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-38 | Cada idioma tem URL própria (subpasta, subdomínio ou ccTLD; não parâmetro nem cookie). `hreflang` recíproco, com autorreferência, códigos ISO 639-1/3166-1 válidos e URLs absolutas, por qualquer método (HTML, header ou sitemap; usar mais de um é permitido se concordarem: "you can use all three methods at the same time, there's no benefit"; correção de 2026-12-18 na fonte G-HREF); `x-default` opcional. Idioma e localização ficam claros | Anotação não recíproca é ignorada. O idioma é detectado pelo conteúdo. O Bing considera "location, language" | G-HREF; G-MULTI; BING-HOW | VALIDADO | multilíngue; local | S (grafo hreflang, 1 fetch por variante) | médio | "If two pages don't both point to each other, the tags will be ignored" | Condicional | S1-40, S2-46, S3-05 |
| SEO-39 | Não há redirect automático por IP ou `Accept-Language` entre idiomas; links visíveis permitem trocar idioma ou região | O Googlebot não envia `Accept-Language` | G-MULTI | VALIDADO | multilíngue | S (fetch sem e com vários Accept-Language) | baixo | "Google might not find and crawl all your variations" | Condicional | S2-47 |
| SEO-40 | O canonical de cada versão de idioma aponta para ela mesma, não para outro idioma | Versão traduzida não é duplicata "if the main content remains untranslated" | G-HREF; G-CANON | VALIDADO | multilíngue | S | baixo | versões fora do grupo podem ser consolidadas | Condicional | S2-48 |

### A.3.8 Aparência no resultado

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-41 | Toda página indexável tem `<title>` não vazio, único (sem boilerplate repetido), descritivo e conciso, sem rótulo vago ("Home") nem repetição, no idioma do conteúdo, sem data obsoleta, com a marca no início ou fim separada por delimitador | O `<title>` é a primeira fonte do título exibido; quando falha, o Google reescreve | G-TITLE; G-START; BING-2014 | VALIDADO (Google e Bing) | todos | S (vazio, duplicado em amostra, genérico, repetição) + L (descritivo) | baixo a médio | o Google "may build a better title" a partir de H1, âncoras etc. | Núcleo | S1-27, S1-29, S3-01, S3-02, S3-03, S3-05, S3-06 |
| SEO-42 | Há um título principal visível claro (H1 proeminente) coerente com o `<title>` | "No clear main heading" é problema listado | G-TITLE | VALIDADO | todos | S (H1) + L (coerência) | baixo | título substituído por outra fonte | Núcleo | S3-04 |
| SEO-43 | `og:title` e `og:site_name` consistentes com o título desejado | O Bing usa Open Graph como alternativa para o título | BING-2014 | FONTE ÚNICA (2014) | todos (Bing) | S | baixo | o Bing pode usar a URL como título | Condicional | S3-07 |
| SEO-44 | Cada página-chave tem `meta description` própria, que resume a página (home e agregadoras descrevem o site ou a seção). Não se avalia comprimento em caracteres | O Google "may use" a descrição; não há limite de tamanho | G-SNIP; G-START | VALIDADO | todos | S (presença, duplicatas) + L (resume?) | baixo | nenhuma; o snippet é gerado do conteúdo; "There's no limit on how long a meta description can be" | Núcleo | S1-30, S3-09, S3-10 |
| SEO-45 | Para os links "Read more": o conteúdo relevante fica visível (não escondido em abas), não há JS que force rolagem no carregamento e o hash da URL não é removido | Seção adicionada em 2026-04-20 | G-SNIP | VALIDADO | todos; JS-heavy | S+ + L | médio | sem deep link "Read more" | Condicional | S3-12 |
| SEO-46 | A home (raiz do domínio ou subdomínio) tem `WebSite` com `name` e `url`, é rastreável e indexável, e o nome é único, conciso e consistente; variantes duplicadas da home levam o mesmo markup | É a estrutura do nome do site. Subdiretório "Not supported" | G-SITENAME | VALIDADO | todos | S + L (nome) | baixo | o Google escolhe o nome por outras fontes; nada é garantido | Núcleo | S3-13, S3-14, S3-15 |
| SEO-47 | A home tem `<link rel="icon">` quadrado, com pelo menos 8x8 px (recomendado maior que 48x48), em formato suportado, rastreável e em URL estável | Requisitos do favicon | G-FAV | VALIDADO | todos | S (HTML + HEAD + dimensões) | baixo | "A favicon isn't guaranteed to appear" | Núcleo | S3-16, S3-17 |
| SEO-48 | Datas de publicação e atualização estão visíveis e rotuladas, e `datePublished`/`dateModified` batem com elas, com fuso horário e sem data futura. Não há data falsa nem "refresh" artificial | O Google cruza dois sinais de data. Datas falsas são condenadas | G-DATES; G-SD-ARTICLE; QRG 9.4 | VALIDADO | blog/artigo; news; reviews | S (visível × schema) + histórico (Wayback) | baixo | data omitida ou errada; QRG: "Pages with fake dates that trick readers" => Low/Lowest | Condicional | S1-37, S3-18, S3-19, S4-17 |

### A.3.9 Imagens e vídeo

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-49 | Imagens relevantes usam `<img src>` (inclusive dentro de `<picture>`), não só CSS `background-image`. Imagens informativas têm `alt` descritivo, sem stuffing; texto importante não fica só dentro de imagem | "Google doesn't index CSS images"; o alt é "the most important attribute" | G-IMG; G-START | VALIDADO | todos | S (presença) + L (qualidade do alt) | baixo | imagem não indexada; pior compreensão | Núcleo | S1-34, S3-20, S3-21 |
| SEO-50 | `srcset`/`picture` têm fallback `src`; o formato é suportado e a extensão corresponde ao tipo real; o nome do arquivo é descritivo | Alguns rastreadores não suportam `srcset`; o nome do arquivo dá "light clues" | G-IMG | VALIDADO (efeito do nome descrito como fraco) | todos | S | baixo | imagem pode não ser vista | Núcleo | S3-22, S3-23 |
| SEO-51 | Imagem preferida indicada (`og:image`, `primaryImageOfPage` ou `mainEntityOfPage`), em alta resolução, sem logo nem texto e sem proporção extrema; toda URL de imagem nos dados estruturados é rastreável e indexável | Escolha da miniatura | G-IMG; G-SDPOL | VALIDADO | todos | S (presença, HEAD, dimensões) | baixo | "Google cannot display the images" | Núcleo | S3-25 |
| SEO-52 | Imagens relevantes e difíceis de descobrir estão em sitemap; imagens em CDN são acessíveis; `ImageObject` com `contentUrl` e um entre `creator`, `creditText`, `copyrightNotice` ou `license` quando se quer o selo "Licensable" | Ajuda na descoberta e no selo de licença | G-IMG; G-SD-IMGLIC | VALIDADO | e-commerce; portfólio; fotografia; mídia | S (JSON-LD; IPTC exige baixar a imagem) | médio | descoberta menor; sem selo | Condicional | S3-24, S3-26 |
| SEO-53 | Vídeo: página dedicada ao vídeo (watch page), indexada, com o vídeo como conteúdo principal e visível no HTML renderizado (não carregado só por clique). Miniatura acessível, de pelo menos 60x30 px, na mesma URL em todos os metadados. `VideoObject` com `name`, `thumbnailUrl` e `uploadDate` | Requisitos de indexação de vídeo | G-VIDEO; G-SD-VIDEO | VALIDADO | páginas com vídeo | S+ + L | médio | "To be eligible to appear in video features, a video must have a valid thumbnail image" (severidade corrigida de S3-28: inelegibilidade, não "não indexado") | Núcleo (se aplicável) | S3-27, S3-28, S3-29 |

### A.3.10 Dados estruturados

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-54 | Se há markup: formato suportado (JSON-LD recomendado, microdata ou RDFa) com vocabulário schema.org; descreve só conteúdo visível e verdadeiro; marca todos os itens visíveis (por exemplo, todas as avaliações) com o tipo mais específico; fica na página que descreve; a página não está bloqueada; duplicatas levam o mesmo markup. Metadados gerados por IA passam pela mesma revisão | Diretrizes gerais. Bing: "putting spam data in the markup can hamper your presence" | G-SDPOL; G-SDINTRO; BING-JSONLD | VALIDADO (Google e Bing) | sites com dados estruturados | S (parse; markup × texto) + L | médio | "a page loses eligibility" (ação manual); segundo o Google, isso não afeta o ranking web | Núcleo (se aplicável) | S1-35, S3-37, S3-38, S3-40, S3-41, S4-19, S4-20 |
| SEO-55 | Cada tipo usado tem as propriedades obrigatórias (tabela A.3.10.1) | "Items that are missing required properties are not eligible for rich results." | G-SDPOL; páginas por tipo | VALIDADO | conforme o tipo | S | baixo | inelegível ao rich result. Exibição nunca é garantida | Núcleo (se aplicável) | S3-39, S3-43 a S3-53, S4-43 |
| SEO-56 | Avaliações marcadas são de usuários reais, visíveis e não agregadas de outros sites. Não há estrelas autoproduzidas (inclusive por widget de terceiros) em `LocalBusiness`/`Organization`, nem avaliação falsa ou incentivada sem aviso | Regras do review snippet (mudança sobre incentivo em jul/2026) | G-SD-REVIEW | VALIDADO | e-commerce; local; software | S + L | baixo | inelegível para estrelas; "Google may take manual action" | Núcleo (se aplicável) | S3-48 |

#### A.3.10.1 Propriedades obrigatórias por tipo (SEO-55)

| tipo | obrigatórias | notas |
|---|---|---|
| `Article` / `NewsArticle` / `BlogPosting` | nenhuma | recomendadas: `author` (`name` só com o nome, `url` ou `sameAs`), `datePublished`, `dateModified` (ISO 8601 com fuso), `headline`, `image` (≥50K pixels; 16x9, 4x3, 1x1) |
| `Organization` | nenhuma | logo, `sameAs`, `contactPoint`, políticas de comerciante etc. |
| `WebSite` (nome do site) | `name`, `url` | só na home (SEO-46) |
| `BreadcrumbList` | ≥2 `ListItem` com `position`, `name`, `item` (opcional no último) | o recurso é só desktop desde 2025-01 |
| `LocalBusiness` | `name`, `address` | subtipo mais específico; `geo`, horários, telefone recomendados |
| Product snippet | `name` + um entre `review`, `aggregateRating`, `offers` | Offer: `price`; usar `Offer`, não `AggregateOffer`, para queda de preço |
| Merchant listing | `name`, `image`, `offers` (`price` > 0, `priceCurrency`) | `EnergyConsumptionDetails` → `Certification` (2025-04); `hasAdultConsideration` (2026-05) |
| `Review` / `AggregateRating` | Review: `author`, `itemReviewed`, `reviewRating.ratingValue`; Aggregate: `itemReviewed`, `ratingValue`, `ratingCount` ou `reviewCount` | ver SEO-56 |
| `Event` | `name`, `startDate`, `location` (Place com `address`, `name`) | só eventos físicos e públicos; propriedades de evento online removidas (2025-06) |
| `ProfilePage` | `mainEntity` (Person/Organization), `name` | página focada numa pessoa/organização do site; imagem nunca placeholder |
| `DiscussionForumPosting` | `author` + `author.name`, `datePublished`, um entre `text`/`image`/`video` | só UGC |
| `SoftwareApplication` | `name`, `offers.price`, `aggregateRating` ou `review` | `VideoGame` sozinho não gera rich result |
| `VideoObject` | `name`, `thumbnailUrl`, `uploadDate` | `creator` acrescentado em set/2026 |
| `Dataset` | `name`, `description` (50 a 5000 caracteres) | usado só no Dataset Search, não no Google Search (2025-11) |
| `ImageObject` (licença) | `contentUrl` + um entre `creator`/`creditText`/`copyrightNotice`/`license` | selo "Licensable" exige `license` |

### A.3.11 Experiência de página

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-57 | Core Web Vitals no p75 de campo, separados por móvel e desktop: LCP ≤ 2,5 s, INP ≤ 200 ms, CLS ≤ 0,1 (ruins: > 4,0 s; > 500 ms; > 0,25) | Os CWV são o único aspecto de experiência usado diretamente | G-CWV; G-PX; WEBDEV | VALIDADO (limiares). Data exata da troca de FID por INP: NÃO VERIFICADO (web.dev diz só "2024") | todos | S (CrUX API, quando há dados de campo); laboratório só aproxima e não mede INP de campo; D (Search Console) | médio | "used by our ranking systems", mas "Google Search always seeks to show the most relevant content, even if the page experience is sub-par" | Núcleo | S1-38, S3-33, S3-34, S3-35 |
| SEO-58 | Anúncios, pop-ups e interstícios não dominam nem atrapalham o acesso ao conteúdo principal. HTTPS e versão móvel são avaliados como qualidade e confiança, não como fator direto | "Don't let ads harm your mobile page ranking"; QRG 5.3; "other page experience aspects don't directly help your website rank higher" | G-MFI; G-START; QRG 5.3; G-PX | VALIDADO | sites com anúncios ou modais | S+ (modal no carregamento) + L | médio | anúncios intrusivos afetam o ranking móvel; Low (QRG) | Condicional | S1-36, S3-36, S4-15 |

### A.3.12 Qualidade do conteúdo

Todos usam L. O que o LLM consegue e não consegue julgar está na coluna "detecção" e em A.6.

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-59 | A página tem substância mínima para ser indexada: não é fina, duplicada nem gerada automaticamente sem valor | Baixa qualidade é causa listada de não indexação | G-HSW; G-PIR | VALIDADO (Google); Bing só por fonte secundária | todos | L; confirmação D ("Crawled - currently not indexed") | médio | "The quality of the content on page is low" (causa de não indexação) | Núcleo | S1-08, S2-54 |
| SEO-60 | O propósito da página é identificável e serve a pessoas (informar, vender, mostrar habilidade); a página não existe principalmente para atrair buscas | QRG: "how well a page achieves its purpose"; HC: Who/How/Why | G-HC; QRG 2.2 | VALIDADO | todos | L (propósito aparente; não a intenção real) | baixo | "warning sign"; Lowest se o propósito é enganar | Núcleo | S1-25, S4-01, S4-08 |
| SEO-61 | O conteúdo traz informação, pesquisa, análise, dado ou ponto de vista próprio ("non-commodity"), e não só reformula o que já existe | "Does the content provide original information, reporting, research, or analysis?"; há um sistema de "original content" | G-HC; QRG 3.2; G-RANK | VALIDADO | todos | L + S parcial (frases exatas no buscador, QRG 4.6.7). Não prova originalidade global sem busca | médio | "may rank lower"; Low/Lowest (QRG) | Núcleo | S1-25, S4-02, S4-31, S4-36 |
| SEO-62 | Oferece valor substancial frente a outras páginas sobre o tema (satisfaz, não só responde) | "substantial value when compared to other pages in search results" | G-HC | VALIDADO | todos | L; a comparação real exige buscar o SERP | alto | reavaliar (nenhuma outra declarada) | Núcleo | S4-03 |
| SEO-63 | Há experiência de primeira mão visível (fotos e vídeos próprios, detalhes que só quem usou conhece) quando o tema pede | E-E-A-T: Experience | G-HC; QRG 3.4 | VALIDADO | blog; reviews; e-commerce; docs; portfólio | L (indícios; não verifica se a vivência é real) | médio | Low (QRG 5.1) | Condicional | S4-04 |
| SEO-64 | Bem produzido: sem erros factuais fáceis de verificar, sem aparência de pressa, ortografia revisada, leitura fácil e organizada | "sloppy or hastily produced"; "easily-verified factual errors" | G-HC; G-START | VALIDADO | todos | L (não checa fatos de nicho; pode errar com confiança) | médio | Low (QRG) | Núcleo | S1-27, S4-09 |
| SEO-65 | É evidente quem criou o conteúdo (byline) e quem responde pelo site. Alias de longa data ou anonimato justificado são aceitos | "Is it self-evident to your visitors who authored your content?" | G-HC; QRG 2.5.2, 5.5; G-SD-ARTICLE | VALIDADO | todos | S (byline, `author` no JSON-LD, link para bio) + L (bio substantiva). Não valida se a pessoa é real | baixo | Low; Lowest em YMYL sem informação alguma | Núcleo | S1-26, S3-43, S4-05 |
| SEO-66 | Escrito ou revisado por quem conhece o tema: fontes citadas, evidência de expertise e, em YMYL, concordância com o consenso de especialistas | Perguntas de expertise do HC; Accuracy no QRG | G-HC; QRG 3.2, 4.5.2 | VALIDADO | todos (peso máximo em YMYL) | L (viés de fluência; não checa credenciais) | médio a alto | YMYL inexperiente => Lowest; "even more weight" a E-E-A-T em YMYL | Núcleo | S1-26, S4-10 |
| SEO-67 | A confiança combina com o tipo de página: loja com pagamento seguro e atendimento, review honesto, YMYL preciso, sem conflito de interesse oculto | "Trust is the most important member of the E-E-A-T family"; Bing avalia "quality and credibility" | QRG 3.4; G-HC; BING-HOW | VALIDADO (Google e Bing) | todos | S (HTTPS, políticas visíveis) + L (conflito de interesse, tom promocional) | médio | "untrustworthy => low E-E-A-T" | Núcleo | S4-12, S4-57 |
| SEO-68 | Páginas "Sobre" e de contato existem, proporcionais ao risco: extensas em sites com dados sensíveis, pagamento ou senha; em site pessoal não YMYL, um e-mail ou link social basta | "Any site that handles personal, private or sensitive data must provide extensive contact information"; "an email address or social media link alone may be sufficient" | QRG 2.5.2, 4.5.1, 5.5 | FONTE ÚNICA (QRG) | todos; mais forte em e-commerce, SaaS e YMYL | S (links) + L (suficiência) | baixo | Low (insuficiente) a Lowest (ausente em YMYL) | Condicional | S4-06, S4-44, S4-52 |
| SEO-69 | A reputação externa do site ou autor no tema (reviews independentes, imprensa, referências) é positiva ou neutra. A ausência de reputação não conta contra | "reputation research is required for all PQ rating tasks"; o Bing usa reputação por links | QRG 3.3; BING-HOW | VALIDADO (QRG e Bing) | todos | L + buscas externas | alto | Lowest se "extremely negative"; sem dados = neutro | Núcleo | S4-13, S4-54 |
| SEO-70 | O conteúdo principal é fácil de achar, com o mais útil em destaque e sem enchimento ("filler") proeminente | QRG 5.2.2; uma página "cluttered" esconde a informação | QRG 5.2.2; G-AIB | VALIDADO | todos | L (sobre texto/DOM; screenshot opcional) | médio | Low | Núcleo | S4-14 |
| SEO-71 | Sem afirmações exageradas ou enganosas; título e descrição correspondem ao corpo | QRG 5.2.3 e 4.5.3 | QRG; NEWS-POL | VALIDADO | todos | L | médio | Low a Lowest | Núcleo | S4-16 |
| SEO-72 | Conteúdo cujo propósito exige atualidade foi atualizado ou está marcado como histórico | Sistema de freshness (Google); "Generally, Bing prefers fresh content"; "Updating a page often does not make a page High Quality" | G-RANK; BING-HOW; QRG 9.4 | VALIDADO (Google e Bing) | blog; docs; e-commerce (preço/estoque); local (horário); news | S (datas) + L (o tema pede atualidade?) | médio | "may rank lower" por consulta; Low/Lowest se a informação velha pode causar dano | Condicional | S1-37, S4-18, S4-30 |
| SEO-73 | O uso de automação ou IA tem revisão humana e valor agregado, e é divulgado quando o leitor esperaria saber. Title, description, alt e dados estruturados gerados por IA são exatos | "large amounts of text without manual oversight or curation represents little to no effort"; "Is the use of automation, including AI-generation, self-evident to visitors" | G-HC; G-IAG | VALIDADO | todos | S (texto de divulgação) + L. Não detecta se houve IA | baixo | sem consequência declarada para a divulgação; a escala sem valor cai em SEO-78 | Núcleo | S1-28, S4-07, S4-19 |
| SEO-74 | Os termos que as pessoas buscariam e a intenção da consulta-alvo aparecem no título, no heading principal, no alt e nas âncoras | Search Essentials (Google); "how closely the content on the landing page matches a user's intent" (Bing) | G-ESS; BING-HOW | VALIDADO (Google e Bing, independentes) | todos | L (exige lista de consultas-alvo) | médio | nenhuma declarada | Núcleo | S1-31, S1-39 |

### A.3.13 Spam (condições de falha)

Consequência geral confirmada (`verificacao_seo` §2): "Sites that violate our policies may rank lower in results or not appear in results at all." As definições individuais não foram reverificadas uma a uma.

| id | critério (falha se presente) | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|
| SEO-75 | Cloaking (conteúdo diferente para bot e usuário) ou texto/links ocultos só para buscadores (inclui instruções ocultas dirigidas a modelos). Abas, acordeões e texto para leitor de tela são aceitos | G-SPAM; QRG 4.5.4 | VALIDADO (Google; Bing por fonte secundária) | todos | S+ (UA de bot × navegador; CSS de ocultação) | médio | queda ou remoção; ação manual | Núcleo | S1-42, S1-43, S4-27 |
| SEO-76 | Keyword stuffing: listas artificiais de cidades ou números, repetição, texto sem sentido cheio de palavras-chave | G-SPAM; G-START | VALIDADO | todos | S (repetição anormal) + L | baixo | queda ou remoção | Núcleo | S1-44, S4-28 |
| SEO-77 | Link spam: links pagos sem qualificação, trocas excessivas, links de rodapé distribuídos | G-SPAM | VALIDADO | todos | S parcial (links externos sem `rel`) | médio | queda ou remoção | Núcleo | S1-45 |
| SEO-78 | Scaled content abuse: muitas páginas geradas sobretudo para manipular o ranking (por IA ou não), inclusive páginas por variação de consulta ou fan-out | G-SPAM; QRG 4.6.5; G-AIOPT | VALIDADO | todos; mais em blog, e-commerce, local e páginas programáticas | S (similaridade de template numa amostra do sitemap) + L sobre a amostra; não prova origem nem intenção | alto | queda, remoção, ação manual; Lowest | Núcleo | S1-46, S4-21, G1-09 |
| SEO-79 | Scraping: conteúdo copiado, parafraseado ou costurado de outros sites sem valor agregado | G-SPAM; QRG 4.6.6 | VALIDADO | todos | S/L (frases exatas no buscador) | médio a alto | Lowest/Low; queda | Núcleo | S1-47, S4-22 |
| SEO-80 | Afiliado fino: reusa descrição ou review do comerciante sem teste, comparação ou valor próprio | G-SPAM; QRG 5.2.1 | VALIDADO | afiliados; e-commerce; blog de reviews | L | médio | queda ou remoção | Núcleo (se aplicável) | S1-48, S4-23 |
| SEO-81 | Doorway: páginas quase iguais por cidade ou consulta que levam ao mesmo destino | G-SPAM | VALIDADO (política da plataforma) | local; e-commerce; SaaS ("alternativa a X") | S (clusters de URLs similares) + L | médio a alto | queda ou remoção | Núcleo (se aplicável) | S1-49, S4-26, S4-47 |
| SEO-82 | Sneaky redirect: redireciona de forma diferente por UA ou dispositivo para enganar | G-SPAM | VALIDADO | todos | S (cadeias por UA móvel/bot) | médio | queda ou remoção | Núcleo | S1-50 |
| SEO-83 | Malware, software indesejado, back button hijacking, phishing ou conteúdo injetado por invasão | G-SPAM | VALIDADO | todos | S limitado (scripts suspeitos) | alto | queda, remoção; Bing: "demoted or delisted" (secundário) | Núcleo | S1-51, S1-52 |
| SEO-84 | Funcionalidade enganosa ou golpe: finge oferecer ferramenta ou serviço, ou imita negócio oficial | G-SPAM | VALIDADO | todos | L | médio | queda ou remoção | Núcleo | S1-53, S1-57 |
| SEO-85 | Site reputation abuse: conteúdo de terceiros hospedado para aproveitar os sinais do host. Exceções: syndication de notícias, UGC, colunas editoriais, afiliados integrados | G-SPAM; QRG 4.6.4 | VALIDADO | news; blogs grandes; seções de parceiros | L (seção fora do tema) | médio | fora do EEE: ação manual; no EEE: tratado à parte | Núcleo (se aplicável) | S1-54, S4-24 |
| SEO-86 | Domínio expirado reaproveitado para conteúdo sem relação com o histórico | G-SPAM; QRG 4.6.3 | VALIDADO | todos | histórico externo (Wayback/WHOIS) | médio | queda; Lowest | Núcleo | S1-55, S4-25 |
| SEO-87 | Spam de usuários (comentários, fóruns) sem controle; links de UGC sem `ugc`/`nofollow` | G-SPAM; G-START | VALIDADO | sites com UGC | S + L | médio | queda ou remoção | Núcleo (se aplicável) | S1-56 |
| SEO-88 | Contornar políticas (mover violações para outro site ou subdomínio), volume de remoções legais, tráfego automatizado contra o Google | G-SPAM | VALIDADO | todos | N/D | n/a | inelegibilidade a recursos; demoção do restante do site | Só dono | S1-58, S1-59, S1-60 |

### A.3.14 Específicos por tipo

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| SEO-89 | Combinação de filtro vazia ou inválida e página de paginação inexistente respondem 404 (não 200 "sem resultados" nem redirect genérico) | Evita soft 404 e rastreio desperdiçado | G-FACET; G-BUDGET | VALIDADO | e-commerce | S (URLs forjadas) | baixo | "Return an HTTP 404 status code when a filter combination doesn't return results" | Condicional | S2-19 |
| SEO-90 | Facetas que não devem aparecer na busca são bloqueadas por robots.txt (mais eficaz que canonical/`nofollow`); separador padrão `&` | Controle de rastreio | G-FACET | VALIDADO | e-commerce | S | baixo | superrastreio | Condicional | S2-20 |
| SEO-91 | Paginação e variantes: cada página paginada tem URL única, `<a href>` e canonical próprio (não para a página 1); "carregar mais"/scroll infinito têm links rastreáveis; variantes de produto têm URL própria e o canonical omite parâmetros opcionais | O Googlebot não clica; `rel=next/prev` não é mais usado pelo Google | G-PAG; G-EC-URL | VALIDADO | e-commerce; blog com arquivo | S | baixo a médio | conteúdo atrás de botão "may not be found" | Condicional | S2-21, S4-41 |
| SEO-92 | Páginas de produto e categoria têm conteúdo útil próprio; categorias vazias recebem `noindex` ou 404 | "Avoid linking to, or indexing, pages without useful content" | G-EC-URL; QRG 5.2.1 | VALIDADO (vazias); unicidade da descrição não tratada pelo Google | e-commerce | S (vazio, duplicado) + L | médio | nenhuma declarada; Low (QRG) | Condicional | S4-39 |
| SEO-93 | Reviews de produto mostram uso próprio (fotos, medições), comparação, prós e contras e links para vendedores; qualidade acima de tamanho | Sistema de reviews; 15 práticas recomendadas pelo Google | G-EC-REV; G-RANK | VALIDADO (G-EC-REV não reverificado) | e-commerce; blog de reviews | L (presença dos elementos; não verifica se o teste ocorreu) | médio | rebaixamento pelo sistema de reviews | Condicional | S4-32, S4-40 |
| SEO-94 | Site local: NAP (nome, endereço, telefone) visível e igual ao `LocalBusiness` (subtipo mais específico; horários no formato esperado) | O markup deve refletir a página | G-SD-LOCAL | VALIDADO (markup); consistência entre diretórios: NÃO VERIFICADO | negócio local | S | baixo | inelegível ao rich result | Núcleo (se aplicável) | S3-45, S4-46 |
| SEO-95 | News: datas e bylines claras; informação sobre autores, publicação, publisher, empresa e contato; `author.url` para página que identifique o autor | Transparência exigida pelas políticas do News | NEWS-POL; NEWS-ART; G-SD-ARTICLE | VALIDADO na nota; reverificação: fonte inacessível (404) | news | S | baixo | removido das superfícies do News; inelegibilidade em casos repetidos; ação manual | Núcleo (se aplicável) | S4-48 |
| SEO-96 | News: anúncios não excedem o conteúdo; patrocínio divulgado; opinião rotulada; título coerente com o `<title>`, sem data no título, com H1 e imagem principal marcada. Os limites numéricos de título valem só para o News | Políticas e boas práticas do News; QRG 7.4 | NEWS-POL; NEWS-ART; QRG | FONTE ÚNICA (não reverificado) | news | S + L | baixo a médio | remoção do News (anúncios/patrocínio) | Condicional | S4-49, S4-50, S4-51 |
| SEO-97 | Portfólio: demonstra talento ou habilidade com evidência (projetos reais com detalhe, resultados, trabalho próprio) em vez de afirmações vagas | Propósito "demonstrate a personal talent or skill" | QRG 2.2, 3.2 | FONTE ÚNICA | portfólio/pessoal | L (não valida autoria nem qualidade técnica) | médio | n/a | Condicional | S4-53 |
| SEO-98 | Docs: exatidão, atualidade (versões), exemplos reais e passos completos ao propósito "ajudar a fazer uma tarefa" | Não há guia oficial para docs; o critério é inferido dos gerais (SEO-61, 63, 64, 72) | QRG 2.2, 3.2, 9.4; G-START | NÃO VERIFICADO (inferência) | docs; SaaS | L + S (versões, datas, links quebrados); não executa os exemplos | médio | nenhuma declarada | Condicional | S4-55 |
| SEO-99 | SaaS: páginas "X vs Y" e "alternativas" têm valor real, viés declarado e não são produzidas em escala vazia | Spam (escala/doorway) e conflito de interesse | QRG 3.4; G-SPAM | VALIDADO como princípio; aplicação a SaaS é inferência | SaaS | L | médio | Low; rebaixamento | Condicional | S4-56 |

### A.3.15 Só com ferramenta do dono

| id | critério | fontes | status | detecção | tier | origem |
|---|---|---|---|---|---|---|
| SEO-100 | Estado real de indexação consultado: Page indexing e URL Inspection ("Crawled/Discovered - currently not indexed", canonical escolhido pelo Google, "Indexed, though blocked by robots.txt"); ações manuais; equivalentes no Bing Webmaster Tools | G-PIR; G-RECRAWL | VALIDADO | D | Só dono | S1-07, S2-55 |
| SEO-101 | Logs do servidor com Googlebot autenticado (DNS reverso e direto, ou faixas JSON oficiais) antes de concluir que ele foi bloqueado ou liberado; recorrência de 5xx/429 e Crawl Stats | G-VERIFY; G-RATE | VALIDADO | D | Só dono | S2-51 |
| SEO-102 | Perfil da Empresa completo e exato (endereço, horário, categoria, atributos). O ranking local usa relevância, distância e proeminência; distância não é controlável | G-LOCAL-GBP | FONTE ÚNICA (não reverificado) | D | Só dono | S4-45 |
| SEO-103 | Engajamento (cliques, tempo, retorno, reformulação) e tempo de carga declarados pelo Bing como fatores | BING-HOW | FONTE ÚNICA (Bing sobre si) | D/N | Só dono | S1-41, S4-59 |

Também são Só dono: SEO-25 e SEO-88.

### A.3.16 Sem respaldo: não pontuar

| id | recomendação popular | por que não é pontuada | origem |
|---|---|---|---|
| SEO-104 | Meta keywords | O SEO Starter Guide diz que não é fator de ranking | S1 §4 |
| SEO-105 | Contagem mínima de palavras ou tamanho ideal | "word count" não aparece no QRG; o QRG fala em qualidade em "all lengths"; EC-REV: "not the length" | S1 §4, S4 §6 |
| SEO-106 | Comprimento ideal de `<title>` ou de meta description em caracteres (60, 155, 160) | "There's no limit on how long a meta description can be"; o título só precisa ser "descriptive and concise" | S3 §4 |
| SEO-107 | Densidade de palavra-chave como meta | Nenhuma fonte dá percentual; só o stuffing é condenado | S1 §4, S4 §6 |
| SEO-108 | Número ou ordem ideal de headings; número ideal de links por página | O Starter Guide nega; "There's no magical ideal number of links". O "few thousand" do Bing é fonte secundária de 2020 | S1 §4, S1-63, S2 §4 |
| SEO-109 | Preencher `<priority>`/`<changefreq>`; ping de sitemap | Google e Bing ignoram; o endpoint de ping foi desativado (2023, devolve 404) | S2-26, S2-27 |
| SEO-110 | Sitemap obrigatório em qualquer site, ou sitemap como garantia de indexação | "merely a hint"; site pequeno e bem linkado pode dispensar (SEO-33 cobre o caso condicional) | S1-21, S2 §4 |
| SEO-111 | `rel=next/prev` para o Google | O Google não usa mais (outros buscadores podem usar) | S2-21 |
| SEO-112 | Pedir recrawl várias vezes | "multiple times for the same URL won't get it crawled any faster" | S2-55 |
| SEO-113 | Canonical obrigatório em toda página | "none of them are required" | S2 §4 |
| SEO-114 | `lang`/hreflang usados para detectar o idioma; meta tags geográficas | O Google detecta pelo conteúdo; "Google ignores locational meta tags" | S2 §4 |
| SEO-115 | Orçamento de rastreio em site pequeno | O guia vale para 10 mil+/1 milhão+ URLs | S2-52 |
| SEO-116 | "Score E-E-A-T"; bio de autor obrigatória | "E-E-A-T itself isn't a specific ranking factor"; alias e anonimato justificado são aceitos | S1-26, S4 §6 |
| SEO-117 | HTTPS, mobile-friendly ou ausência de interstícios como fator direto de ranking | "don't directly help your website rank higher". Continuam avaliados como qualidade e confiança (SEO-20, SEO-58, SEO-67) | S1 §4, S3-36 |
| SEO-118 | Dados estruturados melhoram o ranking; perseguir "nota perfeita" de CWV | As páginas falam só em elegibilidade e CTR (estudos de caso do próprio Google, sem método); "may not be the best use of your time" | S3 §4 |
| SEO-119 | Marcar FAQ, HowTo, sitelinks search box, data-vocabulary.org, Critic Review, Practice problem, Special Announcement e outros recursos removidos para obter rich result | FAQ saiu em 2026-05-07; HowTo em 2023-09-13; sitelinks search box em 2024-11-21; data-vocabulary em 2021-01-29. As datas anteriores a 2023 não foram reverificadas | S3 §3 |
| SEO-120 | Detector de IA ou "origem IA" como critério | Nenhuma fonte oficial recomenda; vale a qualidade, não a origem | S4 §6 |
| SEO-121 | Backlinks ou "domain authority" como métrica de qualidade | Nenhuma fonte define métrica; fora do escopo das notas | S4 §6 |
| SEO-122 | Domínio com a palavra-chave exata (EMD) | "we don't give too much credit" | S4-34 |
| SEO-123 | Consistência de NAP entre diretórios externos | Não é regra documentada (NÃO VERIFICADO) | S4-46 |
| SEO-124 | Quebrar o conteúdo em blocos ou passagens curtas | Tensão sem contradição: o passage ranking avalia seções, e o guia diz "no requirement to break your content into tiny" pieces. A organização natural basta (inferência da nota) | S4-35, S4-37 |
| SEO-125 | Bing: texto escrito para disparar IA ou prompt injection como critério próprio | Só relato secundário; a página primária não carregou (NÃO VERIFICADO). O texto oculto já é coberto por SEO-75 | S1-62, S4-29, S4-58 |
| SEO-126 | Bing: rebaixamento por conteúdo ofensivo ou difamatório | Só relato secundário de 2020 | S1-61 |

### A.3.17 Contagem (Parte A)

| tier | n | ids |
|---|---|---|
| Núcleo | 52 | 01–07, 09–13, 19, 20, 22–24, 27–29, 31, 41, 42, 44, 46, 47, 49–51, 57, 59–62, 64–67, 69–71, 73–79, 82–84, 86 |
| Núcleo (se aplicável) | 13 | 08, 15, 16, 53–56, 80, 81, 85, 87, 94, 95 |
| Condicional | 32 | 14, 17, 18, 21, 26, 30, 32–40, 43, 45, 48, 52, 58, 63, 68, 72, 89–93, 96–99 |
| Só dono | 6 | 25, 88, 100–103 |
| Sem respaldo | 23 | 104–126 |
| **Total** | **126** | |

## A.4 Por tipo de site (Parte A)

Os critérios Núcleo valem para todos os tipos. Abaixo ficam só os específicos de cada tipo. "(inf.)" marca aplicação inferida, não documentada para o tipo.

| tipo | específicos | observações |
|---|---|---|
| Blog/artigo | SEO-30, 48, 53, 63, 72, 87, 91 (arquivo paginado); SEO-55 `Article`/`BlogPosting` | As notas não acharam regra de tamanho (SEO-105) |
| E-commerce | SEO-16, 32, 52, 56, 68, 80, 89–93; SEO-55 Product/Merchant/Review; SEO-36 | Sem regra oficial sobre descrição única de produto. Carrinho e preço real não são verificáveis por L |
| Negócio local | SEO-38 (localização), 56 (estrelas autoproduzidas), 81 (páginas por cidade), 94; SEO-55 `LocalBusiness`; SEO-102 (dono) | Pouca presença online não é negativa (QRG 3.3.5). NAP entre diretórios = SEO-123 |
| Docs | SEO-12 (PDF), 63, 72, 98 (inf.) | O Google diz que não tem guia para docs |
| Portfólio/pessoal | SEO-63, 68 (e-mail/social basta), 97; SEO-55 `ProfilePage` | Reputação ausente é neutra; rigor de confiança baixo fora de YMYL |
| News | SEO-33 (sitemap de notícias), 36, 48, 72, 85, 95, 96 | As políticas do News não foram reverificadas (404) |
| SaaS | SEO-68 (sites com senha ou pagamento), 72, 81 (inf.: "alternativa a X"), 98 (inf.), 99 (aplicação inf.); SEO-55 `SoftwareApplication` | Sem guia oficial; tudo vem de princípios gerais e do QRG |

## A.5 Medição (Parte A)

O que só se mede com dados do dono, ou com amostragem cuidadosa, segundo as notas:

| o quê | como | origem |
|---|---|---|
| Presença real no índice, canonical escolhido pelo Google, motivos de exclusão | Search Console: Page indexing e URL Inspection; Bing Webmaster Tools. O recrawl leva "from a few days to a few weeks"; pedir de novo não acelera | S2-55, S1-07 |
| Recorrência de 5xx/429, bloqueio real por WAF | Logs com Googlebot autenticado (DNS reverso e direto, ou faixas JSON); Crawl Stats. O teste com UA falso não prova nada | S2-35, S2-36, S2-51 |
| Core Web Vitals | Campo, p75, separado por móvel e desktop (CrUX, Search Console). O laboratório (Lighthouse) só aproxima e não mede INP de campo | S3-33 a S3-35 |
| Ações manuais e notificações de site reputation abuse | Search Console | S3-38, S4-24 |
| Remoções temporárias | Ferramenta de remoção (cerca de 6 meses) | S2-50 |
| Perfil da Empresa, proeminência local | Acesso ao perfil; Maps/SERP só como indício externo | S4-45 |
| Engajamento (Bing) | Não exposto externamente | S4-59 |
| Histórico (datas reais, domínio expirado, migrações) | Wayback/WHOIS como aproximação; histórico real é do dono | S4-17, S4-25, S2-33 |
| Escala (órfãs, sitemap, conteúdo em escala, espaços infinitos) | Amostra por seção do sitemap e crawl com profundidade limitada. O QRG julga escala "after looking at several pages" | S2-14, S2-18, S2-24, S4-21 |

## A.6 Limites da evidência (Parte A)

- **Bing:** as Webmaster Guidelines e a ajuda do BWT não carregaram (renderização por JS com token CSRF). Tudo o que vem delas é secundário ou NÃO VERIFICADO: S1-08 (lado Bing), S1-22, S1-61 a S1-63, S2-58, S3-11 (Bing), S4-29, S4-58. A única fonte oficial do Bing sobre ranking é "How Bing delivers search results" (BING-HOW); os posts de 2012 e 2014 podem estar defasados.
- **Google News:** as páginas de políticas e boas práticas devolveram 404 na verificação, então SEO-95 e SEO-96 não foram reverificados.
- **Não reverificados por tempo:** Perfil da Empresa, páginas de e-commerce (EC-REV, EC-URL), definição individual de cada política de spam (só a consequência geral e o tratamento no EEE foram confirmados), propriedades de Recipe, JobPosting, Course e outros tipos não lidos, e o final da página `merchant-listing` e do changelog.
- **Correções aplicadas:** limite do Googlebot de 2 MB, não 15 MB (S1-17); citações de S1-10, S1-13, S1-15 e S2-25; severidade da miniatura de vídeo (inelegibilidade); "sem aninhamento de sitemap" NÃO ENCONTRADO; data de 12/mar/2024 do INP NÃO ENCONTRADA; "generally" no limite de 2 resultados por site.
- **Só declaração da plataforma:** nenhum critério SEO tem estudo independente medindo o efeito (impacto de `lastmod`, taxa real de renderização de JS, cadeias de redirect, IndexNow, CTR de rich results, CWV no ranking). As severidades são o que as plataformas dizem, não impacto medido.
- **Julgamento por LLM:** o único estudo encontrado (Thomas et al., arXiv 2309.10621) valida LLM para rotular **relevância**, com sensibilidade ao prompt. Não há estudo que valide LLM contra avaliadores humanos em qualidade ou E-E-A-T (busca feita, sem resultado). Riscos: viés de fluência, confiança excessiva ao "checar" fatos e impossibilidade de distinguir texto de IA de texto humano. Por isso SEO-59 a SEO-74 são indicadores com evidência citada, não notas.
- **Datas:** a maioria das páginas do Google não trouxe "última atualização" no fetch. Mudanças só são confiáveis quando há post ou changelog datado.
- **Inconsistência na fonte:** a documentação do IndexNow chama a chave de "hexadecimal" e também permite letras, dígitos e hífen.
- **Tipos sem documentação oficial:** docs, SaaS e portfólio só têm critérios inferidos do QRG e dos critérios gerais.

---

# PARTE B: GEO

Escopo: respostas geradas por IA que usam a web (Google AI Overviews e AI Mode, Bing/Copilot, ChatGPT search, Claude, Perplexity, Apple, Meta, Amazon). A Parte B não repete critérios de acesso e indexabilidade: a tabela B.2 lista os ids SEO que funcionam como portão, que devem rodar junto quando só o GEO for pedido.

## B.1 Princípios

| # | princípio | fontes mais fortes |
|---|---|---|
| G-P1 | Ser recuperado é pré-condição para ser citado. No Google, a página precisa estar "indexed and eligible to be shown in Google Search with a snippet". Nos estudos, toda página citada pelo ChatGPT tinha saído das buscas dele, e a recuperação explica cerca de 32% da variação de citação dentro do site, contra 2,8% das propriedades da página | G-AIOPT; CK; CSEO |
| G-P2 | O acesso é controlado por operador e por finalidade: busca, treino e fetch pedido pelo usuário são agentes e decisões separados. Bloquear o bot de treino não tira o site da busca; bloquear o bot de busca tira | OAI-BOTS; ANT-BOTS; APPLE; G-EXT; BING-PREF |
| G-P3 | A relevância entre consulta e página (título e melhor parágrafo) é o fator de conteúdo mais reproduzível. Formatação, schema e `llms.txt` não mostram efeito causal mensurável sobre a citação | CK; VISH; SURVEY; AH-SCHEMA; AH-LLMS; SER-LLMS |
| G-P4 | Para o Google, não existe otimização especial para IA além do SEO: "You don't need to create new machine readable files, AI text files, markup, or Markdown"; "there's no special schema.org markup" | G-AIOPT |
| G-P5 | Os motores diferem entre si e do Google: o overlap de domínios com o top 10 do Google vai de 4,0% (GPT-4o) a 15,2% (Perplexity), e o Jaccard de URL entre quatro motores é 0,0079. Cada motor é avaliado separadamente | CHEN; CK; TANN |
| G-P6 | Uma execução não mede nada: de 9% a 27% das decisões de citação mudam em minutos, e o Jaccard de fontes entre repetições fica em torno de 0,3 a 0,5. A visibilidade só se mede com repetição e intervalos | KIRSTEN; CITE; SCHULTE; SIEL1 |

## B.2 Regras de leitura e pré-requisitos herdados do SEO

Regras:
1. `ai-features` e `ai-optimization-guide` do Google são hoje a mesma página (canonical igual, "Last updated 2026-12-02"). Conta como uma fonte.
2. `robots.txt` não é controle de acesso ("These rules are not a form of access authorization", RFC 9309). Fetchers iniciados por usuário podem ignorá-lo (GEO-12).
3. Os critérios de conteúdo (GEO-16 a GEO-20) são associações observacionais ou efeitos medidos em bancada controlada (2 a 5 documentos no contexto). Não provam que editar um site muda a citação em produção (ver B.6).
4. O que a plataforma declara e o que foi medido ficam em colunas separadas ("fontes" OFICIAL × ESTUDO).

Pré-requisitos (critérios SEO que também condicionam a citação; rodar quando o GEO for executado sozinho):

| SEO | efeito para GEO | evidência GEO |
|---|---|---|
| SEO-01, 02, 07, 10, 11, 12, 13 | Página fora do índice não entra em AI Overviews/AI Mode nem no grounding do Bing | G1-01, G1-12 |
| SEO-03, 04, 05, 06 | O robots.txt é lido por todos os bots de busca de IA (B.3.1); 5xx no robots.txt = "complete disallow" (RFC) para quem segue o RFC | G1-40 (corrigido), G1-41 |
| SEO-09 | `nosnippet`/`max-snippet` limitam o uso como "direct input" em AI Overviews/AI Mode; detalhe em GEO-01 | G1-04 |
| SEO-15, 16 | O Google processa JS se não estiver bloqueado; os demais crawlers de IA: ver GEO-14 | G1-02, G2-05 |
| SEO-27, 28 | A descoberta pelo índice do motor depende de links | G1-12 (Bing: "same crawlers") |
| SEO-36 | IndexNow é recomendado pelo Bing para "search and AI experiences" | G1-17 |
| SEO-48, 72 | Datas e atualidade (ver GEO-17, GEO-20) | G2-09, G1-19 |
| SEO-60 a 67, 74 | O Google pede o mesmo conteúdo original e útil para IA | G1-08 |
| SEO-75, 76, 78 | Texto oculto, stuffing e páginas em escala para variações de consulta ou fan-out violam spam também para IA | G1-09, G2-20 |

## B.3 Critérios

### B.3.1 Acesso e controles por plataforma

| id | critério (condição testável) | por quê | fontes | status | aplica-se a | detecção | custo | severidade declarada | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| GEO-01 | Google AI Overviews/AI Mode: a página cumpre os pré-requisitos SEO (B.2) e não tem `nosnippet` nem `max-snippet` restritivo, a menos que seja intencional. `data-nosnippet` aparece só nos trechos que o dono quer excluir do grounding | `nosnippet` "will also prevent the content from being used as a direct input for AI Overviews and AI Mode"; `max-snippet` limita esse uso; `data-nosnippet` exclui um trecho do grounding (lacuna fechada pela verificação) | G-AIOPT; G-RMETA; G-GENCTL | VALIDADO | todos | S | baixo | não elegível; "Indexing and serving aren't guaranteed" | Núcleo | G1-01, G1-02, G1-04, G1-05, G2-01 |
| GEO-02 | O controle "Search generative AI" do Search Console está em "Include" (é o padrão; checar herança entre propriedade pai e filha) | "Exclude" tira o conteúdo de AI Overviews, AI Mode e Discover; não é sinal de ranking. Liberado a todos em 2026-08-31 | G-SCCTL; G-GENCTL | VALIDADO | todos | D | baixo | sem presença nos recursos de IA; exclusão em 1 a 2 dias | Só dono | G1-03, G2-07 |
| GEO-03 | Se o robots.txt bloqueia `Google-Extended`, o relatório o lê como decisão de treino e de grounding **fora** do Search (app Gemini etc.), não como saída de AI Overviews/AI Mode | Doc: "doesn't impact a site's inclusion in Google Search"; o grounding de AIO/AI Mode é do controle do Search Console. Medição (Grossman, dados de dez/2025): sites que bloqueiam Google-Extended são "significantly less likely" de ser recuperados por AIO (observacional, anterior ao controle de 2026-08) | G-EXT; GROSS | CONTESTADO (documentação × medição). G1-06 estava DISTORCIDO (incompleto) | sites que mencionam Google-Extended | S | baixo | doc: nenhuma no Search | Condicional | G1-06 (corrigido) |
| GEO-04 | `OAI-SearchBot` não está bloqueado no robots.txt, e o WAF/CDN permite os IPs de `openai.com/searchbot.json` | "Sites that are opted out of OAI-SearchBot will not be shown in ChatGPT search answers, though can still appear as navigational links." Mudança leva cerca de 24 h | OAI-BOTS; OAI-SEARCH | VALIDADO | todos | S (robots.txt); WAF = D | baixo | fora das respostas de busca do ChatGPT | Núcleo | G1-20, G2-03 |
| GEO-05 | `PerplexityBot` permitido no robots.txt e IPs de `perplexitybot.json` liberados | "To ensure your site appears in search results, we recommend allowing PerplexityBot"; não é usado para treinar modelos de base | PPLX-BOTS | VALIDADO | todos | S; WAF = D | baixo | fora dos resultados do Perplexity | Núcleo | G1-32, G2-04 |
| GEO-06 | `Claude-SearchBot` e `Claude-User` não bloqueados (se o dono quer aparecer no Claude). A Anthropic honra robots.txt e `Crawl-delay`; bloqueio por IP "may not work correctly" | Bloquear Claude-SearchBot "may reduce your site's visibility and accuracy in user search results"; bloquear Claude-User impede a busca dirigida pelo usuário. A frase "bloquear um não afeta os outros" não existe na fonte | ANT-BOTS | VALIDADO | todos | S | baixo | "may reduce visibility" | Núcleo | G1-25, G1-26, G1-27 |
| GEO-07 | Bing/Copilot: página no índice do Bing (pré-requisitos SEO); preferências `ai-grounding`/`ai-training` (meta `Bingbot` ou `X-Robots-Tag`) coerentes com a intenção; `NoArchive`/`NoCache` não são o único controle de IA; `data-nosnippet` só onde se quer excluir de snippets e resumos de IA | Preferências valem a partir de 2027-02-01. NoArchive/NoCache deixam de valer como preferência após 2027-03-01. Preferência temporária no BWT de 2026-12-15 a 2027-09-30. Sem preferência, o conteúdo "may be used to help inform generated responses" | BING-PREF; BING-NOSNIP; BING-INDEX | VALIDADO (vínculo índice→grounding: FONTE ÚNICA) | todos | S (meta, headers, robots.txt) | baixo | Disallow de grounding: "reduced brand visibility in AI experiences"; sem efeito na busca do Bing | Núcleo | G1-12, G1-13, G1-14, G1-15 |
| GEO-08 | `Applebot` permitido (sem regra própria, segue as regras do Googlebot) e com JS/CSS acessíveis. `Applebot-Extended` só decide treino. Páginas com `isAccessibleForFree: false` não viram contexto de IA da Apple | "Applebot may render the content ... If javascript, CSS ... are blocked ... it may not be able to render"; Applebot-Extended "not considered in ranking for Search" | APPLE | VALIDADO | todos | S | baixo | o conteúdo pode não renderizar | Núcleo | G1-35, G1-36 |
| GEO-09 | `Meta-WebIndexer` permitido para citação nos produtos de IA da Meta (`meta-externalagent` = treino/indexação, decisão separada) | "Allowing Meta-WebIndexer ... helps us cite and link to your content in Meta's AI products" | META | VALIDADO | todos | S | baixo | menos citação/link | Núcleo | G1-37 |
| GEO-10 | `Amzn-SearchBot` permitido (experiências de busca, inclusive Alexa). A meta `noarchive` (fora do treino), `noindex` e `none` valem para os três agentes da Amazon; sem `crawl-delay` | "your content is eligible to appear in search experiences such as Alexa" | AMZ | VALIDADO | todos | S | baixo | menos elegibilidade | Núcleo | G1-38 |
| GEO-11 | Bots de treino (`GPTBot`, `ClaudeBot`, `Google-Extended`, `Applebot-Extended`, `meta-externalagent`, `CCBot`) aparecem no relatório como decisão independente da busca: o auditor reporta a configuração, não pontua como falha | "Disallowing GPTBot indicates a site's content should not be used in training"; "If your site has allowed both bots, we may use the results of one crawl for both purposes" | OAI-BOTS; ANT-BOTS; APPLE; CC | VALIDADO | todos | S | baixo | nenhuma para a busca | Núcleo (informativo) | G1-21, G1-26, G1-36, G1-39 |
| GEO-12 | Fetchers pedidos pelo usuário e agentes (`ChatGPT-User`, `Perplexity-User`, `Meta-ExternalFetcher`, `Amzn-User`, `Claude-Agent`, `Google-Agent`) não são controlados pelo robots.txt: o controle é WAF/firewall por UA e IPs publicados. A Anthropic é a exceção: declara que seus bots honram o robots.txt | OpenAI: "robots.txt rules may not apply"; Perplexity: "generally ignores robots.txt rules"; Meta: "may bypass"; Amazon: "may not follow all". Claude-Agent (navegador hospedado) e Google-Agent: identificação por UA e IP. É diferença entre operadoras, não CONTESTADO (rótulo de G1-27 corrigido) | OAI-BOTS; PPLX-BOTS; META; AMZ; ANT-AGENT; G-AGENT | VALIDADO (cada operadora sobre si) | todos | D (WAF) | baixo | bloqueio no WAF impede o acesso nas perguntas | Só dono | G1-22, G1-27, G1-33, verificação 6.2/6.4 |
| GEO-13 | Sinais emergentes de preferência de IA, se presentes, são lidos com o grau de adoção de cada um: user-agent `__usage_ai-training` (mesma grafia no Google e no Bing), `Content-Usage` (aipref), `Content-Signal` (Cloudflare) | aipref é draft "DO NOT REFLECT CONSENSUS"; Google pretende suportar "in early 2027"; Bing a partir de 2027-02-01; Anthropic honra o sinal desde 2026-10-30; demais operadores: NÃO DOCUMENTADO. Content Signals: "Some companies might simply ignore them" | AIPREF-VOCAB; AIPREF-ATTACH; G-EXT; BING-PREF; ANT-BOTS; CF-SIGNALS | VALIDADO como status de draft; adoção FONTE ÚNICA por operador. A "contradição de grafia" (G1-44) estava DISTORCIDA | todos | S | baixo | nenhuma (preferência, não bloqueio técnico) | Condicional | G1-31, G1-42, G1-43, G1-44, G1-46 |

#### B.3.1.1 Tabela por operador (referência para GEO-04 a GEO-12)

| operador | bot de busca/citação | bot de treino | fetch do usuário / agente | robots.txt | JS renderizado | relatório ao dono |
|---|---|---|---|---|---|---|
| Google | Googlebot (base de AIO/AI Mode) | Google-Extended (token; treino e grounding fora do Search) | Google-Agent (firewall) | sim | sim, se não bloqueado | Search Console (GEO-25) |
| Microsoft | Bingbot | `ai-training` (2027) | n/d | sim | NÃO DOCUMENTADO | BWT AI Performance (GEO-26) |
| OpenAI | OAI-SearchBot | GPTBot | ChatGPT-User ("may not apply") | sim, exceto o usuário | NÃO DOCUMENTADO; medido: não executa (dez/2024) | nenhum documentado |
| Anthropic | Claude-SearchBot | ClaudeBot | Claude-User (honra); Claude-Agent (firewall) | sim, com Crawl-delay | fetch da API: não; crawlers: NÃO DOCUMENTADO; medido: não executa | nenhum |
| Perplexity | PerplexityBot | (não treina modelos de base) | Perplexity-User ("generally ignores") | sim, exceto o usuário | NÃO DOCUMENTADO | nenhum documentado |
| Apple | Applebot | Applebot-Extended (não rastreia) | n/d | sim; sem crawl-delay; herda as regras do Googlebot | sim | nenhum |
| Meta | Meta-WebIndexer | meta-externalagent | Meta-ExternalFetcher ("may bypass") | maioria sim | NÃO DOCUMENTADO | nenhum |
| Amazon | Amzn-SearchBot | Amazonbot (`noarchive`) | Amzn-User ("may not follow all") | sim; sem crawl-delay | NÃO DOCUMENTADO | nenhum |
| Common Crawl | n/a | CCBot | n/a | sim, com Crawl-delay | "JavaScript is not executed" | nenhum |

### B.3.2 Renderização e formato

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| GEO-14 | O conteúdo principal está no HTML **inicial**, sem exigir execução de JS (exigência mais forte que SEO-15, que aceita o HTML renderizado) | Logs de cerca de 1 mês (dez/2024): ChatGPT e Claude baixam JS mas não executam; só Gemini (infra do Googlebot) e AppleBot renderizam. Oficial: a ferramenta de fetch da API da Anthropic "does not support websites dynamically rendered with JavaScript"; o CCBot não executa JS | VERCEL; ANT-FETCH; CC | FONTE ÚNICA (medição de crawler, dez/2024, fornecedor), com apoio oficial em caminhos específicos | JS-heavy, SPA | S (bruto × renderizado) | baixo | não declarada; inferência: conteúdo só em JS fica invisível para esses agentes | Condicional | G1-28, G1-39, G2-05 |
| GEO-15 | Conteúdo útil é entregue como HTML, texto ou PDF | Tipos aceitos pela ferramenta de fetch da Anthropic ("this set can expand without notice") | ANT-FETCH | FONTE ÚNICA | docs; PDFs | S | baixo | `unsupported_content_type` | Condicional | G1-29 |

### B.3.3 Conteúdo (associações medidas e orientação declarada)

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| GEO-16 | O título e o melhor parágrafo da página correspondem de perto aos termos e à intenção das consultas-alvo | Dentro do site: +15,5% de citações por desvio-padrão no melhor parágrafo e +14,1% no título (+25,7%/+23,6% em páginas de terceiros; B2B: título +26,4%). O efeito do título não vale para o ChatGPT (-0,2%). Controlado: on-topic × off-topic OR 221 a >10k; termos presentes OR 5,99 a 40,0. "Query–document relevance is the most reproducible factor." Os modelos "rely heavily on the relevance ... while largely ignoring stylistic features" | CK; VISH; SURVEY; WAN | VALIDADO (três desenhos independentes; preprints, exceto Wan, ACL 2024) | todos | L (página × lista de consultas-alvo; as consultas podem vir de GEO-25/26) + S (título/H1 × consulta) | médio | não declarada (associação) | Núcleo | G2-08 |
| GEO-17 | Data visível e recente quando o tema é sensível ao tempo (a correção da data é SEO-48) | Controlado: recente × antiga OR 14,4 a >10k; sem data × antiga OR 1,31 a 2,32 (data ausente pesa menos que data velha). Observacional: a IA cita material mais novo (mediana de 62 a 90 dias contra 130 no Google, em eletrônicos) | VISH; CHEN | VALIDADO (dois desenhos; nenhum mede o efeito de acrescentar data a uma página real) | blog; news; e-commerce; docs | S (`datePublished`/`dateModified`, `<time>`, data no texto) | baixo | nenhuma | Condicional | G2-09 |
| GEO-18 | A informação específica está no texto: preço, especificações, cobertura profunda, evidência, tom neutro e não promocional | Controlado: preço OR 6,26 a >10k; specs 8,63 a >10k; cobertura 3,98 a >10k; evidência 2,09 a >10k; neutro 1,31 a 362; vários ajustes degenerados ou singulares. Só 2 documentos por teste, marcas anonimizadas, mede só a primeira citação, autores de empresa que vende software | VISH | FONTE ÚNICA | e-commerce; local; docs | L + S (preço/spec no HTML) | médio | nenhuma | Condicional | G2-10 |
| GEO-19 | Orientação do Bing (não medida): cobertura profunda das grounding queries, dados e exemplos, consistência de entidades entre texto, imagem e vídeo | Recomendação da plataforma; "Citations are not described as a measure of ranking or authority". A parte "headings, tables, FAQ" fica em GEO-30 (contestada) | BING-AIPERF | FONTE ÚNICA | todos | L | médio | nenhuma | Condicional | G1-16, G2-21 |
| GEO-20 | Os fatos da página são consistentes e atuais (a verificação geral é SEO-64/SEO-72) | Bing: "Grounding must measure strength of evidence"; "abstain when evidence is insufficient"; "Stale facts can directly produce wrong answers" (citação corrigida de G1-19) | BING-INDEX | FONTE ÚNICA (princípio declarado) | todos | L | alto | a resposta pode se abster ou omitir a fonte | Condicional | G1-19 (corrigido) |

### B.3.4 Fora da página, medição e ferramentas do dono

| id | critério | por quê | fontes | status | aplica-se a | detecção | custo | severidade | tier | origem |
|---|---|---|---|---|---|---|---|---|---|---|
| GEO-21 | Dados de produto e negócio mantidos no Merchant Center, no Google Business Profile e no Bing Places | "can help your products and services to be visible in both AI responses and other Google Search results" | G-AIOPT; BING-AIPERF | FONTE ÚNICA | e-commerce; local | D | baixo | fora dos recursos | Só dono | G1-10, G2-21 |
| GEO-22 | Menções da marca e cobertura por terceiros (earned media) | Spearman com menções em AIO: menções na web 0,664, âncoras com a marca 0,527, volume de busca da marca 0,392, DR 0,326. Claude cita 65% de earned media. 47% das citações do ChatGPT vêm de sites que ele nomeia sem buscar. Só correlação. Google: "seeking inauthentic 'mentions' ... isn't as helpful as it might seem" | AH-BRAND; CHEN; CK | VALIDADO como associação; causalidade NÃO VERIFICADA | todos; mais forte em e-commerce, local e produto | P (ferramentas de terceiros); não detectável pelo HTML | alto | nenhuma | Só dono/medição | G2-17 |
| GEO-23 | A entidade ou marca é conhecida pelo modelo sem busca (conhecimento paramétrico) | Revelar nomes de marca muda rankings 2,1× (ChatGPT) e 3,3× (Gemini); 46% das menções de marca do ChatGPT não têm página citada que as sustente; cerca de 16% das entidades geradas não estão em nenhum snippet recuperado; startups: reconhecimento de 99,4% contra descoberta de 3,32% (ChatGPT) | CK; CHEN; SHARMA | VALIDADO (3 fontes; Sharma é tese em preprint) | e-commerce; local; portfólio (inf.) | P (sondagem sem busca, repetida, porque a resposta varia) | médio | nenhuma | Só dono/medição | G2-19 |
| GEO-24 | Recuperabilidade por motor: o site aparece entre os resultados que cada motor recupera para as consultas-alvo | O portão existe (CK; "traditional SEO strategies ... are significantly more effective", CSEO). A magnitude da posição é CONTESTADA: rank 1 × rank 5 com 42,3 pontos observacionais, +7,9 pp em replay e 0,0 pp em checagem retida | CK; CSEO; CITE | VALIDADO (existência); CONTESTADO (magnitude) | todos | P | alto | nenhuma | Só dono/medição | G2-22, G2-24 |
| GEO-25 | Search Console: relatório "Generative AI performance" (cliques, impressões e CTR de AI Overviews e AI Mode somados; Páginas, Países, Dispositivos, Datas) e Insights (impression share por grupo de consultas) consultados | Disponível a todos desde 2026-08-31. Limites: 1.000 linhas, fuso do Pacífico, dados recentes preliminares, sem Gemini app nem Search Labs, sem separar AIO de AI Mode. A discrepância blog × ajuda foi resolvida (evolução; vale a ajuda) | G-SCREP; G-AIOPT | VALIDADO | todos | D | baixo | n/a | Só dono | G1-11, G2-32 |
| GEO-26 | Bing Webmaster Tools "AI Performance" consultado: Total Citations, Average Cited Pages, grounding queries (amostra), citações por página, tendências; Intents, Topics, Citation Share e Compare (preview desde 2026-06-16) | Cobre Copilot, resumos do Bing e "select partner integrations"; "does not indicate ranking, authority, or the role of any page"; Citation Share "does not expose competitor domains, represent traffic share". "Não mostra cliques" e "teste em 2026-01-27" estão NÃO VERIFICADOS | BING-AIPERF; BING-AIVIS | VALIDADO | todos | D | baixo | n/a | Só dono | G1-18, G2-33 |
| GEO-27 | Logs do servidor para tráfego de crawlers e fetchers de IA, identificados por UA e faixas de IP publicadas (OpenAI `searchbot.json`; Perplexity `perplexitybot.json`/`perplexity-user.json`; Anthropic `/.well-known/sail`; Google `user-triggered-agents.json`) | OpenAI, Anthropic e Perplexity não documentam relatório de citações para o dono | OAI-BOTS; PPLX-BOTS; ANT-AGENT; G-AGENT | VALIDADO (UAs e IPs) | todos | D | médio | n/a | Só dono | G1-24, G2-34 |

### B.3.5 Sem respaldo: não pontuar

| id | recomendação popular | por que não é pontuada | origem |
|---|---|---|---|
| GEO-28 | Publicar `llms.txt` | Google: "will neither harm nor help". Ahrefs: 97% dos arquivos sem nenhuma requisição em maio/2026 (137.210 domínios). SE Ranking: "no effect" (cerca de 300 mil domínios). Nenhuma outra operadora diz usar. Não é contestado: três fontes dizem "sem efeito" | G1-07, G1-45, G2-02, G2-15 |
| GEO-29 | Schema.org/JSON-LD para aumentar citação em IA; marcação "especial para IA" | Google: "no special schema.org markup". Ahrefs diff-in-diff (1.885 páginas): AIO -4,6%, AI Mode +2,4%, ChatGPT +2,2% (os dois últimos sem diferença de zero). Dentro do site: -5,3% (n.s.). Ressalva: só páginas já muito citadas. O experimento searchVIU é SEGUNDA MÃO (via Ahrefs). Schema continua valendo para rich results (SEO-54/55) | G2-14 |
| GEO-30 | Listas, tabelas, FAQ, headings ou caixa de resumo como fator de citação | Entre sites: FAQ +18,1%, resumo +20,9%; dentro do site, nada significativo (paradoxo de Simpson). "formatting-only edits have little impact" (OR 0,78 a 1,68). CiteChoice: incidência +4,5 pp, IC de -1,4 a +10,4. A recomendação do Bing ("Clear headings, tables, and FAQ") não tem medição de apoio | G1-16, G2-13 |
| GEO-31 | Reescrita "GEO": acrescentar estatísticas, citações, quotes e fontes | Aggarwal (KDD 2024): até cerca de +41% PAWC, com as fontes já no contexto. Contra: C-SEO Bench, 3 de 54 casos significativos, nenhum em QA, e Statistics piora o ranking em 19 de 24; E-GEO, 11 de 15 heurísticas piores que o prompt simples (corrigido de "10 de 15"); SAGEO, "body-only optimization can degrade visibility" (os percentuais agregados não estão no paper) | G2-11 |
| GEO-32 | Texto mais longo | Sem efeito dentro do site; o quartil superior com 11,44× vem de um proxy construído e circular | G2-16 |
| GEO-33 | Backlinks como causa de citação | +22,7% por desvio-padrão, mas os links foram medidos depois das citações (direção não estabelecida); Spearman fraco (0,218 a 0,326) | G2-18 |
| GEO-34 | Keyword stuffing como tática (ou como sinal GEO próprio) | FONTE ÚNICA (Aggarwal: "little to no improvement"; C-SEO Bench não testa o método, rebaixado de VALIDADO). No Perplexity: PAWC -9,1%, mas Subjective Impression +13,8%. Como spam, já está em SEO-76 | G2-12 (corrigido) |
| GEO-35 | Escrever para cobrir o "query fan-out" | O mecanismo é hipótese de fornecedor. Google: mirar fan-out para manipular "violates Google's scaled content abuse spam policy" (SEO-78) | G2-20 |
| GEO-36 | "Score GEO" único, independente de motor | Estima aderência da página à consulta, não visibilidade de ponta a ponta; as fontes diferem por motor (6,88 a 16,35 citações por prompt) | G2-25 |
| GEO-37 | Quebrar em blocos, tamanho ideal de página, versão Markdown para IA | Google: "There's no ideal page length"; "no requirement to break your content into tiny" pieces; nenhuma outra operadora afirma o contrário | G1-07, S4-37 |
| GEO-38 | Taxa de 404 dos crawlers de IA como fator de citação | ChatGPT 34,82% e Claude 34,16% de fetches em 404 (Googlebot 8,22%), com "exact cause remains unclear"; relação com citação NÃO VERIFICADA. 404 é tratado em SEO-02/SEO-24 | G2-06 |
| GEO-39 | Ranquear no top 10 do Google = ser citado em AI Overviews | Overlap CONTESTADO no nível e em queda: Ahrefs cerca de 76% (jul/2025) contra 37,9% (mar/2026, com parsing e modelo mudados); BrightEdge cerca de 17% (SEGUNDA MÃO); Kirsten: 53% dos domínios de AIO fora do top 10; Xu/WashU: 29,8% dos domínios fora da 1ª página (um só estudo, não dois); "Conductor 43%" NÃO VERIFICADO | G2-23 (corrigido) |
| GEO-40 | `utm_source=chatgpt.com` como referral oficial | A página citada hoje trata de outro assunto (FONTE INACESSÍVEL); 0 ocorrências nas páginas oficiais lidas. NÃO VERIFICADO | G1-23, G2-34 |
| GEO-41 | Programa de editores do Perplexity como alavanca | Post de 2024; página inacessível (403) na verificação; status atual NÃO VERIFICADO | G1-34 |

### B.3.6 Contagem (Parte B)

| tier | n | ids |
|---|---|---|
| Núcleo | 10 | 01, 04–11, 16 |
| Condicional | 8 | 03, 13–15, 17–20 |
| Só dono / medição | 9 | 02, 12, 21–27 |
| Sem respaldo | 14 | 28–41 |
| **Total** | **41** | |

## B.4 Por tipo de site (Parte B)

Os critérios Núcleo (acesso por plataforma e relevância) valem para todos.

| tipo | específicos | inferidos (não verificados para o tipo) |
|---|---|---|
| Blog/artigo | GEO-17 | — |
| E-commerce | GEO-18 (preço, specs), GEO-21 (Merchant Center), GEO-22 | GEO-23 |
| Negócio local | GEO-18, GEO-21 (Business Profile, Bing Places), GEO-22 | GEO-23 |
| Docs | GEO-14 (SPAs de documentação), GEO-15 (PDF), GEO-17, GEO-18 | — |
| Portfólio/pessoal | — | GEO-23 e o peso de GEO-22 (nenhum estudo isola sites pequenos; em nicho B2B as marcas só apareceram via terceiros, CK) |
| News | GEO-17 | GEO-41 (status desconhecido) |
| SaaS | GEO-14 (apps JS) | GEO-18, GEO-22, GEO-23 (nenhum estudo isola SaaS; Sharma usou startups de ferramentas de IA) |

## B.5 Medição (Parte B)

**Ferramentas do dono (D):** GEO-25 (Search Console), GEO-26 (Bing AI Performance), GEO-27 (logs). OpenAI, Anthropic, Perplexity, Apple, Meta e Amazon não documentam relatório para o dono.

**Protocolo de prompts repetidos (P)**, só com o que as notas e a verificação sustentam:

| passo | regra | fonte | status |
|---|---|---|---|
| 1 | Prompts tirados de consultas reais, com 3 a 5 paráfrases por necessidade de informação. Edições cosméticas mudam as fontes de AIO (RBO 0,49, 28,99% abaixo do RBO de duas execuções da mesma consulta) | SURVEY; SCHULTE; GROSS | VALIDADO (número corrigido) |
| 2 | Medir cada motor separadamente e declarar a superfície (API ou app de consumo) | TANN; CK; SURVEY | VALIDADO; diferença API × app não quantificada (FONTE ÚNICA) |
| 3 | Repetição: pelo menos 7 execuções por prompt por dia para visibilidade de marca e 8 para cobertura de fontes; janela móvel de 2 a 4 semanas (EP por marca < 0,05 em 24 dias) | SCHULTE (Suíça/alemão, 8 prompts por campanha) | FONTE ÚNICA nos números |
| 4 | Tamanho da amostra fixado antes: para ±5 pontos na participação de citação, cerca de 40 a 50 consultas (Gemini), 100 (Perplexity), 150 ou mais (SearchGPT); para prevalência ±15 pontos, 60 a 80 (SearchGPT), 100 a 140 (Perplexity), 140 a 150 (Gemini); para ranking, 33 a 94 respostas, e 3 de 30 combinações nunca convergem. Usar piloto para estimar a variância e regra de parada sequencial. "no fixed collection budget can be justified across contexts" | SIEL1; SIEL2; SURVEY | CONTESTADO nos números (estimandos diferentes); VALIDADO que são necessárias dezenas de observações por tópico |
| 5 | Execuções sem busca ou sem citação entram no denominador (ChatGPT sem citação em 57,8% das execuções; Perplexity via API em 96%). Decompor: Pr(ativado) × Pr(recuperado \| ativado) × Pr(citado \| recuperado). A ativação do AIO depende da amostra: 13,7% (consultas em alta), 51,5% (amostra representativa), 65,6% (benchmark inteiro) | SCHULTE; CK; SURVEY; XU; GROSS | VALIDADO (taxas corrigidas) |
| 6 | Reportar no nível de marca/campanha, com intervalos: marca é mais estável que URL (Jaccard 0,45 a 0,59 contra 0,34 a 0,42). Comparar domínios só quando os IC se separam; IC de 5 a 7 pontos são comuns no SearchGPT (corrigido de "3 a 6") | SCHULTE; SIEL1 | VALIDADO |
| 7 | Controle sem tratamento, placebo de mesmo comprimento, juízes cegos de outra família de modelo validados numa amostra humana | SURVEY | FONTE ÚNICA (recomendação do survey) |
| 8 | Ferramentas de terceiros de "AI visibility" devem mostrar método, amostra e intervalos ("shows their math") | SIEL2 via SEJ | FONTE ÚNICA |
| 9 | Conhecimento paramétrico (GEO-23): sondar o modelo sem busca, repetindo, porque a resposta varia por execução | CK; CHEN | VALIDADO (o fenômeno); protocolo de sondagem não padronizado nas fontes |

## B.6 Limites da evidência (Parte B)

- **Maturidade:** quase todos os estudos são preprints de 2026 sem revisão por pares. As exceções são Aggarwal (KDD 2024), C-SEO Bench (NeurIPS D&B 2025), Liu (EMNLP 2023), Wan (ACL 2024), Kirsten (ACL Findings 2026) e Grossman e Vishwakarma (SIGIR 2026). Os motores mudam continuamente (por exemplo, AIO passou a usar Gemini 3 em jan/2026).
- **Conflito de interesse:** Ahrefs, SE Ranking, Vercel/MERJ, Tannenbaum (fundador de empresa de AI visibility, 15 prompts autorreferentes), Sielinski (IQRush) e Vishwakarma (empresa de software).
- **Sem prova causal em produção:** nenhum estudo mede, com controle, o efeito de editar um site real sobre a citação em vários motores. O único estudo de campo com controle interno (Watanabe e Nakayashiki: referrals 1,82×, IC 1,31 a 2,54) é "suggestive, not conclusive" (placebo p = 0,16). Survey: "no technique with a stable, longitudinal, cross-platform causal effect on organic discoverability".
- **Contestado:** reescrita GEO (GEO-31), formatação (GEO-30), comprimento (GEO-32), magnitude da posição (GEO-24), overlap AIO × top 10 (GEO-39), Google-Extended documentado como neutro × associado a menos recuperação em AIO (GEO-03), números de repetições (B.5, passo 4).
- **Não documentado pelas operadoras:** renderização de JS por Bing, OpenAI, crawlers da Anthropic, Perplexity, Meta e Amazon (só Apple e Common Crawl documentam); critérios de seleção de fontes de todos os operadores além de "ranking e grounding"; relatórios para o dono fora de Google e Bing. A medição de JS (Vercel) é de dez/2024 e não tem réplica.
- **Inacessível ou não verificado:** referral `utm_source=chatgpt.com`; programa de editores do Perplexity; conteúdo exato da regra NOCACHE/NOARCHIVE do Bing de 2023 (só a existência foi confirmada); "Bing não mostra cliques"; data de teste de 2026-01-27; Conductor 43%. Ficaram como SEGUNDA MÃO, sem contar como fonte independente: BrightEdge 17%/54%, searchVIU, teste de `llms.txt` da Search Engine Land, Zhang et al. (Pinterest), Search Atlas.
- **Fontes contadas em dobro:** `ai-features` = `ai-optimization-guide` (uma página só); Xu et al. = estudo da WashU; Chen & Koudas sustenta GEO-16 e GEO-24 com a mesma amostra (um desenho só para fins de independência).
- **Idioma e tipo de site:** quase tudo é inglês/EUA (exceções: Schulte, alemão/Suíça; 2604.25707, chinês/inglês). Não há dado para português, para o efeito de hreflang na citação nem para sites pequenos ou portfólios.
- **Julgamento por LLM:** como na Parte A, não há estudo que valide LLM para julgar qualidade ou E-E-A-T; GEO-16 e GEO-18 a GEO-20 são indicadores. Os próprios estudos usam juízes LLM da mesma família (Aggarwal) ou rótulos por LLM (Chen et al.), o que o survey aponta como limitação.

---

## Chave de fontes

**Google Search Central** (prefixo `https://developers.google.com/search/docs/`, salvo indicação):
G-TECH `essentials/technical` · G-ESS `essentials` · G-SPAM `essentials/spam-policies` · G-HSW `fundamentals/how-search-works` · G-START `fundamentals/seo-starter-guide` · G-HC `fundamentals/creating-helpful-content` · G-IAG `fundamentals/using-gen-ai-content` · G-AIOPT `fundamentals/ai-optimization-guide` (= `appearance/ai-features`) · G-GENCTL `fundamentals/gen-ai-controls` · G-JS `crawling-indexing/javascript/javascript-seo-basics` · G-DYN `crawling-indexing/javascript/dynamic-rendering` · G-MFI `crawling-indexing/mobile/mobile-sites-mobile-first-indexing` · G-LINKS `crawling-indexing/links-crawlable` · G-URL `crawling-indexing/url-structure` · G-SMO `crawling-indexing/sitemaps/overview` · G-SMB `crawling-indexing/sitemaps/build-sitemap` · G-RINTRO `crawling-indexing/robots/intro` · G-RTXT `crawling-indexing/robots/robots_txt` · G-RMETA `crawling-indexing/robots-meta-tag` · G-BLOCK `crawling-indexing/block-indexing` · G-CANON `crawling-indexing/consolidate-duplicate-urls` · G-CANON-TS `crawling-indexing/canonicalization-troubleshooting` · G-301 `crawling-indexing/301-redirects` · G-MOVE `crawling-indexing/site-move-with-url-changes` · G-FACET `crawling-indexing/crawling-managing-faceted-navigation` · G-BUDGET `crawling-indexing/large-site-managing-crawl-budget` · G-RATE `crawling-indexing/reduce-crawl-rate` · G-FILES `crawling-indexing/indexable-file-types` · G-REMOVE `crawling-indexing/remove-information` · G-BOT `crawling-indexing/googlebot` · G-VERIFY `crawling-indexing/verifying-googlebot` · G-RECRAWL `crawling-indexing/ask-google-to-recrawl` · G-HREF `specialty/international/localized-versions` · G-MULTI `specialty/international/managing-multi-regional-sites` · G-PAG `specialty/ecommerce/pagination-and-incremental-page-loading` · G-EC-EST `specialty/ecommerce/help-google-understand-your-ecommerce-site-structure` · G-EC-URL `specialty/ecommerce/designing-a-url-structure-for-ecommerce-sites` · G-EC-REV `specialty/ecommerce/write-high-quality-reviews` · G-TITLE `appearance/title-link` · G-SNIP `appearance/snippet` · G-SITENAME `appearance/site-names` · G-FAV `appearance/favicon-in-search` · G-DATES `appearance/publication-dates` · G-IMG `appearance/google-images` · G-VIDEO `appearance/video` · G-TRANSL `appearance/translated-results` · G-PX `appearance/page-experience` · G-CWV `appearance/core-web-vitals` · G-RANK `appearance/ranking-systems-guide` · G-SDINTRO `appearance/structured-data/intro-structured-data` · G-SDPOL `appearance/structured-data/sd-policies` · G-SD-ARTICLE / -LOCAL / -REVIEW / -VIDEO / -IMGLIC `appearance/structured-data/{article, local-business, review-snippet, video, image-license-metadata}` (demais tipos: mesmo padrão).
Fora desse prefixo: G-HTTP https://developers.google.com/crawling/docs/troubleshooting/http-status-codes · G-EXT https://developers.google.com/crawling/docs/google-extended · G-AGENT https://developers.google.com/crawling/docs/crawlers-fetchers/allow-google-agent · G-2MB https://developers.google.com/search/blog/2026/03/crawler-blog-post · G-LMOD https://developers.google.com/search/blog/2023/06/sitemaps-lastmod-ping · G-404 https://developers.google.com/search/blog/2023/02/dont-404-my-yum · G-AIB https://developers.google.com/search/blog/2025/05/succeeding-in-ai-search · G-PIR https://support.google.com/webmasters/answer/7440203 · G-SCCTL https://support.google.com/webmasters/answer/16908024 · G-SCREP https://support.google.com/webmasters/answer/16984139 · G-LOCAL-GBP https://support.google.com/business/answer/7091 · NEWS-POL https://support.google.com/news/publisher-center/answer/6204050 · NEWS-ART https://support.google.com/news/publisher-center/answer/9607104 · QRG https://static.googleusercontent.com/media/guidelines.raterhub.com/en//searchqualityevaluatorguidelines.pdf (versão de 2026-12-10) · WEBDEV https://web.dev/articles/vitals.

**Microsoft:** BING-HOW https://support.microsoft.com/en-us/bing/how-bing-delivers-search-results · BING-2012 https://blogs.bing.com/webmaster/May-2012/To-crawl-or-not-to-crawl,-that-is-BingBot-s-questi · BING-2014 https://blogs.bing.com/webmaster/2014/06/23/how-does-bing-choose-the-title-for-my-web-page/ · BING-JSONLD https://blogs.bing.com/webmaster/august-2018/Introducing-JSON-LD-Support-in-Bing-Webmaster-Tools · BING-SM2023 https://blogs.bing.com/webmaster/September-2023/How-to-Use-the-new-Sitemap-Index-Coverage-to-Improve-Your-Site-s-Index-Coverage · BING-SM2025 https://blogs.bing.com/webmaster/July-2025/Keeping-Content-Discoverable-with-Sitemaps-in-AI-Powered-Search · BING-AIPERF https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview · BING-AIVIS https://blogs.bing.com/search/June-2026/New-AI-Visibility-Insights-in-Bing-Webmaster-Tools-Intents-Topics-Citation-Share-Compare · BING-INDEX https://blogs.bing.com/search/May-2026/Evolving-role-of-the-index-From-ranking-pages-to-supporting-answers · BING-PREF https://blogs.bing.com/search/2026/10/your-content-your-choice-clearer-preferences-for-training-and-grounding/ · BING-NOSNIP https://blogs.bing.com/webmaster/October-2025/Bing-Introduces-Support-for-the-data-nosnippet-HTML-Attribute.

**Outras operadoras e padrões:** OAI-BOTS https://developers.openai.com/api/docs/bots · OAI-SEARCH https://help.openai.com/en/articles/9237897-chatgpt-search · ANT-BOTS https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler · ANT-AGENT https://support.claude.com/en/articles/18234133-how-do-anthropic-hosted-browsers-identify-themselves-when-they-browse-the-web-on-a-user-s-behalf · ANT-FETCH https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-fetch-tool · PPLX-BOTS https://docs.perplexity.ai/guides/bots · APPLE https://support.apple.com/en-us/119829 · META https://developers.facebook.com/docs/sharing/webmasters/web-crawlers · AMZ https://developer.amazon.com/amazonbot · CC https://commoncrawl.org/faq · RFC9309 https://www.rfc-editor.org/rfc/rfc9309 · INDEXNOW https://www.indexnow.org/documentation · AIPREF-VOCAB https://datatracker.ietf.org/doc/draft-ietf-aipref-vocab/ · AIPREF-ATTACH https://datatracker.ietf.org/doc/draft-ietf-aipref-attach/ · CF-SIGNALS https://blog.cloudflare.com/content-signals-policy/.

**Estudos:** AGG https://arxiv.org/abs/2311.09735 · CSEO https://arxiv.org/abs/2506.11097 · SURVEY https://arxiv.org/html/2607.14035v1 · CK (Chen & Koudas) https://arxiv.org/html/2610.15033 · VISH https://arxiv.org/html/2605.25517 · ABS https://arxiv.org/html/2604.25707v2 · CITE https://arxiv.org/html/2609.15164 · TANN https://arxiv.org/html/2609.22655 · CHEN https://arxiv.org/html/2601.16858v2 · GROSS https://arxiv.org/html/2604.27790v1 · SCHULTE https://arxiv.org/html/2604.07585 · SIEL1 https://arxiv.org/html/2603.08924v2 · SIEL2 https://arxiv.org/abs/2607.10341 · KIRSTEN https://aclanthology.org/2026.findings-acl.526/ · XU https://arxiv.org/abs/2605.14021 · WAN https://aclanthology.org/2024.acl-long.403/ · SHARMA https://arxiv.org/abs/2601.00912 · EGEO https://arxiv.org/abs/2511.20867 · SAGEO https://arxiv.org/abs/2602.12187 · WATANABE https://arxiv.org/abs/2606.04362 · LIU https://arxiv.org/abs/2304.09848 · LLM-JUDGE https://arxiv.org/abs/2309.10621 · AH-SCHEMA https://ahrefs.com/blog/schema-ai-citations/ · AH-BRAND https://ahrefs.com/blog/ai-overview-brand-correlation/ · AH-TOP10 https://ahrefs.com/blog/ai-overview-citations-top-10/ · AH-LLMS https://ahrefs.com/blog/llmstxt-study/ · SER-LLMS https://seranking.com/blog/llms-txt/ · VERCEL https://vercel.com/blog/the-rise-of-the-ai-crawler.
