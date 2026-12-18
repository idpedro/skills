# skills

Agent skills I write and use. Each folder at the root is one skill: a `SKILL.md` plus the scripts and reference files it loads. They follow the open Agent Skills format, so they work with any coding agent that reads `SKILL.md` folders (Claude Code, Codex, OpenCode, Cursor and others), not only one harness.

| Skill | What it does |
|---|---|
| [`audit-seo-geo`](audit-seo-geo/) | Audits a website's SEO (Google and Bing) and GEO (AI answers: AI Overviews, ChatGPT, Claude, Perplexity, Copilot) from public evidence, and writes an HTML report with a 0–100 score per mode and a fix-it prompt for the site owner's agent. |

## Install

Clone the repo and link the skill into the folder your agent reads skills from:

```sh
git clone https://github.com/idpedro/skills.git
ln -s "$PWD/skills/audit-seo-geo" ~/.claude/skills/audit-seo-geo   # Claude Code
ln -s "$PWD/skills/audit-seo-geo" ~/.agents/skills/audit-seo-geo   # harnesses using the shared location
```

Copying the folder works too. A symlink lets `git pull` update it in place.

## audit-seo-geo

Ask your agent things like "audit the SEO of example.com", "how does this site show up in ChatGPT?" or "analisa o SEO e o GEO desse site". The skill then:

1. picks the mode (SEO, GEO or both) from the question;
2. collects evidence with `scripts/collect.py`: HTTP status, robots.txt per crawler, sitemaps, canonicals, hreflang, structured data, mobile parity, and AI-crawler access for OpenAI, Anthropic, Perplexity, Google, Bing, Apple, Meta and Amazon;
3. profiles the site (blog, e-commerce, docs, SaaS, local business…), so only the checks that apply to it are scored;
4. scores each check against an anchor in `reference/`, citing the evidence and a primary source;
5. checks the report with `scripts/verify_report.py` before rendering it.

The output is a self-contained HTML file with no external requests. It has:

- a Lighthouse-style gauge per mode, where a failed exclusion check, such as a stray noindex or a blocked crawler, caps the score at 49;
- up to three ranked actions to do first;
- a separate, low-weight section for popular practices without strong evidence (llms.txt, FAQ markup for AI, and others), because people ask about them;
- an owner checklist for what only Search Console or analytics can show;
- a prompt the owner pastes into their own coding agent, written without assuming any stack.

GEO mode measures whether AI engines can reach and cite the site. It does not measure how often they actually cite it, which needs prompt tracking over time; `reference/prompt-tracking.md` explains how to do that.

The findings are written in the language of your question, Brazilian Portuguese by default. The page template is in Portuguese.

### Requirements

- Python 3.10+, standard library only.
- Optional: [Playwright](https://playwright.dev/python/), to compare raw and rendered HTML on JavaScript-heavy sites.
- Optional: a `CRUX_API_KEY` environment variable, for real-user Core Web Vitals from the Chrome UX Report.

### Where the criteria come from

Every scored check maps to a criterion in [`research/audit-seo-geo/criteria-spec.md`](research/audit-seo-geo/criteria-spec.md) (in Portuguese). The research was run blind: six tracks read primary sources (Google Search Central, Bing, OpenAI, Anthropic, Perplexity, schema.org, web.dev and peer-reviewed GEO studies) without seeing the earlier version of the skill. Two independent verifiers then re-fetched each claim at its source. Claims that only one source backed, or that the verifiers could not confirm, stayed out of the score. The notes and verifications are in [`research/audit-seo-geo/notes/`](research/audit-seo-geo/notes/).

### Development

```sh
cd audit-seo-geo
python3 -m unittest discover -s tests   # offline, about 15 s
```

`evals/` has end-to-end cases. One of them runs against a local site with planted defects, started with `python3 tests/serve_fixture.py 8765`. Grade a run with `python3 tests/grade_eval.py <run_dir> <case>`. `MAINTAINING.md` covers how to change criteria and what to check before shipping.

## License

[MIT](LICENSE). The fonts embedded in reports (Onest, Geist Mono) are under the SIL Open Font License; see `audit-seo-geo/assets/fonts/NOTICE.txt`.
