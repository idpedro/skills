# Research protocol (shared by every track)

Goal: find out, from evidence, what makes a site good for traditional search (SEO) and for AI-generated answers (GEO), and how each criterion can be evaluated. The result will become an audit specification. We are not auditing any site.

## Blindness rules
- Do NOT read anything under the earlier research folder except this file and your own output file, nor `~/.agents/skills/`, nor any `*-workspace/` folder. Earlier material is unvalidated and must not shape this round.
- Do not test or cite specific live websites as examples. Work from documentation, specs and studies only.
- Do not start from a list of "known myths" or "known good practices". Let the sources tell you. If a commonly repeated recommendation has no support, record that as a finding with what you searched.

## Evidence rules
- Each claim gets one status:
  - VALIDADO (two or more independent sources agree, OR the owning platform documents its own behaviour, e.g. Google on Googlebot);
  - FONTE ÚNICA;
  - CONTESTADO (sources disagree: cite both sides);
  - NÃO VERIFICADO.
- Each claim also gets a source type:
  - OFICIAL (the platform's own docs or spec);
  - ESTUDO (peer-reviewed or primary-data study with method described);
  - PRÁTICA (practitioner write-up).

  PRÁTICA alone can never make a claim VALIDADO.
- Separate what a platform says it does from what was measured.
- Note dates. Mark anything deprecated or changed, with when it changed.
- Cite the exact URL for every claim. Quote short key sentences in the original language.
- Prefer the primary page over any summary of it.

## Output format (Markdown, written in Brazilian Portuguese with correct accents)
1. **Escopo coberto:** the list of source pages/sections you actually read, so coverage is auditable. Include sections you deliberately skipped and why.
2. **Critérios:** one table row per evaluable criterion, with these columns:
   - `id` (track prefix + number)
   - `critério` (what to verify, phrased as a testable condition)
   - `por quê` (the mechanism or stated reason)
   - `fontes`
   - `tipo de fonte`
   - `status`
   - `aplica-se a` (all sites / blog-article / e-commerce / local business / docs / portfolio-personal / news / multilingual / JS-heavy …)
   - `como detectar` (script on public HTML/HTTP / LLM judgement on page content / only with owner tools such as Search Console or Bing Webmaster / not detectable externally)
   - `custo` (baixo/médio/alto, in fetches or tokens)
   - `severidade declarada` (what the source says happens if it fails, e.g. "not indexed", "not eligible for X", "may rank lower", "none stated")
3. **Contradições e mudanças recentes.**
4. **Recomendações populares sem respaldo encontrado:** include what you searched.
5. **Lacunas:** what you could not verify.
