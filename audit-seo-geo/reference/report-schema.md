# `report.json` v3

Run `scripts/scaffold_report.py` first. It writes every check, indicator, popular item and owner item for the selected modes, with `result: null` waiting for you, and prefills non-applicable conditional checks as `na`. Indicators that do not apply to the profile are left out. Site features go in `--features` as a comma list, `multilingual` included (`--features multilingual,has_video`); that also sets `site.profile.multilingual`. `--ymyl` stays a separate flag. Fill the nulls with `scripts/fill_report.py` (below). Never add, remove or rename ids. `scripts/verify_report.py <report.json>` must exit 0 before rendering; each error names a JSON path and a fix.

## Re-running the scaffold

If the profile, the features or the modes change, run `scaffold_report.py` again with the new flags. When `report.json` already exists it is merged, not overwritten:

- every entry whose id still exists keeps what you wrote (result, score, evidence, note, signal), and so do `actions`, `strengths`, `methodology`, `site.summary`, `site.scope` and `site.profile.notes`;
- new ids are added empty, and a check that the old profile had prefilled `na` and the new one makes applicable is reopened (`result: null`);
- a check that the new profile rules out is prefilled `na` with the usual "Não se aplica ao perfil …" note, replacing any earlier result;
- ids that no longer apply (another mode, an indicator outside the profile) are dropped.

It prints one line: `kept N, added N, gated N, dropped N`. Pass `--fresh` to start over from an empty skeleton.

## Read-only hints

Keys that start with `_` are hints for you. `verify_report.py` and `render_report.py` ignore them, and `fill_report.py` never writes them. Each check carries one:

```json
"seo_status_http": {"result": null, "score": null, "evidence": [], "note": "",
                    "_rubric": {"weight": 10, "exclusion": true, "category": "seo_acesso",
                                "sources": ["G-TECH", "G-HTTP", "G-RATE", "G-404"]}}
```

Use it to judge the heavy checks first: `exclusion: true` caps the mode at 49 on a fail, and weight 8 or more needs an action on fail or partial. `sources` are the rubric's source keys for that check: cite them in the action that fixes it. Popular items carry `_rubric: {weight, sources}`. Owner items carry `_rubric: {label, how}`, where `how` is the path the owner should open; write your `note` from it. The rubric stays the source of truth; if a hint disagrees with it (an old report, a changed rubric), the verifier warns and re-running the scaffold refreshes it.

## Filling with `fill_report.py`

Write what you judged into one patch file shaped like `report.json`, holding only the fields you are setting, then:

```
python3 scripts/fill_report.py <audit>/report.json patch.json
python3 scripts/fill_report.py <audit>/report.json --patch-stdin < patch.json
```

- `checks`, `indicators`, `popular` and `owner_checklist` take an object keyed by id or a list of objects with `"id"`. Each entry is merged into the existing one.
- `actions` is a list, or an object keyed by action id. An item whose `id` exists is merged into it, a new `id` is appended. To remove an action, send `"actions": {"a2": null}`; `"actions": []` removes them all.
- Other objects (`site`, `site.profile`, `methodology`) merge key by key. Scalars and other lists (`evidence`, `strengths`, `check_ids`, `methodology.notes`) replace the old value.
- `result` of `pass`, `fail`, `na` or `unverifiable` without a `score` gets the matching score (1, 0, null, null). `partial` needs its own score.
- An id that is not in `report.json` stops the run with exit 2 and writes nothing. The message names the section the id belongs to (`pop_…` sent under `checks` → "belongs to popular"), or the mode it belongs to when that mode is not in the report, or near matches.
- Otherwise the merged report is written and verified. Warnings and real errors print as in `verify_report.py`. Work not done yet prints apart, in a `Pending` block: results and signals still null, and failed or partial checks of weight 8 or more that no action lists yet (id, weight, result). The last line reads `pending: N checks, M actions — not final until verify passes`.
- Exit codes: `0` when the report verifies or only pending work is left; `1` when there are real errors (fix them with another patch); `2` when the patch was not applied. `--strict` returns `verify_report.py`'s code instead, so pending work fails too.
- `verify_report.py` stays strict: it exits 0 only when nothing is pending. Run it before rendering.

You can fill in several patches (access checks, then content, then actions), or in one. A checks-only first patch exits 0 with the actions it still needs listed under `Pending`.

List the source keys with their titles (`KEY — title`), all of them or the ones the rubric cites for one mode:

```
python3 scripts/fill_report.py --list-sources [--mode seo|geo]
```

```json
{
  "site": {"summary": "Portfólio rastreável; o robots.txt bloqueia o GPTBot.", "profile": {"notes": "Portfólio pessoal com projetos."}},
  "checks": {
    "seo_status_http": {"result": "pass", "evidence": [{"url": "https://site/", "observed": "200 após 1 redirecionamento"}], "note": "Todas as páginas da amostra respondem 200."},
    "seo_canonical": {"result": "partial", "score": 0.5, "evidence": [{"url": "https://site/blog/", "observed": "canonical aponta para https://site/"}], "note": "Duas de quatro páginas apontam o canonical para a home."}
  },
  "indicators": [{"id": "ind_substancia", "signal": "moderado", "evidence": [{"url": "https://site/projetos/a", "quote": "Reduzi o build de 12 para 4 minutos."}], "note": "Resultados concretos em poucos projetos."}],
  "actions": [{"id": "a1", "mode": "seo", "title": "Corrigir o canonical do blog", "check_ids": ["seo_canonical"], "priority": "agora", "effort": "baixo"}]
}
```

## Fields

| Field | You write |
|---|---|
| `schema` | `3`, already set |
| `site.name`, `url`, `audited_at`, `language` | set by scaffold |
| `site.profile` | `type`, `ymyl`, `multilingual`, `features` set by scaffold (`multilingual` comes from `--features multilingual`); you write `notes`: why this type, in one sentence |
| `site.scope` | sitemap size and how many URLs were opened |
| `site.summary` | 2-4 sentences: site type, the blocker if any, top gap, top strength |
| `modes` | `["seo"]`, `["geo"]` or `["seo","geo"]`, already set. Items of the other mode must not appear |
| `checks` | object keyed by check id; shape below |
| `indicators` | object keyed by indicator id: `signal`, `evidence`, `note` |
| `owner_checklist` | object keyed by id: `note` only. Owner items are for the site owner to confirm, so describe what the owner should open (`_rubric.how`). An empty note is a warning |
| `popular` | same shape as `checks`, for popular practices |
| `actions` | the fixes; shape below |
| `strengths` | `{title, detail, check_ids}`, at least 2 |
| `methodology.notes` | limits of this audit (public signals only, sample size) |

Scores for categories and modes are computed by the renderer from `result`, `score` and the rubric weights. Never write a category score, a mode score or a band. A score shows 100 only when every scored check passes; a partial or failed check caps it at 99, and a failed exclusion check at 49.

## Result and score pairs

`checks` and `popular` entries are `{result, score, evidence, note}`.

| `result` | `score` |
|---|---|
| `pass` | `1` |
| `fail` | `0` |
| `partial` | a fraction, `0 < score < 1`, taken from the check's anchor (`seo-checks-*.md`, `seo-conditional.md` or `geo.md`) |
| `na` | `null` |
| `unverifiable` | `null` |

- `na` means the profile makes the check irrelevant. Scaffold prefilled these; keep them. You may also set `na` on a check the profile turned on when the site has nothing for it to judge (for example `geo_data_visivel` when no sampled page is time-sensitive); write why in `note`. An applicable check marked `na` with an empty note is a warning.
- `unverifiable` means the probe could not run or the signal needs owner access. Name the probe in `evidence[].observed`.
- A conditional check whose `applies_to` excludes `profile.type` must stay `na`.
- GEO inherits access gates from SEO by id (for example `seo_status_http`). They appear once, under their SEO id, and score both modes. Judge them once.

## Indicators

Only indicators that apply to the profile are in the skeleton, and only those are required. `signal` is `forte`, `moderado`, `fraco` or `nao_avaliado`. No `score` and no `result`. Any signal other than `nao_avaliado` needs at least one evidence item with a `quote`: the exact text from the page that supports the judgment.

## Evidence items

Every `result` except `na` needs at least one item.

- Fetched page: `{"url": "https://...", "observed": "what you saw there"}`.
- Probe without a page: `{"observed": "robots.txt, GPTBot group: Disallow: /"}` naming the probe.
- Indicator: `{"url": "...", "quote": "exact text"}`.
- `observed` states a value (status code, count, header, tag), not a verdict. "200 after 1 hop" is evidence; "looks fine" is not.
- Use the URL where the value was observed, so a reader can reproduce it.

## Actions

```json
{"id": "a1", "mode": "geo", "title": "", "check_ids": ["geo_ai_bots"],
 "evidence": [{"url": "", "observed": ""}], "why": "", "sources": ["OAI-BOTS"],
 "expected_outcome": "", "effort": "baixo|medio|alto", "priority": "agora|depois",
 "verify_how": ""}
```

- `check_ids` list failing or partial checks only. Any failing or partial check with weight 8 or more needs an action.
- `sources` are keys from `reference/sources.json`. Start from the `_rubric.sources` of the checks the action fixes; `fill_report.py --list-sources [--mode seo|geo]` lists every key with its title. An unknown key is an error that suggests valid keys for that action.
- At most 3 actions with `priority: agora`. Items from `popular` are always `depois`.
- `mode` is the mode whose score the fix improves: `seo` or `geo`. Use `both` only in a report with both modes, when `check_ids` hold checks of both modes or an inherited GEO gate (a `seo_` id that GEO inherits, such as `seo_status_http`). The report shows a `both` action once, tagged "SEO + GEO". Otherwise `both` is an error.

A good action names the target, the change and a check that a command or tool can run:

> title: "Liberar GPTBot e OAI-SearchBot no robots.txt". evidence: `robots.txt`, group `User-agent: GPTBot` has `Disallow: /`. why: "Com o GPTBot bloqueado, o conteúdo não entra nas respostas do ChatGPT" (OAI-BOTS). expected_outcome: "Os dois robôs passam a acessar a home e os projetos." verify_how: "`curl -s https://site/robots.txt`: nenhum `Disallow: /` sob GPTBot ou OAI-SearchBot."

A bad action is vague, has no observation and cannot be verified:

> title: "Melhorar o SEO técnico". why: "É uma boa prática". verify_how: "Conferir se melhorou".

## Language

Write prose in `site.language`. For pt-BR, keep every diacritic (não, página, conteúdo). The verifier rejects ASCII-stripped prose. URLs, paths, code in backticks, ids and text in double quotes are exempt, and so are language codes such as `ja` or `it` when the context shows they are codes (next to idioma, locale, hreflang or versão, in a list of codes, or in capitals).
