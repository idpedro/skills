# SEO-4: qualidade de conteúdo, geral e por tipo de site

Data da pesquisa: 2026-12-17. Prefixo dos ids: `S4-`. Protocolo seguido: `_protocol.md` (cegueira sobre material anterior respeitada; nenhum site real testado).

## Chaves de fonte usadas nas tabelas

| chave | URL | observação |
|---|---|---|
| HC | https://developers.google.com/search/docs/fundamentals/creating-helpful-content | sem data na página |
| IA-G | https://developers.google.com/search/docs/fundamentals/using-gen-ai-content | sem data na página (FAQ ligado é de 2023/02) |
| SPAM | https://developers.google.com/search/docs/essentials/spam-policies | sem data na página |
| RANK | https://developers.google.com/search/docs/appearance/ranking-systems-guide | lista sistemas atuais e aposentados |
| QRG | https://static.googleusercontent.com/media/guidelines.raterhub.com/en//searchqualityevaluatorguidelines.pdf (redireciona de https://guidelines.raterhub.com/searchqualityevaluatorguidelines.pdf) | PDF lido localmente; versão "General Guidelines, December 10, 2026". Seções citadas pelo número do próprio PDF |
| AIF | https://developers.google.com/search/docs/appearance/ai-features | sem data |
| AIB | https://developers.google.com/search/blog/2025/05/succeeding-in-ai-search | 2025-05-21; o próprio post avisa que pode estar desatualizado |
| STARTER | https://developers.google.com/search/docs/fundamentals/seo-starter-guide | sem data |
| DATAS | https://developers.google.com/search/docs/appearance/publication-dates | sem data |
| ART-SD | https://developers.google.com/search/docs/appearance/structured-data/article | sem data |
| EC-REV | https://developers.google.com/search/docs/specialty/ecommerce/write-high-quality-reviews | sem data |
| EC-EST | https://developers.google.com/search/docs/specialty/ecommerce/help-google-understand-your-ecommerce-site-structure | |
| EC-URL | https://developers.google.com/search/docs/specialty/ecommerce/designing-a-url-structure-for-ecommerce-sites | |
| EC-PAG | https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading | |
| EC-SD | https://developers.google.com/search/docs/specialty/ecommerce/include-structured-data-relevant-to-ecommerce | |
| LOCAL-GBP | https://support.google.com/business/answer/7091 | Ajuda do Perfil da Empresa: ranking local |
| LOCAL-SD | https://developers.google.com/search/docs/appearance/structured-data/local-business | |
| NEWS-POL | https://support.google.com/news/publisher-center/answer/6204050 | Google News policies |
| NEWS-ART | https://support.google.com/news/publisher-center/answer/9607104 | boas práticas de página de artigo |
| BING-HOW | https://support.microsoft.com/en-us/bing/how-bing-delivers-search-results | Microsoft, oficial |
| BING-GEO | https://www.searchenginejournal.com/bing-adds-geo-to-official-guidelines-expands-ai-abuse-definitions/568442/ | 2026-02-27; relato secundário do texto novo das Webmaster Guidelines |
| BING-2020 | https://www.searchenginejournal.com/bing-ranking-factors-revealed-in-update-to-webmaster-guidelines/373381/ | 2020-06-30; relato secundário |
| LLM-JUDGE | https://arxiv.org/abs/2309.10621 (Thomas et al., "Large language models can accurately predict searcher preferences", v3 2024-05-16) | estudo com método descrito, só sobre relevância |

## 1. Escopo coberto

Lido (conteúdo efetivamente obtido):
- HC (autoavaliação de conteúdo/expertise/valor, Who/How/Why, E-E-A-T).
- IA-G (conteúdo gerado por IA).
- SPAM (scaled content abuse, site reputation abuse, expired domain, thin affiliate, doorway, scraped, hidden text, cloaking, gibberish/keyword stuffing).
- RANK (sistemas atuais e aposentados).
- QRG completo em texto (índice inteiro; lidas na íntegra as seções 2.2, 2.3, 2.5.2, 3.2, 3.3.x, 3.4, 4.5.1-4.5.2, 4.6.4-4.6.6, 5.2.1-5.2.3, 5.3, 5.5, 7.1-7.3, 9.4). Parcialmente: 7.4, 8.x. Não lidas em detalhe: exemplos (4.7, 5.7, 6.2, 7.4, 8.4), 9.1-9.3 (enciclopédia, erro, fóruns), Partes 2 e 3 (Needs Met), porque tratam de intenção da consulta e não de qualidade de conteúdo (cobertas por outra trilha, se houver).
- AIF e AIB (conteúdo para recursos de IA do Google).
- STARTER (parte de conteúdo).
- DATAS e ART-SD (datas, autoria).
- E-commerce: EC-REV, EC-EST, EC-URL, EC-PAG, EC-SD.
- Local: LOCAL-GBP, LOCAL-SD.
- News: NEWS-POL, NEWS-ART.
- Bing: BING-HOW (oficial); BING-GEO e BING-2020 (secundários).
- LLM-JUDGE (limites de julgamento por LLM).

Falhou ou foi pulado (auditável):
- https://developers.google.com/search/docs/specialty/ecommerce/where-ecommerce-content-can-appear-on-google: HTTP 404.
- https://developers.google.com/search/docs/specialty/news: HTTP 404 (a seção de news foi coberta por NEWS-POL e NEWS-ART; sitemaps de news e Publisher Center não foram lidos).
- https://developers.google.com/search/docs/specialty/local: HTTP 404.
- Páginas oficiais "Bing Webmaster Guidelines" (bing.com/webmasters/help/webmaster-guidelines-30fba23a e .../webmasters-guidelines-30fba23a): renderizadas por JS, o fetch retornou só o título. O texto oficial de qualidade do Bing só foi obtido por BING-HOW (oficial) e por relatos secundários (BING-GEO, BING-2020). Marcado como lacuna.
- Pulado de propósito: "Managing crawling of faceted navigation URLs" e tópicos técnicos de e-commerce (feeds, Merchant Center), por serem de rastreamento/dados de produto, não de qualidade de conteúdo.
- Não encontrado: nenhuma documentação oficial de busca específica para sites de documentação técnica, portfólio pessoal ou SaaS. STARTER diz explicitamente que não tem guia para docs. Esses tipos são tratados via critérios gerais + QRG (que declara que o tipo de página não determina a nota, só o propósito).

## 2. Critérios

Legenda "como detectar": **script** = HTML/HTTP público; **LLM** = julgamento de LLM lendo o conteúdo; **dono** = só com Search Console / Bing Webmaster / dados do dono; **não detectável** = fora do alcance externo. Custo em fetches ou tokens. Onde o critério exige julgamento, o campo indica a parte que o LLM consegue e a que não consegue.

### 2.1 Gerais (todos os sites)

| id | critério | por quê | fontes | tipo | status | aplica-se a | como detectar | custo | severidade declarada |
|---|---|---|---|---|---|---|---|---|---|
| S4-01 | O propósito da página é identificável e útil para pessoas (informar, vender, demonstrar habilidade, entreter etc.), não só atrair buscas. | QRG: "The goal of PQ rating is to determine how well a page achieves its purpose"; HC: "Is the content primarily made to attract visits from search engines?" (sim a algumas = "warning sign"). | HC; QRG 2.2 | OFICIAL | VALIDADO (HC e QRG, ambos do Google; o QRG não alimenta o ranking diretamente) | todos | LLM. Consegue: declarar o propósito aparente e se o texto serve a ele. Não consegue: saber a intenção real do dono nem a consulta que o usuário fez. | baixo (1 página) | "reevaluate"; Lowest se propósito é prejudicar/enganar (QRG 4.x) |
| S4-02 | Conteúdo traz informação, pesquisa ou análise original, e não só reformula o que já existe. | HC: "Does the content provide original information, reporting, research, or analysis?"; QRG 3.2 define originalidade como "content that is not available on other websites"; sistema "original content" (RANK). | HC; QRG 3.2, 7.1; RANK | OFICIAL | VALIDADO | todos | LLM + script parcial. Consegue: apontar trechos genéricos, ausência de dado próprio, fotos próprias vs. stock. Não consegue: provar que ninguém publicou antes (exigiria busca por trechos exatos, QRG 4.6.7) nem comparar com "outras páginas dos resultados" sem rodar a busca. | médio (tokens + eventuais buscas de frase) | "may rank lower"; Low/Lowest no QRG quando quase tudo é copiado/parafraseado |
| S4-03 | Conteúdo oferece valor substancial comparado com outras páginas nos resultados para o tema (satisfaz, não só "responde"). | HC: "Does the content provide substantial value when compared to other pages in search results?" e "Will someone reading your content leave feeling they've had a satisfying experience?" | HC; AIB ("non-commodity content") | OFICIAL | VALIDADO | todos | LLM. Consegue: avaliar profundidade, completude, exemplos concretos. Não consegue: comparar com o que de fato rankeia hoje sem buscar o SERP. | médio | "none stated" além de reavaliar; AIF: conteúdo "commodity" é desencorajado |
| S4-04 | Há demonstração visível de experiência de primeira mão (fotos/vídeos próprios, detalhes que só quem usou/fez conheceria) quando o tema pede. | HC: "demonstrate first-hand expertise and a depth of knowledge"; QRG 3.4 Experience; 7.3. | HC; QRG 3.4, 7.1; AIF | OFICIAL | VALIDADO | blog/artigo, reviews, e-commerce, docs, portfólio | LLM. Consegue: detectar linguagem de vivência concreta, imagens originais (via alt/EXIF/nome de arquivo só como indício), ausência de detalhe específico. Não consegue: verificar que a vivência é real nem distinguir texto escrito por IA para soar vivido. | médio | Lacking E-E-A-T => Low (QRG 5.1) |
| S4-05 | Autoria é evidente: página mostra quem criou o conteúdo (byline com nome) e quem é responsável pelo site. | HC (Who): "Is it self-evident to your visitors who authored your content?"; QRG 2.5.2: deve estar claro quem é responsável pelo site e quem criou o conteúdo. | HC; QRG 2.5.2, 5.5; STARTER (não trata); ART-SD | OFICIAL | VALIDADO | todos (exceção: anonimato justificado; alias de longa data é aceito, QRG 5.5) | script (byline no HTML, `author` em JSON-LD, link para bio) + LLM para julgar se a bio é substantiva. Consegue: presença/ausência. Não consegue: validar que a pessoa é real ou qualificada. | baixo | QRG: "unsatisfying amount" de info => Low; YMYL/dados sensíveis sem info alguma => Lowest (4.5.1) |
| S4-06 | Página "Sobre"/contato existe e informa quem está por trás do site; sites que processam dados sensíveis ou pagamentos têm contato e atendimento extensos. | QRG 2.5.3, 4.5.1: "Any site that handles personal, private or sensitive data must provide extensive contact information"; 5.5: loja só com e-mail e endereço físico é insuficiente. | QRG 2.5.2, 4.5.1, 5.5 | OFICIAL | FONTE ÚNICA (só QRG; o Google não lista isto como fator de ranking; BING-2020 menciona transparência de autoria, mas é secundário) | todos; mais forte em e-commerce/SaaS/YMYL | script (links Sobre/Contato/Política) + LLM (a informação é suficiente?) | baixo | Low (insuficiente) a Lowest (ausente em YMYL) |
| S4-07 | Uso de automação/IA é transparente quando um leitor esperaria saber ("How"), e o processo de criação é explicável. | HC (How): "Is the use of automation, including AI-generation, self-evident to visitors through disclosures or in other ways?"; IA-G: "Consider explaining how automation was used". | HC; IA-G | OFICIAL | VALIDADO como recomendação; sem consequência declarada | blog/artigo, news, reviews | script (texto de divulgação) + LLM. Consegue: achar divulgação ou ausência. Não consegue: saber se houve IA nem se a divulgação era devida. | baixo | "none stated" (IA-G é recomendação) |
| S4-08 | O motivo de existir ("Why") é ajudar visitantes e não ranquear. | HC (Why). | HC | OFICIAL | VALIDADO | todos | LLM (mesmo limite de S4-01) | baixo | "warning sign" |
| S4-09 | Conteúdo foi bem produzido: sem erros factuais facilmente verificáveis, sem aparência de descuido/pressa, texto fácil de ler e organizado. | HC: "produced well, or does it appear sloppy or hastily produced?"; "easily-verified factual errors"; STARTER: texto "easy-to-read and well organized", revisar ortografia e gramática. | HC; STARTER | OFICIAL | VALIDADO | todos | LLM. Consegue: ortografia, gramática, estrutura, contradições internas, erros em fatos amplamente conhecidos. Não consegue: checar fatos de nicho/atuais sem fonte externa; pode errar com confiança. | médio | "none stated"; QRG: baixa qualidade de MC => Low |
| S4-10 | Escrito ou revisado por alguém que demonstra conhecer o tema (especialmente quando YMYL: concordância com consenso de especialistas). | HC: "written or reviewed by an expert or enthusiast who demonstrably knows the topic well?"; QRG 3.2 Accuracy e "consistent with well-established expert consensus". | HC; QRG 3.2, 3.4.1, 4.5.2 | OFICIAL | VALIDADO | todos; peso máximo em YMYL | LLM. Consegue: sinais de profundidade e coerência técnica; checar contra consenso amplamente conhecido. Não consegue: checar credenciais, nem consenso em tema novo/disputado; viés de fluência (texto fluente parece especialista). | médio-alto | YMYL muito inexperiente => Lowest (QRG 4.5.2); sistemas dão "even more weight" a E-E-A-T em YMYL (HC) |
| S4-11 | Classificar se o tema é YMYL (saúde/segurança, finanças, governo/cívico/sociedade, outro) para calibrar o rigor dos demais critérios. | QRG 2.3: espectro "clear YMYL / may be / not YMYL"; páginas YMYL "require the most scrutiny". | QRG 2.3; HC | OFICIAL | VALIDADO | todos | LLM. Consegue: classificar tema óbvio. Não consegue: casos intermediários com consistência. | baixo | altera o limiar, não é falha em si |
| S4-12 | Confiança (Trust) coerente com o tipo de página: loja tem pagamento seguro e atendimento; review é honesto; página YMYL é precisa. Sem conflito de interesse oculto. | QRG 3.4: "Trust is the most important member"; HC: "trust is most important"; "while E-E-A-T itself isn't a specific ranking factor". | QRG 3.4, 7.3; HC | OFICIAL | VALIDADO (HC confirma que E-E-A-T não é fator direto, é guia para identificar conteúdo bom) | todos | script (HTTPS, políticas visíveis) + LLM (conflito de interesse, tom promocional). Consegue: afirmações exageradas, divulgação de afiliação ausente. Não consegue: reputação externa real (ver S4-13). | médio | "untrustworthy => low E-E-A-T" (QRG 3.4) |
| S4-13 | Reputação do site/criador fora do próprio site (reviews independentes, imprensa, referências) é positiva ou neutra para o tema. | QRG 3.3: "reputation research is required for all PQ rating tasks"; 3.3.5: ausência de reputação em sites pequenos "is not indicative of high or low quality". | QRG 3.3.1-3.3.5, 7.2; BING-HOW ("Reputation: which other sites link to it") | OFICIAL | VALIDADO (Google QRG e Bing, plataformas distintas) | todos | LLM + buscas externas. Consegue: se tiver busca, resumir sinais encontrados. Não consegue: avaliar sem acesso a buscas; não deve tratar ausência como negativa. | alto (várias buscas) | Lowest se reputação "extremely negative"; sem dados = neutro |
| S4-14 | Conteúdo principal (MC) fica fácil de achar: o mais útil está em posição de destaque, sem "filler" proeminente. | QRG 5.2.2 (filler como UX ruim); AIB: página "cluttered ... hard to find the main information" prejudica. | QRG 5.2.2, 7.1; AIB | OFICIAL | VALIDADO | todos | LLM sobre texto/DOM + screenshot se disponível. Consegue: ordem do conteúdo, enrolação inicial. Não consegue: percepção visual real sem renderizar. | médio | Low (QRG) |
| S4-15 | Anúncios, pop-ups e interstitials não atrapalham o acesso ao conteúdo. | QRG 5.3; STARTER: não deixar ads "overly distracting". | QRG 5.3; STARTER | OFICIAL | VALIDADO | todos; mais em blog/news monetizado | script (presença de interstitial/modal ao carregar) + renderização | médio | Low (QRG 5.3) |
| S4-16 | Afirmações do conteúdo não são exageradas nem enganosas; título/descrição correspondem ao conteúdo. | QRG 5.2.3 ("clearly exaggerated claims" => Low), 4.4/4.5.3 (enganoso/danoso/deceptivo => Lowest); NEWS-POL: prévia não pode prometer o que o artigo não entrega. | QRG 5.2.3, 4.5.3; NEWS-POL | OFICIAL | VALIDADO (Google QRG + política News) | todos | LLM (consistência título vs corpo; promessas). Não consegue: verificar veracidade externa de cada afirmação. | médio | Low a Lowest |
| S4-17 | Datas visíveis refletem publicação/atualização reais; não há data falsa nem "refresh" artificial. | DATAS: "Add a user-visible date"; "Don't specify future dates"; QRG 9.4: "Pages with fake dates that trick readers" => Low/Lowest; NEWS-ART: "Artificially freshening stories goes against Google's guidelines". | DATAS; QRG 9.4; NEWS-ART | OFICIAL | VALIDADO | blog/artigo, news, reviews | script (data visível vs `datePublished`/`dateModified`; consistência) + histórico (Wayback) se disponível. Não consegue: saber se uma atualização foi substantiva sem histórico. | baixo | "Google não garante exibir data"; falsa => Low/Lowest |
| S4-18 | Conteúdo desatualizado está identificado como histórico, ou foi atualizado, quando o propósito exige informação atual. | QRG 9.4: páginas que exigem atualização (contato de empresa, orientação médica) vs. as que não exigem; "Updating a page often does not make a page High Quality". AIF: "keep important information accurate and up to date". | QRG 9.4; AIF; STARTER ("update or remove outdated") | OFICIAL | VALIDADO | blog, docs, e-commerce (preço/estoque), local (horário), news | LLM + datas. Consegue: achar referências a versões/anos antigos, links de produto vencidos. Não consegue: saber o que mudou no mundo desde a escrita. | médio | Low/Lowest se informação desatualizada pode causar dano (QRG 9.4) |
| S4-19 | Texto de metadados (title, description, alt, structured data) também é exato e útil, inclusive quando gerado por IA. | IA-G: a mesma revisão vale "para title elements, meta descriptions, structured data, image alt text". | IA-G | OFICIAL | VALIDADO | todos | script (extrai) + LLM (compara com corpo) | baixo | "none stated" |
| S4-20 | Marcação estruturada reflete o que está visível na página (conteúdo marcado também aparece). | AIB: "making sure that all the content in your markup is also visible on your web page"; ART-SD: violações "may take manual action". | AIB; ART-SD | OFICIAL | VALIDADO | todos com structured data | script | baixo | manual action / inelegibilidade a rich results |

### 2.2 Spam e abuso de conteúdo (todos os sites)

| id | critério | por quê | fontes | tipo | status | aplica-se a | como detectar | custo | severidade declarada |
|---|---|---|---|---|---|---|---|---|---|
| S4-21 | Não há grande volume de páginas geradas (IA ou outra automação) sem valor agregado, nem variações de consulta em escala. | SPAM scaled content abuse: "creating large amounts of unoriginal content that provides little to no value"; QRG 4.6.5 ("no matter how it's created"); AIF: páginas para variações de consulta podem violar. | SPAM; QRG 4.6.5; IA-G; AIF; BING-GEO (Bing: "Large-scale content generated without oversight, quality control, or editorial review") | OFICIAL (Google) + PRÁTICA (relato do texto Bing) | VALIDADO (Google documenta o próprio comportamento; Bing converge, via relato secundário) | todos; mais em blog/e-commerce/local/programmatic | script (amostra de URLs de sitemap: similaridade de template, repetição) + LLM sobre amostra. Consegue: detectar texto padronizado com troca de variável. Não consegue: provar origem (IA ou humano), nem intenção; QRG manda julgar "after looking at several pages". | alto (amostragem de várias páginas) | "may rank lower or not appear"; manual action; Lowest (QRG) |
| S4-22 | Conteúdo não é copiado/raspado, parafraseado ou "costurado" de outras páginas sem valor agregado. | SPAM scraped content; QRG 4.6.6 (Lowest se "all or almost all" é copiado/parafraseado/embutido sem esforço); 5.2.1 (Low se "much of" o MC). | SPAM; QRG 4.6.6, 4.6.7; BING-2020 | OFICIAL + PRÁTICA | VALIDADO | todos | script/busca: frases entre aspas no buscador (QRG 4.6.7 descreve o método) | médio-alto | Lowest/Low; BING-2020: "may not add value" |
| S4-23 | Em páginas de afiliado/comparação, há valor original (teste próprio, comparação, preço), e não só descrições do comerciante. | SPAM thin affiliate: "reuse product descriptions and reviews from the merchant without adding original value"; QRG 5.2.1: listas "best" baseadas em reviews existentes. | SPAM; QRG 5.2.1; EC-REV | OFICIAL | VALIDADO | e-commerce, blog de reviews | LLM. Consegue: reconhecer descrição de fabricante e ausência de evidência própria. Não consegue: saber se o teste ocorreu. | médio | rebaixamento/remoção; Low (QRG) |
| S4-24 | Páginas de terceiros hospedadas não existem principalmente para aproveitar a reputação do domínio (site reputation abuse). | SPAM; QRG 4.6.4. Exceções explícitas: syndication de notícias, UGC, colunas editoriais, afiliados bem integrados. | SPAM; QRG 4.6.4 | OFICIAL | VALIDADO | news, blogs grandes, sites com seção de parceiros | LLM. Consegue: detectar seção fora do tema do site. Não consegue: saber a relação comercial. | médio | EEE: avaliado à parte; fora do EEE: manual action; Search Console notifica |
| S4-25 | Domínio expirado não foi reaproveitado para conteúdo sem relação com o histórico. | SPAM expired domain abuse; QRG 4.6.3. | SPAM; QRG 4.6.3 | OFICIAL | VALIDADO | todos | histórico de domínio (Wayback/WHOIS) | médio | demotion/manual action; Lowest |
| S4-26 | Sem doorway pages: páginas quase iguais por cidade/consulta que levam ao mesmo destino. | SPAM doorway abuse: "city-specific pages that all lead to one destination". | SPAM | OFICIAL | VALIDADO (fonte única Google, é política da própria plataforma) | local, e-commerce, SaaS (páginas "alternativa a X") | script (clusters de URLs similares) + LLM | médio-alto | demotion/removal |
| S4-27 | Sem texto/links ocultos e sem cloaking (conteúdo diferente para bot e usuário). | SPAM hidden text e cloaking. Aceitos: abas, acordeões, texto só para leitor de tela. | SPAM; QRG 4.5.4 (MC deliberadamente obscurecido) | OFICIAL | VALIDADO | todos | script (comparar HTML com UA de bot vs. navegador renderizado; CSS de ocultação) | médio | manual action / remoção |
| S4-28 | Sem keyword stuffing nem texto sem sentido repleto de palavras-chave. | SPAM: "filling a web page with keywords or numbers"; Bing renomeou seção para "Keyword Stuffing and Artificially Engineered Language" (BING-GEO). | SPAM; BING-GEO | OFICIAL + PRÁTICA | VALIDADO (Google) | todos | LLM/script (repetição anormal) | baixo | rebaixamento |
| S4-29 | Sem prompt injection ou manipulação de IA no conteúdo (texto escondido dirigido a modelos). | Bing adicionou seção "Prompt Injection and AI Manipulation"; relaciona-se a SPAM hidden text. | BING-GEO | PRÁTICA (relato secundário do texto oficial Bing; texto primário não carregou) | FONTE ÚNICA | todos (GEO) | script (texto oculto/instruções a LLM no HTML) | baixo | "may be excluded from indexing" (relato) |

### 2.3 Sistemas de ranking e o que implicam para conteúdo

| id | critério | por quê | fontes | tipo | status | aplica-se a | como detectar | custo | severidade declarada |
|---|---|---|---|---|---|---|---|---|---|
| S4-30 | Quando o tema pede conteúdo novo ("query deserves freshness"), há data e atualização recente. | Sistema Freshness. | RANK; BING-HOW ("Generally, Bing prefers fresh content") | OFICIAL | VALIDADO (Google e Bing) | news, e-commerce, docs de produto, blog tipo "melhores de ano" | script (datas) + LLM (o tema depende de atualidade?) | baixo | "may rank lower" por consulta |
| S4-31 | Conteúdo original é a fonte primária e distingue-se de quem apenas cita. | Sistema "original content": favorece quem origina. | RANK; BING-HOW ("Originality and ownership transparency") | OFICIAL | VALIDADO | news, blog, pesquisa | LLM + checagem de frases; canonical/rel em syndication | médio | "ahead of those who merely cite it" |
| S4-32 | Reviews têm análise original de especialista, não só resumo de terceiros. | Sistema Reviews. | RANK; EC-REV | OFICIAL | VALIDADO | e-commerce, reviews | LLM (ver S4-40) | médio | rebaixamento implícito; nada mais declarado |
| S4-33 | Há no máximo 2 resultados do mesmo site em top; conteúdo duplicado interno é evitado. | Site diversity e Deduplication. | RANK | OFICIAL | FONTE ÚNICA (Google, própria plataforma) | todos | script (similaridade entre páginas do mesmo site) | médio | resultado deduplicado |
| S4-34 | Domínio não depende de "exact match" de consulta para ganhar crédito. | Exact match domain: "we don't give too much credit". | RANK | OFICIAL | VALIDADO | todos (informativo) | script (domínio vs. consulta) | baixo | crédito limitado |
| S4-35 | Conteúdo longo é estruturado em seções autoexplicativas (passagens avaliáveis individualmente). | Passage ranking avalia seções de uma página. Contradição aparente com AIF: não é preciso "quebrar em pedaços" para IA. | RANK; AIF | OFICIAL | CONTESTADO internamente: RANK diz que seções são avaliadas, AIF diz que não há requisito de chunking; reconciliação provável: organização natural basta, sem formato especial (inferência, não afirmado) | todos | LLM (headings claros, parágrafos temáticos) | baixo | none stated |

### 2.4 Conteúdo para IA/GEO no lado do conteúdo (só o que é qualidade; técnica fica em outra trilha)

| id | critério | por quê | fontes | tipo | status | aplica-se a | como detectar | custo | severidade declarada |
|---|---|---|---|---|---|---|---|---|---|
| S4-36 | Conteúdo é "non-commodity": ponto de vista, experiência ou dado próprio, em vez de lugar-comum. | AIF/AIB. | AIF; AIB | OFICIAL | FONTE ÚNICA documental (Google, repetido em dois posts, mesma origem) | todos | LLM (julgamento subjetivo; ver limites) | médio | "none stated" |
| S4-37 | Não é necessário llms.txt, markup ou texto especial para IA no Google; não tratar como critério de conteúdo. | AIF: "You don't need to create new machine readable files, AI text files, markup, or Markdown"; "no requirement to break your content into tiny pieces". | AIF | OFICIAL | FONTE ÚNICA (Google sobre si mesmo; Bing e outros mecanismos não cobertos aqui) | todos | n/a (registro de ausência de requisito) | n/a | none |
| S4-38 | Conteúdo inclui imagens e vídeos de qualidade que sustentam o texto. | AIB: "high-quality images and videos on your pages" para buscas multimodais. | AIB | OFICIAL | FONTE ÚNICA | todos | script (presença/alt) + LLM (relevância) | baixo | none stated |

### 2.5 Específicos de tipo (os que não cabem em "todos")

Ids de S4-39 em diante; ver as sub-seções por tipo na seção 3 para o contexto. Cada linha tem coluna "aplica-se a" restrita.

| id | critério | por quê | fontes | tipo | status | aplica-se a | como detectar | custo | severidade declarada |
|---|---|---|---|---|---|---|---|---|---|
| S4-39 | Páginas de produto/categoria têm conteúdo útil próprio; categorias vazias recebem `noindex` ou 404. | EC-URL: "Avoid linking to, or indexing, pages without useful content"; QRG 5.2.1 (reformatar descrição do fabricante = baixo esforço). | EC-URL; QRG 5.2.1 | OFICIAL | VALIDADO (Google) para vazias; unicidade de descrição NÃO endereçada em EC-SD | e-commerce | script (conteúdo duplicado entre produtos, página vazia, status) + LLM (descrição útil?) | médio | none stated; Low no QRG |
| S4-40 | Reviews de produto: evidência de uso próprio (fotos, áudio), medições, comparação com alternativas, prós e contras, links para vendedores, qualidade acima de tamanho. | EC-REV lista 15 recomendações ("focus on the quality and originality of your reviews, not the length"). | EC-REV; RANK (Reviews system); QRG 3.4 (conflito de interesse) | OFICIAL | VALIDADO | e-commerce, blog de reviews | LLM. Consegue: checar presença de elementos (medições, prós/contras, imagens). Não consegue: confirmar que as medições/fotos são reais. | médio | none stated; rebaixamento pelo sistema Reviews |
| S4-41 | Variantes de produto têm URL própria; canônico omite parâmetro opcional; paginação usa URL única, canônico próprio e sem fragmentos. | EC-URL; EC-PAG. | EC-URL; EC-PAG | OFICIAL | VALIDADO | e-commerce | script | baixo-médio | none stated (rastreabilidade/duplicação) |
| S4-42 | Todos os produtos a indexar são alcançáveis por links `<a href>` (não só busca interna/JS) ou por sitemap/feed. | EC-EST: "It's strongly recommended to link to all products that you wish indexed". | EC-EST; EC-PAG | OFICIAL | VALIDADO | e-commerce (rastreio, fronteira com outra trilha) | script (crawl) | médio-alto em sites grandes: amostrar | none stated; risco de não descoberta |
| S4-43 | Marcação Product/ProductGroup/Organization/BreadcrumbList coerente com a página (recomendada, não obrigatória). | EC-SD. | EC-SD | OFICIAL | VALIDADO | e-commerce | script | baixo | elegibilidade a experiências de shopping |
| S4-44 | Loja: informações de atendimento, devolução, pagamento seguro e contato visíveis. | QRG 3.4, 5.5: loja com contato insuficiente => Low. | QRG 3.4, 4.5.1, 5.5 | OFICIAL | FONTE ÚNICA (QRG) | e-commerce | script + LLM | baixo | Low |
| S4-45 | Negócio local: perfil completo e exato (endereço, horário, categoria, atributos); relevância, distância e proeminência (links, volume e nota de avaliações). | LOCAL-GBP: "mainly based on relevance, distance, and popularity"; "Businesses with complete and accurate info are more likely to show up". | LOCAL-GBP | OFICIAL | FONTE ÚNICA (Google sobre si mesmo) | local business | dono (Perfil da Empresa) para completude; externo apenas via Maps/SERP. Distância não é controlável. | alto (precisa de acesso ao perfil) | "more likely to show up" |
| S4-46 | Site local: NAP (nome, endereço, telefone) no site coerente com a marcação; `LocalBusiness` (subtipo mais específico), `name` e `address` obrigatórios; horário no formato esperado. | LOCAL-SD: "most specific LocalBusiness sub-type possible"; markup deve refletir a página. Consistência NAP entre fontes NÃO é regra documentada. | LOCAL-SD; STARTER (localização nos títulos) | OFICIAL | VALIDADO (para marcação); consistência entre diretórios: NÃO VERIFICADO | local business | script | baixo | inelegível a rich results se violar |
| S4-47 | Local: páginas por localidade têm conteúdo único (sem doorway). | SPAM doorway ("city-specific pages"). | SPAM | OFICIAL | VALIDADO | local business | script + LLM | médio | demotion |
| S4-48 | News: datas e bylines claros; informação sobre autores, publicação, publisher, empresa e contato. | NEWS-POL transparência; NEWS-ART: uma data visível entre título e corpo, `datePublished`/`dateModified`, `author.url` para página que identifique o autor. | NEWS-POL; NEWS-ART; ART-SD; DATAS | OFICIAL | VALIDADO | news | script | baixo | removido de superfícies News; inelegibilidade em casos repetidos/egrégios; manual action |
| S4-49 | News/conteúdo patrocinado: anúncios não excedem o conteúdo; patrocínio divulgado; patrocinado não se disfarça de editorial. | NEWS-POL: "Advertising and other paid promotional material ... shouldn't exceed your content". | NEWS-POL | OFICIAL | FONTE ÚNICA (política de superfície News) | news | LLM/script | baixo-médio | remoção de News |
| S4-50 | News/artigo: título coerente com `<title>`, sem data no título, `<h1>`, imagem principal relevante e marcada. | NEWS-ART. | NEWS-ART | OFICIAL | FONTE ÚNICA (limites numéricos de título são específicos de News, não regra geral de Search) | news | script | baixo | none stated |
| S4-51 | Opinião e editorial identificados como tal; conteúdo YMYL de notícia exige rigor. | QRG 7.4 (exemplo de opinião rotulada) e 2.3 (notícia = YMYL em muitos casos). | QRG 2.3, 7.4 | OFICIAL | FONTE ÚNICA (QRG, exemplos) | news | LLM | baixo | n/a |
| S4-52 | Portfólio/site pessoal: contato mínimo e identidade do dono visíveis (um e-mail ou link social pode bastar em tema não-YMYL). | QRG 5.5: "For personal websites ... an email address or social media link alone may be sufficient." | QRG 5.5, 2.5.2, 3.3.5 | OFICIAL | FONTE ÚNICA | portfolio-personal | script | baixo | Low se insuficiente em tema que exige confiança |
| S4-53 | Portfólio: demonstra talento/habilidade com evidência (projetos reais, resultados, trabalho próprio) em vez de afirmações vagas. | QRG 2.2 (propósito "demonstrate a personal talent or skill"), 3.2 (talent or skill), 7.1. | QRG 2.2, 3.2, 7.1 | OFICIAL | FONTE ÚNICA | portfolio-personal | LLM. Consegue: ver se projetos têm detalhe, links, imagens. Não consegue: validar autoria ou qualidade técnica real do trabalho. | médio | n/a |
| S4-54 | Ausência de reputação externa não é penalizada em site pequeno ou pessoal. | QRG 3.3.5: ausência "is not indicative of high or low quality". | QRG 3.3.5, 7.2 | OFICIAL | FONTE ÚNICA | portfolio-personal, local pequeno | n/a | n/a | n/a (anti-critério: não marcar como falha) |
| S4-55 | Docs/SaaS: nenhuma regra oficial de busca específica; aplicar S4-02, S4-04, S4-09, S4-18 (exatidão, atualidade, exemplos reais) ao propósito "ajudar a fazer uma tarefa". | STARTER: sem guia para docs; QRG: o tipo não determina a nota, o propósito sim. Habilidade importa para how-to (QRG 3.2). | QRG 2.2, 3.2, 9.4; STARTER | OFICIAL | NÃO VERIFICADO como critério específico (inferência a partir de critérios gerais) | docs, SaaS | LLM + script (versões, datas) | médio | none stated |
| S4-56 | SaaS/produto: páginas de comparação ("X vs Y", "alternativas") têm valor verdadeiro, sem viés oculto e sem escala vazia. | SPAM scaled/doorway; QRG 3.4 conflito de interesse ("reviews" do próprio fabricante são menos confiáveis). | QRG 3.4; SPAM | OFICIAL | VALIDADO como princípio; aplicação a SaaS é inferência | SaaS | LLM (viés declarado vs. oculto) | médio | Low/rebaixamento |
| S4-57 | Bing: qualidade e credibilidade (propósito, usabilidade, apresentação, reputação por links, nível de discurso, distorção fato/opinião, originalidade/transparência de propriedade). | BING-HOW. | BING-HOW; BING-2020 | OFICIAL + PRÁTICA | VALIDADO (documentação própria do Bing) | todos | LLM + script | médio | "removed or deprioritized" para páginas sem valor |
| S4-58 | Bing: IA em escala sem supervisão editorial pode ser excluída do índice; o foco é supervisão, não a origem da máquina. | BING-GEO (relato do texto novo, 2026-02). | BING-GEO | PRÁTICA (secundário) | FONTE ÚNICA; mudança recente | todos | LLM + script (como S4-21) | alto | "may be excluded from indexing" (relato) |
| S4-59 | Bing: engajamento do usuário (clique, tempo, retorno ao Bing, reformulação) e velocidade de carga entram no ranking. | BING-HOW. | BING-HOW | OFICIAL | FONTE ÚNICA (Bing sobre si) | todos | dono (Bing Webmaster) / não detectável externamente | n/a | peso relativo "may vary" |

Total de critérios: 59 (S4-01 a S4-59). Destes, 5 têm status FONTE ÚNICA com fonte PRÁTICA ou relato secundário (S4-29, S4-58, e partes de S4-21/S4-22/S4-28 que usam relato do Bing; o lado Google desses é OFICIAL).

## 3. Sub-seção por tipo de site

Princípio geral do QRG (2.2): "The type of page does not determine the PQ rating—you have to understand the purpose of the page to determine the rating." Todos os tipos têm páginas Highest e Lowest. O que muda é qual E-E-A-T o propósito exige (QRG 3.4: "ask yourself what would make the content creator a trustworthy source in that context").

### 3.1 Blog / artigos
- Critérios que se aplicam: S4-01 a S4-10, S4-14, S4-15, S4-17, S4-18, S4-21, S4-22, S4-30, S4-31, S4-36, S4-38.
- Específicos: byline e `author` (ART-SD: `author.name` só o nome, `author.url` para página que identifique o autor, um entry por autor, todos os autores visíveis também na marcação); `datePublished`/`dateModified` consistentes com a data visível (DATAS).
- O que o LLM consegue: originalidade aparente, profundidade, estrutura, linguagem de experiência de primeira mão, enrolação ("filler", QRG 5.2.2), consistência título-corpo, divulgação de IA.
- O que não consegue: checar que a experiência é real, fatos de nicho, se o texto é copiado sem busca externa, e se a atualização foi substantiva.
- Alerta: HC não impõe tamanho; QRG 3.2: qualidade em "all lengths".

### 3.2 E-commerce
- Aplicam-se: S4-12, S4-16, S4-23, S4-32, S4-39 a S4-44, e gerais de originalidade/spam.
- Específicos: reviews (EC-REV, 15 práticas), estrutura de URL, variantes, paginação, links `<a href>` (EC-URL, EC-PAG, EC-EST); marcação Product (EC-SD); Trust = pagamento seguro e atendimento (QRG 3.4, 5.5).
- LLM consegue: ver se a descrição é genérica/do fabricante, se há prós/contras, medições, comparação, e se a política/contato está visível.
- Não consegue: confirmar que o teste de review ocorreu, preço/estoque reais, funcionamento do carrinho sem interação (QRG 3.2 manda "put at least one product in the cart"), reputação real da loja.
- Lacuna: a página "where ecommerce content can appear" (404) e unicidade de descrição de produto: EC-SD não trata.

### 3.3 Negócio local
- Aplicam-se: S4-45 a S4-47, S4-26, S4-13, S4-06.
- Ranking local do Google: relevância, distância, proeminência (LOCAL-GBP). Parte relevante é do Perfil da Empresa, não do site, e "There's no way to request or pay for a better local ranking".
- Site: `LocalBusiness` com `name`/`address` obrigatórios; `telephone`, `url`, `geo` ≥5 casas, horários (LOCAL-SD); localização nos títulos (STARTER).
- LLM consegue: coerência do NAP no site, conteúdo único por localidade, existência de horário/serviços/preços.
- Não consegue: distância, volume/nota de avaliações, links de proeminência, completude do Perfil (precisa de dono ou Maps).
- QRG 3.3.5: pouca presença online de pequeno negócio local não é negativa.

### 3.4 Documentação
- Sem diretriz oficial de busca específica (STARTER: nenhuma; nenhuma página dedicada encontrada). Critérios herdados: S4-02, S4-04 (exemplos reais), S4-09, S4-10 (habilidade: "how-to ... by a skilled plumber", QRG 7.1), S4-14, S4-18 (versões obsoletas), S4-55.
- LLM consegue: completude de passos, código/comandos coerentes entre si, exemplos, menção de versão, links quebrados via script.
- Não consegue: executar e verificar se os exemplos funcionam; saber a versão atual do produto.

### 3.5 Portfólio / pessoal
- Aplicam-se: S4-01, S4-04, S4-05, S4-52 a S4-54, S4-09, S4-15.
- QRG: contato por e-mail ou link social "may be sufficient" em site pessoal não-YMYL; reputação inexistente é neutra; propósito "demonstrate a personal talent or skill".
- LLM consegue: clareza de quem é a pessoa, projetos com evidência, texto específico vs. genérico.
- Não consegue: validar autoria do trabalho ou experiência alegada; reputação externa.
- Nota: um "currículo/PDF" ou páginas de pessoas têm rigor de confiança baixo, a menos que o tema seja YMYL.

### 3.6 News
- Aplicam-se: S4-17, S4-24, S4-30, S4-31, S4-48 a S4-51, S4-16.
- NEWS-POL: datas, bylines, info de autores/publicação/publisher/empresa/contato; anúncios não excedem conteúdo; patrocínio divulgado; sem conteúdo enganoso na prévia; consequências: remoção de superfícies News, inelegibilidade, manual action; conteúdo inelegível ainda pode aparecer na Search normal.
- NEWS-ART: datas, bylines, título, imagem, dados estruturados (`headline`, `image`, `datePublished`, `dateModified`, `isAccessibleForFree`, `author.url`).
- Sistemas: Original content, Freshness, Reliable information, Local news (RANK).
- LLM consegue: presença de byline/data/divulgação, clareza opinião vs. reportagem, título vs. corpo.
- Não consegue: verificar apuração, fontes primárias, correções ou independência editorial.
- Contexto: um relato terciário afirma que o Google deixou de aceitar submissões no Publisher Center em 2024-04-25; não confirmado em página oficial (NÃO VERIFICADO).

### 3.7 SaaS / produto
- Sem guia oficial específico. Aplicam-se: S4-12, S4-16, S4-18, S4-26, S4-55, S4-56, S4-06, S4-36.
- Cuidado com páginas "alternativa a X"/"X vs Y" em escala (doorway/scaled, S4-21, S4-26) e com autoavaliação em tom de review (conflito de interesse, QRG 3.4).
- Páginas de preço/segurança/contato servem à confiança em sites que pedem senha ou pagamento (QRG 4.5.1: sites que pedem senhas ou transações devem ter contato extenso).
- LLM consegue: claims exagerados, consistência de planos/preços na própria página, presença de prova (estudos de caso com detalhe).
- Não consegue: verificar métricas de clientes, certificações, nem o funcionamento real do produto.

## 4. O que um LLM pode e não pode julgar (síntese)

Fundamento: LLM-JUDGE (Thomas et al., Bing, 2023, revisado 2024) mostra que LLMs rotulam relevância tão bem quanto avaliadores humanos terceirizados, mas o próprio estudo avisa que o resultado depende da redação do prompt e que o gold depende de feedback real de usuários. O estudo trata de relevância, NÃO de E-E-A-T nem de qualidade editorial. Uma busca por estudos que validem LLM contra raters em E-E-A-T não achou nenhum (ver seção 6). Portanto, o julgamento por LLM de qualidade é NÃO VERIFICADO em termos de confiabilidade; recomenda-se tratar como indicador com evidência citada, não como nota.

| Natureza do julgamento | LLM lendo a página consegue | LLM lendo só a página não consegue |
|---|---|---|
| Observável no texto/HTML | byline, datas, contato, divulgação, estrutura, genérico vs. específico, erros de escrita, promessas do título, claims exagerados, ads/filler no DOM | n/a |
| Interpretativo | propósito aparente, profundidade, tom de experiência, conflito de interesse aparente | intenção real, se a experiência é real |
| Dependente de fora da página | n/a (só com buscas) | originalidade global, reputação, consenso especializado em temas novos, fatos de nicho, comparação com o SERP real, histórico de datas |
| Dependente de dono/plataforma | n/a | proeminência local, engajamento (Bing), manual actions, completude do Perfil |

Riscos específicos: viés de fluência (texto bem escrito parece especialista), confiança excessiva ao "verificar" fatos que não conhece, e incapacidade de distinguir texto de IA de texto humano de forma confiável (nenhuma fonte lida afirma que isso seja detectável; QRG diz que o uso de IA, por si só, não define a qualidade).

## 5. Contradições e mudanças recentes

- **E-E-A-T é fator de ranking?** HC: "E-E-A-T itself isn't a specific ranking factor, using a mix of factors that can identify content with good E-E-A-T is useful" e STARTER confirmam que não é fator direto; o QRG coloca Trust no centro, mas HC e IA-G dizem que os ratings dos raters "don't directly influence ranking". Tratar E-E-A-T como lente de avaliação, nunca como score.
- **Helpful content system:** introduzido como "Helpful Content Update" em 2022; segundo RANK, "became part of our core ranking systems" em março de 2024 (aposentado como sistema separado). Panda (2015) e Penguin (2016) também foram incorporados ao núcleo (RANK).
- **IA:** Google (IA-G, FAQ de 2023/02) não proíbe IA; proíbe automação sem valor. Bing mudou em 2026 (BING-GEO, 2026-02-27): antes tratava conteúdo gerado por máquina como "malicious", agora mira conteúdo em escala sem "oversight, quality control, or editorial review" e nomeia GEO. Relato secundário, texto primário não carregou.
- **QRG:** versão lida é de 2026-12-10; seções 4.6.5, 4.6.6, 5.2.2 (filler) e 9.4 (conteúdo desatualizado) citam explicitamente IA generativa e atualização. Não comparei com versões anteriores; mudanças de redação entre versões: NÃO VERIFICADO.
- **Passage ranking vs. "não fatie para IA":** ver S4-35.
- **Site reputation abuse:** política inclui tratamento diferente no EEE (ranqueadas à parte) e fora (manual action) (SPAM). Data de entrada em vigor não lida nas páginas; NÃO VERIFICADO.
- **Rel next/prev:** EC-PAG afirma que o Google não usa mais `rel="next"` e `rel="prev"` (sem data).
- **Datas:** DATAS recomenda data visível e estruturada coerentes; NEWS-ART acrescenta limites específicos de título (10 caracteres, 2 a 22 palavras, <110 em structured data), que são do fluxo News, não de Search geral.

## 6. Recomendações populares sem respaldo encontrado

Busquei nas fontes lidas (HC, IA-G, SPAM, RANK, AIF, AIB, STARTER, QRG completo em texto via grep, EC-*, LOCAL-*, NEWS-*, BING-HOW) e fiz buscas em português/inglês sobre Bing e LLM-as-judge:
- **Contagem mínima de palavras / tamanho ideal:** nenhuma ocorrência de "word count" no QRG (grep: 0); QRG 3.2 diz que qualidade existe em "all lengths"; EC-REV diz "not the length". Sem respaldo.
- **Densidade de palavra-chave:** "keyword density" ausente no QRG (grep: 0); SPAM só condena "keyword stuffing". Sem número-alvo.
- **Bio de autor obrigatória:** HC pergunta se é "self-evident" quem é o autor, mas NEWS-POL admite que bylines podem não existir em linhas editoriais específicas (relato SEJ da política) e QRG 5.5 aceita alias/anonimato com razão. Não é requisito universal.
- **"E-E-A-T score" / pontuação E-E-A-T:** HC diz que não é fator específico.
- **llms.txt, chunking e markup especial para IA:** AIF diz que não são necessários (Google). Sobre outros motores (Bing, assistentes): NÃO VERIFICADO nesta trilha.
- **Atualizar datas/"republicar" para parecer fresco:** NEWS-ART e QRG 9.4 condenam; QRG: "Updating a page often does not make a page High Quality".
- **Backlinks e "autoridade de domínio" como requisito de qualidade de conteúdo:** RANK cita link analysis/PageRank, BING-HOW cita reputação por links, mas nenhuma fonte lida define um número ou métrica de "domain authority". Fora do escopo desta trilha; deixar para trilha de links.
- **Detectores de IA como critério:** nenhuma fonte oficial lida recomenda; IA-G e QRG tratam a qualidade, não a origem.
- **Estudos que validam LLM como avaliador de E-E-A-T:** busca ("LLM-as-a-judge evaluating web page quality E-E-A-T ... human raters study") não encontrou. Só LLM-JUDGE para relevância.

## 7. Lacunas

- Texto primário das Bing Webmaster Guidelines (página JS) não obtido; BING-GEO e BING-2020 são relatos secundários. A seção "thin content" do Bing não foi confirmada em fonte primária (BING-HOW fala em "little or no value" sendo removido/deprioritizado).
- Documentação oficial de busca para sites de documentação, SaaS e portfólio: inexistente nas fontes lidas; critérios desses tipos são inferências a partir de critérios gerais e do QRG.
- Seções do QRG não lidas em detalhe: 9.1-9.3 (enciclopédia, erro, fóruns) e exemplos; Needs Met (Partes 2-3).
- Publisher Center/News sitemaps (404 em /specialty/news) e Merchant Center não lidos.
- Páginas Google sem data: HC, IA-G, SPAM, AIF e demais; datas de mudança só inferíveis (HCU 2022 -> 2024-03; AIB 2025-05-21; BING-GEO 2026-02-27; QRG 2026-12-10).
- Não medimos nada; todas as severidades são o que as plataformas dizem, não impacto medido.
- Nenhum estudo de impacto de ranking de E-E-A-T, autoria ou tamanho foi lido nesta trilha; tipo ESTUDO só aparece em LLM-JUDGE (relevância).
- Distância e proeminência local, engajamento Bing e manual actions exigem dados do dono.
