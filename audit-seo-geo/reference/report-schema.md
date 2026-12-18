# `report.json` v3

Run `scripts/scaffold_report.py` first. It writes every check, indicator, popular item and owner item for the selected modes, with `result: null` waiting for you, and prefills non-applicable conditional checks as `na`. Fill the nulls. Never add, remove or rename ids. `scripts/verify_report.py <report.json>` must exit 0 before rendering; each error names a JSON path and a fix.

## Fields

| Field | You write |
|---|---|
| `schema` | `3`, already set |
| `site.name`, `url`, `audited_at`, `language` | set by scaffold |
| `site.profile` | `type`, `ymyl`, `multilingual` set by scaffold; you write `notes`: why this type, in one sentence |
| `site.scope` | sitemap size and how many URLs were opened |
| `site.summary` | 2-4 sentences: site type, the blocker if any, top gap, top strength |
| `modes` | `["seo"]`, `["geo"]` or `["seo","geo"]`, already set. Items of the other mode must not appear |
| `checks` | object keyed by check id; shape below |
| `indicators` | object keyed by indicator id: `signal`, `evidence`, `note` |
| `owner_checklist` | object keyed by id: `note` only. Owner items are for the site owner to confirm, so describe what the owner should open |
| `popular` | same shape as `checks`, for popular practices |
| `actions` | the fixes; shape below |
| `strengths` | `{title, detail, check_ids}`, at least 2 |
| `methodology.notes` | limits of this audit (public signals only, sample size) |

Scores for categories and modes are computed by the renderer from `result`, `score` and the rubric weights. Never write a category score, a mode score or a band.

## Result and score pairs

`checks` and `popular` entries are `{result, score, evidence, note}`.

| `result` | `score` |
|---|---|
| `pass` | `1` |
| `fail` | `0` |
| `partial` | a fraction, `0 < score < 1`, taken from the anchor in `seo.md` / `geo.md` for that check |
| `na` | `null` |
| `unverifiable` | `null` |

- `na` means the profile makes the check irrelevant. Scaffold prefilled these; keep them.
- `unverifiable` means the probe could not run or the signal needs owner access. Name the probe in `evidence[].observed`.
- A conditional check whose `applies_to` excludes `profile.type` must stay `na`.
- GEO inherits access gates from SEO by id (for example `seo_status_http`). They appear once, under their SEO id, and score both modes. Judge them once.

## Indicators

`signal` is `forte`, `moderado`, `fraco` or `nao_avaliado`. No `score` and no `result`. Any signal other than `nao_avaliado` needs at least one evidence item with a `quote`: the exact text from the page that supports the judgment.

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
- `sources` are keys from `reference/sources.json`.
- At most 3 actions with `priority: agora`. Items from `popular` are always `depois`.
- `mode` is the mode whose score the fix improves.

A good action names the target, the change and a check that a command or tool can run:

> title: "Liberar GPTBot e OAI-SearchBot no robots.txt". evidence: `robots.txt`, group `User-agent: GPTBot` has `Disallow: /`. why: "Com o GPTBot bloqueado, o conteúdo não entra nas respostas do ChatGPT" (OAI-BOTS). expected_outcome: "Os dois robôs passam a acessar a home e os projetos." verify_how: "`curl -s https://site/robots.txt`: nenhum `Disallow: /` sob GPTBot ou OAI-SearchBot."

A bad action is vague, has no observation and cannot be verified:

> title: "Melhorar o SEO técnico". why: "É uma boa prática". verify_how: "Conferir se melhorou".

## Language

Write prose in `site.language`. For pt-BR, keep every diacritic (não, página, conteúdo). The verifier rejects ASCII-stripped prose. URLs, code in backticks and ids are exempt.
