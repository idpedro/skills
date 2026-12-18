# Maintaining this skill

Read this only when changing the rubric, the scripts or the template. The runtime steps never need it.

## Source of truth

Every check comes from the spec `research/audit-seo-geo/criteria-spec.md` in the source repository (2026-12-18, pt-BR). The spec was built blind: six research tracks, then two independent verifiers that re-fetched each claim at its source, then a synthesis. Its notes and verifications are in `research/audit-seo-geo/notes/`.

A check carries `spec_ids`. Its tier decides how it enters the report:

| Spec tier | In the skill |
|---|---|
| Núcleo, with exclusion/ineligibility severity | scored, `exclusion: true`, weight 8–10 |
| Núcleo | scored, weight 4–7 |
| Núcleo (se aplicável), Condicional | scored when `applies_to` / `applies_when` match the profile, weight 1–3 (or 8–10 for exclusion) |
| detection L (LLM judgement) | indicator: a signal plus a quote, never scored |
| Só dono | owner checklist |
| Sem respaldo | "Práticas populares": its own gauge, outside the mode scores |

## Changing a criterion

1. Find the criterion in the spec, or add it to the spec first, with a source and a status.
2. A criterion moves tiers only with new evidence, recorded in the spec. Two independent sources, or the platform documenting its own behaviour, make it VALIDADO. Practitioner write-ups alone never do.
3. Edit `reference/rubric.json` (labels in pt-BR, `spec_ids`, `sources`), then the check's anchor and "Evidence:" line in the `reference/seo-checks-*.md` file of its category, `seo-conditional.md` or `reference/geo.md`.
4. If the evidence is missing, extend `scripts/collect.py` test-first. Plant the case in `tests/fixture_site.py`, and keep `evidence.md` ≤ 20 KB, because the auditing agent reads it in full.

## Layout

- `SKILL.md`: the steps and the judgement essentials (always loaded).
- `reference/seo.md`, `geo.md`, `popular.md`: loaded per mode. Profile rules, anchors and evidence locations. SEO anchors live in `seo-checks-crawl.md` and `seo-checks-page.md` (one file per category group, each small enough for one read), and `seo-conditional.md` holds those gated by a rare feature or a site type; put a new check in the file of its category.
- `reference/rubric.json`, `sources.json`: machine data. Category weights, check weights, flags, labels, source URLs.
- `scripts/collect.py`: the evidence. `scaffold_report.py`: the skeleton per mode and profile. `verify_report.py`: the 10-rule gate. `render_report.py`: Lighthouse-style scoring, the HTML and the handoff prompt.
- `assets/report.css`: the layout, built only from the design tokens in its `:root` block. Those tokens are the owner's site design system, so keep them.
- `tests/`: offline tests with a local fixture site. `evals/`: end-to-end cases.

## Before shipping any change

1. Run `python3 -m unittest discover -s tests`. It must pass, and it needs no network.
2. Run the cases in `evals/` with at least two models:
   - `fixture-seo-geo-defects` measures recall of planted defects and guards against false positives. Start the site with `python3 tests/serve_fixture.py 8765`.
   - The other cases check mode isolation and real-site output. Grade each run with `python3 tests/grade_eval.py <run_dir> <case>`.
3. Keep a held-out site of a type never used for tuning. A change that improves the tuning sites but not the held-out one is overfitting.
4. When two runs disagree on facts (bot status, canonicals, duplicates), fix the collector. When they disagree on judgement, sharpen the anchor.

## Guardrails

- Change the evidence or the anchor to move a score; a score is never tuned to match another run.
- A criterion comes from the spec, never from one reference site.
- When collection is wrong, fix `collect.py` first and then rescore; the wording comes after.
