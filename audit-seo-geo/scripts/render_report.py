#!/usr/bin/env python3
"""Render report.json v3 into report.html + metodologia.html (self-contained, pt-BR UI).

Scoring (Lighthouse-like, design-v3):
  category = round(100 * sum(weight * score) / sum(weight)) over checks with a numeric score, shown as 100
  only when every scored check passes (a partial or failed check caps the display at 99);
  a failed exclusion check caps its category and its mode at scale.exclusion_cap (49) and flags the mode "Bloqueio";
  mode = weighted mean of its category scores (category weights from the rubric);
  coverage = scored weight / applicable weight; below scale.provisional_coverage the score is provisional;
  popular practices use the same formula but never enter a mode score.

Before writing, runs scripts/verify_report.py (when present) and refuses to render if it fails.

Usage:
  python3 render_report.py <audit>/report.json --out <audit>/report.html
  python3 render_report.py report.json --out report.html --rubric reference/rubric.json --sources reference/sources.json
  python3 render_report.py report.json --out report.html --skip-verify      # tests only
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RUBRIC = SKILL_DIR / "reference" / "rubric.json"
DEFAULT_SOURCES = SKILL_DIR / "reference" / "sources.json"
VERIFY = SKILL_DIR / "scripts" / "verify_report.py"
CSS_PATH = SKILL_DIR / "assets" / "report.css"
FONTS_DIR = SKILL_DIR / "assets" / "fonts"

MODES = ("seo", "geo")
RESULTS = ("fail", "partial", "pass", "na", "unverifiable")
RESULT_LABEL = {
    "fail": "Falhou", "partial": "Parcial", "pass": "Passou",
    "na": "Não se aplica", "unverifiable": "Não verificável",
}
RESULT_OPEN = {"fail", "partial"}
SIGNAL_LABEL = {"forte": "Forte", "moderado": "Moderado", "fraco": "Fraco", "nao_avaliado": "Não avaliado"}
SIGNAL_LEVEL = {"forte": 3, "moderado": 2, "fraco": 1, "nao_avaliado": 0}
EFFORT_LABEL = {"baixo": "baixo", "medio": "médio", "alto": "alto"}
TIER_LABEL = {"core": "Núcleo", "core_if_applicable": "Núcleo (se aplicável)", "conditional": "Condicional"}
SITE_TYPE_LABEL = {
    "blog": "Blog", "ecommerce": "E-commerce", "local": "Negócio local", "docs": "Documentação",
    "portfolio": "Portfólio", "news": "Notícias", "saas": "SaaS", "institucional": "Institucional",
}
BAND_SLUG = {"ruim": "ruim", "precisa melhorar": "melhorar", "bom": "bom"}
DEFAULT_SCALE = {"max": 100, "bands": [[0, 49, "ruim"], [50, 89, "precisa melhorar"], [90, 100, "bom"]],
                 "provisional_coverage": 0.7, "exclusion_cap": 49}

ICONS = {
    "radar": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12 19 5"/>',
    "book": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19a2 2 0 0 1 2-2h13"/>',
    "arrow_left": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "external": '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
    "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
    "check": '<path d="m4 12 5 5L20 6"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
}

# result markers: the shape carries the meaning, colour only reinforces it
MARKERS = {
    "fail": '<path d="M12 4 21 19H3z" class="mk-fill"/>',
    "partial": '<rect x="5" y="5" width="14" height="14" rx="1.5" class="mk-fill"/>',
    "pass": '<circle cx="12" cy="12" r="8" class="mk-fill"/>',
    "na": '<path d="M6 12h12" class="mk-line"/>',
    "unverifiable": '<circle cx="12" cy="12" r="7.5" class="mk-dash"/>',
}


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def rich(value) -> str:
    """Escape, then render `code` spans and line breaks."""
    text = esc(value)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text.replace("\n", "<br>")


def safe_url(url) -> str | None:
    url = str(url or "").strip()
    return url if re.match(r"^https?://", url, re.I) else None


def ext_link(url, text_html: str, cls: str = "") -> str:
    link = safe_url(url)
    cls_attr = f' class="{cls}"' if cls else ""
    if not link:
        return f"<span{cls_attr}>{text_html}</span>"
    return f'<a{cls_attr} href="{esc(link)}" rel="noopener noreferrer" target="_blank">{text_html}</a>'


def icon(name: str, cls: str = "ico") -> str:
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def marker(result: str) -> str:
    return (f'<svg class="mk mk-{esc(result)}" viewBox="0 0 24 24" aria-hidden="true">'
            f'{MARKERS.get(result, MARKERS["unverifiable"])}</svg>')


def half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def pct(x) -> str:
    return "—" if x is None else f"{half_up(x * 100)}%"


def slug(text) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", str(text).lower()).strip("-")


def band_for(score, bands) -> str | None:
    if score is None:
        return None
    for lo, hi, name in bands:
        if lo <= score <= hi:
            return name
    return bands[-1][2] if score > bands[-1][1] else bands[0][2]


def band_slug(name) -> str:
    return BAND_SLUG.get(name or "", "none")


def normalize_sources(data) -> dict:
    """Accept {key: {...}}, {"sources": {...}} or [{"key": ..., ...}]."""
    if isinstance(data, dict) and isinstance(data.get("sources"), (dict, list)):
        data = data["sources"]
    out: dict = {}
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, dict):
                out[k] = v
            elif isinstance(v, str):
                out[k] = {"url": v}
    elif isinstance(data, list):
        for v in data:
            if isinstance(v, dict) and v.get("key"):
                out[v["key"]] = v
    return out


def applicable(item: dict, profile: dict) -> bool:
    """Same rule as verify_report.py: applies_when names a required feature; applies_to holds
    "all", the site type, or the flags ymyl / multilingual."""
    feats = set(profile.get("features") or [])
    feats |= {flag for flag in ("ymyl", "multilingual") if profile.get(flag)}
    when = item.get("applies_when")
    if when and when not in feats:
        return False
    at = item.get("applies_to") or ["all"]
    if "all" in at or profile.get("type") in at:
        return True
    return any(flag in feats and flag in at for flag in ("ymyl", "multilingual"))


def popular_mode(item: dict) -> str | None:
    if item.get("mode") in MODES:
        return item["mode"]
    prefixes = {s.split("-")[0].lower() for s in item.get("spec_ids", [])}
    return next(iter(prefixes)) if len(prefixes) == 1 and next(iter(prefixes)) in MODES else None


def selected_modes(report: dict, rubric: dict) -> list[str]:
    modes = report.get("modes") or []
    if isinstance(modes, str):
        modes = ["seo", "geo"] if modes == "both" else [modes]
    return [m for m in MODES if m in modes and m in rubric.get("modes", {})]


# ---------------------------------------------------------------------------
# scoring
# ---------------------------------------------------------------------------

def check_defs(rubric: dict) -> dict:
    defs = {}
    for mode, m in rubric.get("modes", {}).items():
        for cat in m.get("categories", []):
            for c in cat.get("checks", []):
                if c.get("kind") != "inherited":
                    defs[c["id"]] = {**c, "_mode": mode, "_category": cat["id"]}
    return defs


def numeric(result: str, raw) -> float | None:
    if result == "pass":
        return 1.0
    if result == "fail":
        return 0.0
    if result == "partial":
        try:
            return min(1.0, max(0.0, float(raw)))
        except (TypeError, ValueError):
            return None
    return None


def resolve_item(defn: dict, entry: dict | None, profile: dict) -> dict:
    entry = entry or {}
    result = str(entry.get("result") or "").strip().lower()
    missing = not entry
    if result not in RESULTS:
        result = "unverifiable"
    if not applicable(defn, profile):
        result = "na"
    return {
        "id": defn["id"], "label": defn.get("label", defn["id"]), "what": defn.get("what", ""),
        "weight": int(defn.get("weight", 1) or 1), "exclusion": bool(defn.get("exclusion")),
        "tier": defn.get("tier", ""), "sources": list(defn.get("sources", [])),
        "spec_ids": list(defn.get("spec_ids", [])), "result": result,
        "score": numeric(result, entry.get("score")),
        "evidence": [e for e in entry.get("evidence") or [] if isinstance(e, dict)],
        "note": entry.get("note") or ("Ausente no relatório." if missing else ""),
        "why_not_scored": defn.get("why_not_scored", ""),
    }


def weighted(items: list[dict]):
    scored = [c for c in items if c["score"] is not None]
    total = sum(c["weight"] for c in scored)
    if not total:
        return None
    return 100 * sum(c["weight"] * c["score"] for c in scored) / total


def display_score(raw, items: list[dict]) -> int | None:
    """Round half up, but show 100 only when every scored item fully passes; otherwise at most 99."""
    if raw is None:
        return None
    score = half_up(raw)
    if score >= 100 and any(c["score"] is not None and c["score"] < 1 for c in items):
        return 99
    return score


def coverage(items: list[dict]):
    applicable_w = sum(c["weight"] for c in items if c["result"] != "na")
    scored_w = sum(c["weight"] for c in items if c["result"] != "na" and c["score"] is not None)
    return (scored_w / applicable_w) if applicable_w else None


def compute(report: dict, rubric: dict) -> dict:
    scale = {**DEFAULT_SCALE, **(rubric.get("scale") or {})}
    bands, cap = scale["bands"], scale["exclusion_cap"]
    site = report.get("site") or {}
    profile = site.get("profile") or {}
    entries = report.get("checks") or {}
    defs = check_defs(rubric)
    modes = selected_modes(report, rubric)
    out_modes = {}
    for mode in modes:
        mdef = rubric["modes"][mode]
        cats, flat = [], []
        for cat in mdef.get("categories", []):
            items = []
            for c in cat.get("checks", []):
                inherited = c.get("kind") == "inherited"
                defn = defs.get(c["id"]) if inherited else {**c, "_mode": mode}
                if not defn:
                    continue
                item = resolve_item(defn, entries.get(c["id"]), profile)
                item.update(inherited=inherited, mode=mode, category_id=cat["id"],
                            category_name=cat.get("name", cat["id"]), from_mode=defn.get("_mode", mode))
                items.append(item)
            raw = weighted(items)
            raw_i = display_score(raw, items)
            capped = any(i["exclusion"] and i["result"] == "fail" for i in items)
            score = None if raw_i is None else (min(raw_i, cap) if capped else raw_i)
            cats.append({
                "id": cat["id"], "name": cat.get("name", cat["id"]), "description": cat.get("description", ""),
                "weight": float(cat.get("weight", 1) or 1), "raw_score": raw_i, "score": score,
                "capped": capped, "band": band_for(score, bands), "coverage": coverage(items), "checks": items,
            })
            flat.extend(items)
        scored_cats = [c for c in cats if c["score"] is not None]
        tw = sum(c["weight"] for c in scored_cats)
        mraw = display_score(sum(c["weight"] * c["score"] for c in scored_cats) / tw, flat) if tw else None
        cov = coverage(flat)
        blocking = [i for i in flat if i["exclusion"] and i["result"] == "fail"]
        mscore = min(mraw, cap) if (blocking and mraw is not None) else mraw
        out_modes[mode] = {
            "id": mode, "name": mdef.get("name", mode.upper()), "description": mdef.get("description", ""),
            "scope_label": mdef.get("scope_label", ""),
            "score": mscore, "raw_score": mraw, "band": band_for(mscore, bands), "coverage": cov,
            "provisional": cov is not None and cov < scale["provisional_coverage"],
            "blocked": bool(blocking), "blocking": blocking, "categories": cats, "checks": flat,
        }
    # popular practices: own gauge, never in a mode score
    pop_entries = report.get("popular") or {}
    pop_items = []
    for p in (rubric.get("popular") or {}).get("checks", []):
        pm = popular_mode(p)
        if pm is not None and pm not in modes:
            continue
        item = resolve_item(p, pop_entries.get(p["id"]), profile)
        item["mode"] = pm
        pop_items.append(item)
    praw = weighted(pop_items)
    pscore = display_score(praw, pop_items)
    popular = {"name": (rubric.get("popular") or {}).get("name", "Práticas populares"),
               "score": pscore, "band": band_for(pscore, bands), "coverage": coverage(pop_items), "checks": pop_items}
    # indicators and owner checklist: no score
    ind_entries = report.get("indicators") or {}
    indicators, owner = {}, {}
    for mode in modes:
        indicators[mode] = []
        for d in (rubric.get("indicators") or {}).get(mode, []):
            if not applicable(d, profile):
                continue
            e = ind_entries.get(d["id"]) or {}
            sig = e.get("signal") if e.get("signal") in SIGNAL_LABEL else "nao_avaliado"
            indicators[mode].append({**d, "signal": sig, "note": e.get("note", ""),
                                     "evidence": [x for x in e.get("evidence") or [] if isinstance(x, dict)]})
        owner[mode] = [d for d in (rubric.get("owner_checklist") or {}).get(mode, []) if applicable(d, profile)]
    actions = [a for a in report.get("actions") or []
               if isinstance(a, dict) and (a.get("mode") in modes or a.get("mode") not in MODES)]
    return {
        "scale": scale, "site": site, "profile": profile, "modes_selected": modes, "modes": out_modes,
        "popular": popular, "indicators": indicators, "owner": owner, "defs": defs,
        "agora": [a for a in actions if a.get("priority") == "agora"],
        "depois": [a for a in actions if a.get("priority") != "agora"],
        "strengths": [s for s in report.get("strengths") or [] if isinstance(s, dict)],
        "notes": (report.get("methodology") or {}).get("notes") or [],
    }


# ---------------------------------------------------------------------------
# handoff prompt (deterministic, no LLM)
# ---------------------------------------------------------------------------

PROMPT_TEXT = {
    "pt": {
        "intro": ("Você vai trabalhar no código do site {url}. Em {date} fiz uma auditoria externa de {modes} "
                  "a partir de sinais públicos: o HTML servido, o robots.txt, o sitemap e os cabeçalhos HTTP. "
                  "Não tive acesso ao código, ao Search Console nem à hospedagem."),
        "step1": "PASSO 1: descubra a stack antes de editar",
        "step1_lead": "Antes de alterar qualquer arquivo, descubra e me reporte:",
        "step1_items": [
            "o framework e a versão;",
            "onde são gerados o <head> e os metadados (title, description, canonical, hreflang, JSON-LD);",
            "onde são gerados o robots.txt, o sitemap e os redirecionamentos;",
            "se as páginas são renderizadas no servidor (SSR), geradas no build (SSG) ou só no navegador (CSR);",
            "a configuração de hospedagem e CDN (headers, redirects, cache).",
        ],
        "step1_stop": "Pare aí e espere minha confirmação antes de editar.",
        "step2": "PASSO 2: itens a corrigir, em ordem de prioridade",
        "none": "Nenhum item pendente nesta auditoria.",
        "head": "[{n}] {title} ({mode} · prioridade {priority} · esforço {effort})",
        "observed": "Observado:", "target": "Estado esperado:", "why": "Por quê:", "source": "Fonte:",
        "verify": "Como verificar:",
        "step3": "PASSO 3: regras",
        "rules": [
            "Altere só o necessário para os itens acima; não refatore o resto.",
            'Não mexa nos itens de "Práticas populares"{pop} a menos que eu peça: eles não entram na nota.',
            "Depois de cada item, rode a verificação indicada e me diga se passou ou falhou, com a saída do comando.",
        ],
        "and": " e ",
    },
    "en": {
        "intro": ("You will work on the code of {url}. On {date} I ran an external {modes} audit from public "
                  "signals: the served HTML, robots.txt, the sitemap and the HTTP headers. I had no access to the "
                  "code, Search Console or the hosting."),
        "step1": "STEP 1: discover the stack before editing",
        "step1_lead": "Before changing any file, find out and report back:",
        "step1_items": [
            "the framework and its version;",
            "where the <head> and the metadata are produced (title, description, canonical, hreflang, JSON-LD);",
            "where robots.txt, the sitemap and the redirects are produced;",
            "whether pages are server-rendered (SSR), built ahead (SSG) or rendered only in the browser (CSR);",
            "the hosting and CDN configuration (headers, redirects, cache).",
        ],
        "step1_stop": "Stop there and wait for my confirmation before editing.",
        "step2": "STEP 2: items to fix, in priority order",
        "none": "No pending items in this audit.",
        "head": "[{n}] {title} ({mode} · priority {priority} · effort {effort})",
        "observed": "Observed:", "target": "Target state:", "why": "Why:", "source": "Source:",
        "verify": "How to verify:",
        "step3": "STEP 3: rules",
        "rules": [
            "Change only what the items above need; do not refactor anything else.",
            'Leave the "Práticas populares" (popular practices) items{pop} alone unless I ask: they are not scored.',
            "After each item, run its verification and tell me whether it passed or failed, with the command output.",
        ],
        "and": " and ",
    },
}


def prompt_lang(report: dict) -> str:
    lang = str((report.get("site") or {}).get("language") or "pt-BR").lower()
    return "en" if lang.startswith("en") else "pt"


def handoff_prompt(report: dict, model: dict, sources: dict) -> str:
    t = PROMPT_TEXT[prompt_lang(report)]
    site = model["site"]
    mode_names = t["and"].join(model["modes"][m]["name"] for m in model["modes_selected"]) or "SEO"
    lines = [t["intro"].format(url=site.get("url", ""), date=site.get("audited_at", ""), modes=mode_names), ""]
    lines += [t["step1"], t["step1_lead"]]
    lines += [f"{i}. {item}" for i, item in enumerate(t["step1_items"], 1)]
    lines += [t["step1_stop"], "", t["step2"]]
    actions = model["agora"] + model["depois"]
    if not actions:
        lines.append(t["none"])
    for n, a in enumerate(actions, 1):
        mode = action_mode_name(a, model) or str(a.get("mode") or "").upper()
        lines += ["", t["head"].format(n=n, title=a.get("title", ""), mode=mode,
                                       priority=a.get("priority") or "depois",
                                       effort=EFFORT_LABEL.get(a.get("effort"), a.get("effort") or "—"))]
        lines.append(t["observed"])
        for e in a.get("evidence") or []:
            if isinstance(e, dict):
                where = e.get("url") or ""
                lines.append(f"- {where}: {e.get('observed', '')}" if where else f"- {e.get('observed', '')}")
        lines.append(f"{t['target']} {a.get('expected_outcome', '')}")
        lines.append(f"{t['why']} {a.get('why', '')}")
        for key in a.get("sources") or []:
            s = sources.get(key) or {}
            lines.append(f"{t['source']} {s.get('title') or key} ({s['url']})" if s.get("url") else f"{t['source']} {key}")
        lines.append(f"{t['verify']} {a.get('verify_how', '')}")
    pop_labels = [p["label"] for p in model["popular"]["checks"]]
    pop = f" ({', '.join(pop_labels)})" if pop_labels else ""
    lines += ["", t["step3"]]
    lines += [f"- {r.format(pop=pop)}" for r in t["rules"]]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# HTML pieces
# ---------------------------------------------------------------------------

def gauge(score, band, name: str, kind: str, size: int = 120, sub: str = "") -> str:
    """Ring gauge. The wrapper carries role=img + aria-label; the SVG and the digits are decorative."""
    stroke = {"mode": 8, "cat": 7, "pop": 6}.get(kind, 7)
    half = size / 2
    r = half - stroke / 2 - 1
    c = 2 * math.pi * r
    frac = 0 if score is None else max(0, min(100, score)) / 100
    alt = f"{name}: sem nota" if score is None else f"{name}: {score} de 100, {band}"
    if sub:
        alt += f", {sub}"
    arc = ""
    if frac > 0:
        arc = (f'<circle class="gauge-arc" cx="{half}" cy="{half}" r="{r:.2f}" stroke-width="{stroke}" '
               f'stroke-dasharray="{c * frac:.2f} {c:.2f}" transform="rotate(-90 {half} {half})"/>')
    return (
        f'<div class="gauge gauge-{kind} band-{band_slug(band)}" role="img" aria-label="{esc(alt)}">'
        f'<svg class="gauge-svg" viewBox="0 0 {size} {size}" aria-hidden="true">'
        f'<circle class="gauge-track" cx="{half}" cy="{half}" r="{r:.2f}" stroke-width="{stroke}"/>{arc}</svg>'
        f'<span class="gauge-value{" d3" if score == 100 else ""}" aria-hidden="true">{"—" if score is None else score}</span></div>'
    )


def source_links(keys, sources: dict, cls: str = "src-list") -> str:
    if not keys:
        return ""
    out = []
    for key in keys:
        s = sources.get(key) or {}
        kind = f'<span class="src-type">{esc(s["type"])}</span>' if s.get("type") else ""
        if safe_url(s.get("url")):
            out.append(f'<li>{ext_link(s["url"], kind + "<span>" + esc(s.get("title") or key) + "\u2060" + icon("external", "ico ico-ext") + "</span>")}</li>')
        else:
            out.append(f'<li><span class="src-nolink">{kind}<span>{esc(key)}</span></span></li>')
    return f'<ul class="{cls}">{"".join(out)}</ul>'


def evidence_list(evidence: list[dict], quote: bool = False) -> str:
    if not evidence:
        return ""
    rows = []
    for e in evidence:
        url = e.get("url") or ""
        where = ext_link(url, esc(url), "ev-url") if url else ""
        if quote:
            rows.append(f'<li><blockquote class="ev-quote">{rich(e.get("quote", ""))}</blockquote>{where}</li>')
        else:
            rows.append(f'<li>{where}<span class="ev-obs">{rich(e.get("observed", ""))}</span></li>')
    return f'<ul class="ev-list">{"".join(rows)}</ul>'


def label(text: str) -> str:
    return f'<p class="lbl">{esc(text)}</p>'


def flags_html(mode: dict) -> str:
    out = []
    if mode["blocked"]:
        out.append(f'<span class="flag flag-block">{icon("lock")}Bloqueio</span>')
    if mode["provisional"]:
        out.append('<span class="flag flag-prov">Provisório</span>')
    return f'<p class="flags">{"".join(out)}</p>' if out else ""


def render_topbar(model: dict, method_href: str) -> str:
    links = ['<a href="#notas">Notas</a>', '<a href="#acoes">Ações</a>']
    links += [f'<a href="#modo-{m}">{esc(model["modes"][m]["name"])}</a>' for m in model["modes_selected"]]
    links += ['<a href="#prompt">Prompt</a>']
    return (
        '<header class="topbar"><div class="wrap topbar-in">'
        f'<a class="brand" href="#topo"><span class="brand-mark">{icon("radar")}</span>'
        '<span>auditoria<span class="accent">.</span>seo</span></a>'
        f'<nav class="topnav" aria-label="Seções do relatório">{"".join(links)}'
        f'<a class="nav-method" href="{esc(method_href)}">{icon("book")}<span>Metodologia</span></a></nav>'
        '</div></header>'
    )


def render_hero(model: dict, method_href: str) -> str:
    site, prof = model["site"], model["profile"]
    url = site.get("url", "")
    names = " + ".join(model["modes"][m]["name"] for m in model["modes_selected"])
    chips = [SITE_TYPE_LABEL.get(prof.get("type"), prof.get("type") or "Tipo não informado"),
             "Multilíngue" if prof.get("multilingual") else "Um idioma",
             "YMYL" if prof.get("ymyl") else "Não YMYL"]
    out = ['<section class="wrap hero-wrap" aria-labelledby="titulo"><div class="hero">', '<div class="hero-copy">']
    out.append(f'<p class="eyebrow">Auditoria externa · {esc(names)}</p>')
    out.append(f'<h1 id="titulo">{esc(site.get("name") or url)}</h1>')
    if url:
        out.append(f'<p class="hero-url">{ext_link(url, esc(url))}</p>')
    out.append('<ul class="chips" aria-label="Perfil do site">' + "".join(f"<li>{esc(c)}</li>" for c in chips) + "</ul>")
    if prof.get("notes"):
        out.append(f'<p class="hero-note">{rich(prof["notes"])}</p>')
    out.append('<dl class="hero-meta">')
    out.append(f'<div><dt>Data</dt><dd>{esc(site.get("audited_at", ""))}</dd></div>')
    if site.get("scope"):
        out.append(f'<div><dt>Escopo</dt><dd>{esc(site["scope"])}</dd></div>')
    out.append('</dl></div>')
    out.append(f'<div class="mode-scores n{len(model["modes_selected"])}">')
    for m in model["modes_selected"]:
        mode = model["modes"][m]
        sub = ", ".join(x for x, on in (("bloqueio", mode["blocked"]), ("provisório", mode["provisional"])) if on)
        out.append(f'<a class="mode-score" href="#modo-{m}">')
        out.append(gauge(mode["score"], mode["band"], mode["name"], "mode", 128, sub))
        out.append(f'<div class="mode-score-body"><p class="mode-name">{esc(mode["name"])}</p>'
                   f'<p class="mode-band">{esc(mode["band"] or "sem nota")}</p>'
                   + (f'<p class="mode-scope">{esc(mode["scope_label"])}</p>' if mode["scope_label"] else "")
                   + f'<p class="mode-cov">cobertura {pct(mode["coverage"])}</p>{flags_html(mode)}</div></a>')
    out.append('</div>')
    bands = model["scale"]["bands"]
    legend = "".join(f'<span class="lg lg-{band_slug(n)}">{lo}–{hi} {esc(n)}</span>' for lo, hi, n in bands)
    out.append(f'<p class="hero-legend">{legend}<a href="{esc(method_href)}">Como a nota é calculada</a></p>')
    out.append('</div></section>')
    return "\n".join(out)


def render_categories(model: dict) -> str:
    cap = model["scale"]["exclusion_cap"]
    out = ['<section id="notas" class="wrap section" aria-labelledby="notas-h">',
           '<div class="sec-head"><p class="kicker">Notas</p><h2 id="notas-h">Notas por categoria</h2>'
           '<p class="desc">Cada modo tem a própria nota, nunca somada com a do outro. Uma categoria com uma falha '
           f'que tira a página do índice ou do resultado fica limitada a {cap}, e o modo também.</p></div>']
    for m in model["modes_selected"]:
        mode = model["modes"][m]
        out.append(f'<div class="cat-block"><h3 class="cat-block-h"><span>{esc(mode["name"])}</span>'
                   f'<a href="#modo-{m}">ver auditorias</a></h3><ul class="cat-grid">')
        for cat in mode["categories"]:
            out.append(f'<li class="cat-card{" is-capped" if cat["capped"] else ""}">')
            out.append(gauge(cat["score"], cat["band"], cat["name"], "cat", 64, f"limitada a {cap}" if cat["capped"] else ""))
            out.append(f'<div class="cat-body"><p class="cat-name">{esc(cat["name"])}</p>'
                       f'<p class="cat-meta">peso {half_up(cat["weight"])} · cobertura {pct(cat["coverage"])}</p>')
            if cat["capped"]:
                out.append(f'<p class="flags"><span class="flag flag-block">{icon("lock")}teto {cap}</span><span class="flag flag-prov">sem teto: {cat["raw_score"]}</span></p>')
            out.append('</div></li>')
        out.append('</ul></div>')
    out.append('</section>')
    return "\n".join(out)


def render_summary(model: dict) -> str:
    summary = model["site"].get("summary")
    if not summary:
        return ""
    return ('<section id="resumo" class="wrap section section-tight" aria-labelledby="resumo-h">'
            '<div class="summary"><h2 id="resumo-h" class="kicker">Resumo</h2>'
            f'<p class="summary-text">{rich(summary)}</p></div></section>')


def action_impact(a: dict, model: dict) -> str:
    ids = set(a.get("check_ids") or [])
    hit = [c for m in model["modes"].values() for c in m["checks"] if c["id"] in ids]
    w = max([c["weight"] for c in hit] or [0])
    if any(c["exclusion"] for c in hit) or w >= 8:
        return "alto"
    return "médio" if w >= 4 else "baixo"


def check_anchor(model: dict, mode, cid: str) -> str | None:
    for m in [mode] + [x for x in model["modes_selected"] if x != mode]:
        if m in model["modes"] and any(c["id"] == cid for c in model["modes"][m]["checks"]):
            return f"#check-{m}-{cid}"
    return None


def check_label(model: dict, cid: str) -> str:
    return (model["defs"].get(cid) or {}).get("label", cid)


def action_mode_name(a: dict, model: dict) -> str:
    """Display name of an action's mode; "both" (an action whose checks span SEO and GEO) reads "SEO + GEO"."""
    if a.get("mode") == "both":
        return " + ".join(model["modes"][m]["name"] for m in model["modes_selected"]) or "SEO + GEO"
    return model["modes"].get(a.get("mode"), {}).get("name", "")


def render_action(a: dict, n: int, model: dict, sources: dict, compact: bool = False) -> str:
    mode_name = action_mode_name(a, model)
    effort = EFFORT_LABEL.get(a.get("effort"), a.get("effort") or "—")
    out = [f'<article class="action{" action-compact" if compact else ""}" id="acao-{esc(slug(a.get("id") or n))}">']
    out.append(f'<div class="action-top"><span class="action-n" aria-hidden="true">{n:02d}</span><ul class="tags">')
    if mode_name:
        out.append(f'<li class="tag tag-mode">{esc(mode_name)}</li>')
    out.append(f'<li class="tag">impacto {esc(action_impact(a, model))}</li><li class="tag">esforço {esc(effort)}</li></ul></div>')
    out.append(f'<h3 class="action-title">{rich(a.get("title", ""))}</h3>')
    checks = []
    for cid in a.get("check_ids") or []:
        href = check_anchor(model, a.get("mode"), cid)
        text = esc(check_label(model, cid))
        checks.append(f'<li><a href="{href}">{text}</a></li>' if href else f"<li>{text}</li>")
    if checks:
        out.append(f'<ul class="action-checks" aria-label="Itens da auditoria ligados a esta ação">{"".join(checks)}</ul>')
    out.append('<div class="action-grid"><div class="action-col">')
    out.append(label("Evidência") + evidence_list(a.get("evidence") or []))
    out.append(label("Resultado esperado") + f'<p>{rich(a.get("expected_outcome", ""))}</p>')
    out.append('</div><div class="action-col">')
    out.append(label("Por quê") + f'<p>{rich(a.get("why", ""))}</p>' + source_links(a.get("sources") or [], sources))
    out.append('</div></div>')
    out.append('<div class="verify">' + label("Como verificar") + f'<code>{esc(a.get("verify_how", ""))}</code></div>')
    out.append('</article>')
    return "".join(out)


def render_actions_now(model: dict, sources: dict) -> str:
    out = ['<section id="acoes" class="wrap section" aria-labelledby="acoes-h">',
           '<div class="sec-head"><p class="kicker">Agora</p><h2 id="acoes-h">O que corrigir primeiro</h2>'
           '<p class="desc">No máximo três ações, cada uma com a evidência, a fonte que explica o motivo e um teste '
           'para confirmar a correção.</p></div>']
    if model["agora"]:
        out.append('<div class="actions">')
        out.extend(render_action(a, n, model, sources) for n, a in enumerate(model["agora"], 1))
        out.append('</div>')
    else:
        out.append('<p class="empty">Nenhuma ação urgente nesta auditoria.</p>')
    out.append('</section>')
    return "\n".join(out)


def render_audit_item(c: dict, mode: str, model: dict, sources: dict) -> str:
    meta = [esc(c["category_name"]), f'peso {c["weight"]}']
    if c["exclusion"]:
        meta.append("exclusão")
    if c.get("inherited"):
        meta.append(f'herdado do {esc(model["modes"].get(c["from_mode"], {}).get("name", "SEO"))}')
    score_txt = ""
    if c["result"] == "partial" and c["score"] is not None:
        score_txt = f'<span class="audit-score">{str(round(c["score"], 2)).replace(".", ",")}</span>'
    out = [f'<details class="audit res-{c["result"]}" id="check-{mode}-{esc(c["id"])}">',
           f'<summary>{marker(c["result"])}<span class="audit-head"><span class="audit-label">{rich(c["label"])}</span>']
    if c["note"]:
        out.append(f'<span class="audit-note">{rich(c["note"])}</span>')
    out.append(f'<span class="audit-meta">{" · ".join(meta)}</span></span>{score_txt}{icon("chevron", "ico chev")}</summary>')
    out.append('<div class="audit-body">')
    if c["what"]:
        out.append(label("O que foi checado") + f'<p>{rich(c["what"])}</p>')
    if c["evidence"]:
        out.append(label("Evidência") + evidence_list(c["evidence"]))
    if c["sources"]:
        out.append(label("Fontes") + source_links(c["sources"], sources, "src-list src-inline"))
    if c["spec_ids"]:
        out.append(f'<p class="spec-ids">Critérios {esc(" · ".join(c["spec_ids"]))}</p>')
    out.append('</div></details>')
    return "".join(out)


def render_mode(model: dict, m: str, sources: dict) -> str:
    mode = model["modes"][m]
    cap = model["scale"]["exclusion_cap"]
    out = [f'<section id="modo-{m}" class="wrap section mode-section" aria-labelledby="modo-{m}-h">',
           '<div class="sec-head sec-head-row"><div><p class="kicker">Em detalhe</p>'
           f'<h2 id="modo-{m}-h">{esc(mode["name"])}</h2>']
    if mode["description"]:
        out.append(f'<p class="desc">{rich(mode["description"])}</p>')
    sub = ", ".join(x for x, on in (("bloqueio", mode["blocked"]), ("provisório", mode["provisional"])) if on)
    out.append(f'</div><div class="sec-score">{gauge(mode["score"], mode["band"], mode["name"], "cat", 64, sub)}'
               f'<div><p class="sec-band">{esc(mode["band"] or "sem nota")}</p>'
               + (f'<p class="mode-scope">{esc(mode["scope_label"])}</p>' if mode["scope_label"] else "")
               + f'<p class="cat-meta">cobertura {pct(mode["coverage"])}</p>{flags_html(mode)}</div></div></div>')
    if mode["blocked"]:
        names = ", ".join(esc(c["label"]) for c in mode["blocking"])
        out.append(f'<p class="callout">{icon("lock")}<span><strong>Bloqueio.</strong> Falhou: {names}. '
                   f'Enquanto isso falhar, a categoria e o modo ficam limitados a {cap}, porque o problema tira páginas do índice '
                   'ou do resultado.</span></p>')
    if mode["provisional"]:
        out.append(f'<p class="callout callout-soft"><span><strong>Nota provisória:</strong> só '
                   f'{pct(mode["coverage"])} do peso aplicável foi verificado.</span></p>')
    inherited = [c for c in mode["checks"] if c.get("inherited")]
    if inherited:
        links = ", ".join((f'<a href="#check-seo-{esc(c["id"])}">{esc(c["label"])}</a>' if "seo" in model["modes"]
                           else esc(c["label"])) for c in inherited)
        out.append(f'<p class="inherit-note">Herdados do SEO, com o mesmo resultado: {links}.</p>')
    out.append('<h3 class="sub-h">Auditorias</h3><div class="groups">')
    for res in RESULTS:
        items = [c for c in mode["checks"] if c["result"] == res]
        if not items:
            continue
        opened = " open" if res in RESULT_OPEN else ""
        out.append(f'<details class="group res-{res}"{opened}><summary>{marker(res)}'
                   f'<span class="group-name">{RESULT_LABEL[res]}</span><span class="group-count">{len(items)}</span>'
                   f'{icon("chevron", "ico chev")}</summary><div class="group-body">')
        out.extend(render_audit_item(c, m, model, sources) for c in items)
        out.append('</div></details>')
    out.append('</div>')
    inds = model["indicators"].get(m) or []
    if inds:
        out.append('<h3 class="sub-h">Indicadores (julgamento, sem nota)</h3>'
                   '<p class="sub-desc">Sinais avaliados pela leitura do conteúdo. Mostram uma tendência e a citação que a '
                   'sustenta, e não entram na nota.</p><ul class="ind-list">')
        for i in inds:
            lvl = SIGNAL_LEVEL[i["signal"]]
            bars = "".join(f'<i class="{"on" if k < lvl else ""}"></i>' for k in range(3))
            out.append(f'<li class="ind sig-{esc(i["signal"])}"><div class="ind-head">'
                       f'<p class="ind-label">{rich(i.get("label", i["id"]))}</p>'
                       f'<p class="signal"><span class="signal-bars" aria-hidden="true">{bars}</span>'
                       f'<span>Sinal {SIGNAL_LABEL[i["signal"]].lower()}</span></p></div><div class="ind-body">')
            if i["note"]:
                out.append(f'<p class="ind-note">{rich(i["note"])}</p>')
            out.append(evidence_list(i["evidence"], quote=True))
            out.append(source_links(i.get("sources") or [], sources, "src-list src-inline"))
            out.append('</div></li>')
        out.append('</ul>')
    own = model["owner"].get(m) or []
    if own:
        out.append('<h3 class="sub-h">Confira com acesso de dono</h3>'
                   '<p class="sub-desc">Estes dados só aparecem com login nas ferramentas do site. A auditoria externa não '
                   'os vê, então ficam fora da nota.</p><ul class="owner-list">')
        for o in own:
            out.append(f'<li><span class="box" aria-hidden="true"></span><div><p class="owner-label">{rich(o.get("label", o["id"]))}</p>'
                       f'<p class="owner-how">{rich(o.get("how", ""))}</p>'
                       f'{source_links(o.get("sources") or [], sources, "src-list src-inline")}</div></li>')
        out.append('</ul>')
    out.append('</section>')
    return "\n".join(out)


def render_popular(model: dict, sources: dict) -> str:
    pop = model["popular"]
    if not pop["checks"]:
        return ""
    out = ['<section id="populares" class="wrap section" aria-labelledby="pop-h"><div class="popular">',
           '<div class="pop-head"><div><p class="kicker kicker-muted">Fora da nota</p>'
           f'<h2 id="pop-h">{esc(pop["name"])}</h2>'
           '<p class="desc">Práticas muito pedidas que as fontes oficiais e os estudos não sustentam. Avaliamos para você '
           'saber onde está, mas o resultado desta seção <strong>não entra na nota</strong> de nenhum modo. Cada item diz por quê.</p></div>'
           f'{gauge(pop["score"], pop["band"], pop["name"], "pop", 56)}</div><ul class="pop-list">']
    for p in pop["checks"]:
        out.append(f'<li class="pop-item res-{p["result"]}">{marker(p["result"])}<div>'
                   f'<p class="pop-label">{rich(p["label"])}<span class="pop-res">{RESULT_LABEL[p["result"]]}</span></p>')
        if p["note"]:
            out.append(f'<p class="pop-note">{rich(p["note"])}</p>')
        if p["why_not_scored"]:
            out.append(f'<p class="pop-why"><span class="lbl">Por que não entra na nota</span>{rich(p["why_not_scored"])}</p>')
        out.append(source_links(p["sources"], sources, "src-list src-inline"))
        out.append('</div></li>')
    out.append('</ul></div></section>')
    return "\n".join(out)


def render_later(model: dict, sources: dict) -> str:
    if not model["depois"]:
        return ""
    out = ['<section id="depois" class="wrap section" aria-labelledby="depois-h">',
           '<div class="sec-head"><p class="kicker">Depois</p><h2 id="depois-h">Próximas ações</h2>'
           '<p class="desc">Melhorias que valem a pena depois das urgentes.</p></div><div class="actions actions-later">']
    out.extend(render_action(a, n, model, sources, compact=True)
               for n, a in enumerate(model["depois"], len(model["agora"]) + 1))
    out.append('</div></section>')
    return "\n".join(out)


def render_strengths(model: dict) -> str:
    if not model["strengths"]:
        return ""
    out = ['<section id="forcas" class="wrap section" aria-labelledby="forcas-h">',
           '<div class="sec-head"><p class="kicker">Pontos fortes</p><h2 id="forcas-h">O que já funciona</h2></div>',
           '<ul class="strengths">']
    for s in model["strengths"]:
        links = [f'<a href="{href}">{esc(check_label(model, cid))}</a>'
                 for cid in s.get("check_ids") or [] if (href := check_anchor(model, None, cid))]
        out.append(f'<li>{icon("check", "ico ico-ok")}<div><p class="str-title">{rich(s.get("title", ""))}</p>'
                   f'<p class="str-detail">{rich(s.get("detail", ""))}</p>'
                   + (f'<p class="str-links">{" · ".join(links)}</p>' if links else "") + '</div></li>')
    out.append('</ul></section>')
    return "\n".join(out)


def render_prompt(text: str, lang: str) -> str:
    return (
        '<section id="prompt" class="wrap section" aria-labelledby="prompt-h">'
        '<div class="sec-head"><p class="kicker">Próximo passo</p><h2 id="prompt-h">Prompt para o seu agente de código</h2>'
        '<p class="desc">Cole no agente que trabalha no código do site. Ele começa descobrindo a stack, '
        'depois corrige cada item e roda a verificação de cada um.</p></div>'
        '<div class="prompt-box"><div class="prompt-bar"><span class="prompt-title">prompt.txt</span>'
        '<span class="copy-wrap"><span class="copy-tip" role="status"></span>'
        '<button type="button" class="copy-btn" data-copy="handoff-prompt" hidden>'
        f'{icon("copy", "ico ico-copy")}{icon("check", "ico ico-done")}<span>Copiar prompt</span></button></span></div>'
        f'<pre id="handoff-prompt" class="prompt" tabindex="0" lang="{esc(lang)}">{esc(text)}</pre></div></section>'
    )


COPY_JS = """
window.addEventListener('beforeprint',function(){document.querySelectorAll('details:not([open])').forEach(function(d){d.setAttribute('open','');d.dataset.printOpened='';});});
window.addEventListener('afterprint',function(){document.querySelectorAll('details[data-print-opened]').forEach(function(d){d.removeAttribute('open');delete d.dataset.printOpened;});});
(function(){
  var btn=document.querySelector('[data-copy]'); if(!btn) return;
  btn.hidden=false; var tip=btn.previousElementSibling, timer;
  function legacy(text){var f=document.createElement('textarea');f.value=text;f.setAttribute('readonly','');
    f.style.cssText='position:fixed;top:0;opacity:0';document.body.appendChild(f);f.select();
    var ok=false;try{ok=document.execCommand('copy');}catch(e){} f.remove();btn.focus({preventScroll:true});return ok;}
  function report(ok){clearTimeout(timer);btn.removeAttribute('data-copied');btn.removeAttribute('data-failed');
    btn.setAttribute(ok?'data-copied':'data-failed','');tip.textContent=ok?'Copiado':'Não foi possível copiar';
    timer=setTimeout(function(){btn.removeAttribute('data-copied');btn.removeAttribute('data-failed');tip.textContent='';},2000);}
  btn.addEventListener('click',function(){
    var text=document.getElementById(btn.getAttribute('data-copy')).textContent;
    if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(text).then(function(){report(true);},function(){report(legacy(text));});}
    else{report(legacy(text));}
  });
})();
"""


def font_css() -> str:
    blocks = []
    for family, filename in (("Onest", "onest-latin.woff2"), ("Geist Mono", "geist-mono-latin.woff2")):
        path = FONTS_DIR / filename
        if path.exists():
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            blocks.append(f"@font-face{{font-family:'{family}';font-style:normal;font-weight:100 900;font-display:swap;"
                          f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "\n".join(blocks)


def page_shell(title: str, css: str, body: str, script: str = "") -> str:
    js = f"<script>{script}</script>\n" if script else ""
    return (
        '<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light">\n<meta name="robots" content="noindex, nofollow">\n'
        f"<title>{esc(title)}</title>\n<style>\n{font_css()}\n{css}\n</style>\n</head>\n"
        f'<body>\n<a class="skip" href="#conteudo">Pular para o conteúdo</a>\n{body}\n{js}</body>\n</html>\n'
    )


def render_footer(model: dict, method_href: str) -> str:
    site = model["site"]
    notes = "".join(f"<li>{rich(n)}</li>" for n in model["notes"])
    return (
        '<footer class="footer"><div class="wrap footer-in"><div>'
        '<h2 class="footer-h">Sobre esta auditoria</h2>'
        + (f'<ul class="footer-notes">{notes}</ul>' if notes else "")
        + f'<p><a class="footer-link" href="{esc(method_href)}">{icon("book")}Como a nota é calculada e quais fontes sustentam cada item</a></p></div>'
        f'<p class="footer-small">{esc(site.get("name") or site.get("url") or "")} · {esc(site.get("audited_at", ""))} · '
        'skill audit-seo-geo v3</p></div></footer>'
    )


def build_report_html(model: dict, report: dict, sources: dict, css: str, method_href: str) -> str:
    site = model["site"]
    body = [render_topbar(model, method_href), '<main id="conteudo" tabindex="-1"><span id="topo"></span>',
            render_hero(model, method_href), render_categories(model), render_summary(model),
            render_actions_now(model, sources)]
    body += [render_mode(model, m, sources) for m in model["modes_selected"]]
    body += [render_popular(model, sources), render_later(model, sources), render_strengths(model),
             render_prompt(handoff_prompt(report, model, sources), site.get("language") or "pt-BR"),
             '</main>', render_footer(model, method_href)]
    names = " + ".join(model["modes"][m]["name"] for m in model["modes_selected"])
    return page_shell(f"Auditoria {names} · {site.get('name') or site.get('url') or ''}", css, "\n".join(body), COPY_JS)


# ---------------------------------------------------------------------------
# metodologia.html
# ---------------------------------------------------------------------------

def build_methodology_html(model: dict, rubric: dict, sources: dict, css: str, report_href: str) -> str:
    scale = model["scale"]
    cap, prov = scale["exclusion_cap"], scale["provisional_coverage"]
    site = model["site"]
    out = ['<header class="topbar"><div class="wrap topbar-in">'
           f'<a class="brand" href="{esc(report_href)}"><span class="brand-mark">{icon("radar")}</span>'
           '<span>auditoria<span class="accent">.</span>seo</span></a>'
           f'<nav class="topnav" aria-label="Navegação"><a class="nav-method" href="{esc(report_href)}">'
           f'{icon("arrow_left")}<span>Voltar ao relatório</span></a></nav></div></header>',
           '<main id="conteudo" tabindex="-1">',
           '<section class="wrap hero-wrap" aria-labelledby="titulo"><div class="hero hero-method"><div class="hero-copy">'
           '<p class="eyebrow">Metodologia</p><h1 id="titulo">Como a nota é calculada</h1>'
           '<p class="hero-note hero-lead">O modelo segue a lógica do Lighthouse: cada item pesa conforme o dano que causa, '
           'a nota vai de 0 a 100 e cai em uma de três faixas. SEO e GEO são avaliados e pontuados separadamente.</p>'
           '</div></div></section>']
    out.append('<section class="wrap section" aria-labelledby="m-escala"><div class="sec-head"><p class="kicker">Escala</p>'
               '<h2 id="m-escala">De 0 a 100, em três faixas</h2></div><ul class="band-row">')
    for lo, hi, name in scale["bands"]:
        sample = hi if hi < 100 else 100
        out.append(f'<li class="band-card">{gauge(sample, name, name, "cat", 56)}<div><p class="cat-name">{lo}–{hi}</p>'
                   f'<p class="cat-meta">{esc(name)}</p></div></li>')
    out.append('</ul><div class="m-grid">')
    blocks = [
        ("Resultado de cada item", "Cada item recebe passou (1), falhou (0) ou parcial (uma fração definida na rubrica). "
         "Itens que não se aplicam ao tipo de site, ou que não puderam ser verificados, ficam fora da conta."),
        ("Peso", "Os pesos vão de 1 a 10. Falhas que tiram a página do índice ou do resultado pesam de 8 a 10; os demais "
         "itens de núcleo, de 4 a 7; os condicionais, que só valem para alguns tipos de site, de 1 a 3."),
        ("Nota da categoria", "100 × soma de (peso × resultado) ÷ soma dos pesos verificados, arredondada. A nota 100 só aparece quando todas as verificações pontuadas passam; com uma parcial ou reprovada, o máximo é 99."),
        (f"Teto de {cap}", f"Se um item de exclusão falhar, a categoria e o modo ficam limitados a {cap} e o modo mostra “Bloqueio”: "
         "não adianta acertar o resto se a página não pode aparecer."),
        ("Nota do modo", "Média das categorias, ponderada pelo peso de cada categoria. SEO e GEO nunca são somados."),
        ("Cobertura", f"Peso verificado ÷ peso aplicável. Abaixo de {half_up(prov * 100)}%, a nota aparece como provisória."),
    ]
    out += [f'<article class="m-card"><h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for t, d in blocks]
    out.append('</div></section>')
    out.append('<section class="wrap section" aria-labelledby="m-camadas"><div class="sec-head"><p class="kicker">Camadas</p>'
               '<h2 id="m-camadas">O que entra e o que fica fora da nota</h2></div><div class="m-grid m-grid-2">')
    tiers = [
        ("Núcleo e condicionais (com nota)", "Itens que um script verifica com evidência pública: status HTTP, robots.txt, "
         "canonical, HTML servido. Os condicionais só valem para certos perfis, como hreflang em sites multilíngues."),
        ("Indicadores (sem nota)", "Qualidade do conteúdo e clareza das respostas dependem de leitura. O relatório mostra o "
         "sinal e a citação, sem transformar julgamento em número."),
        ("Acesso de dono (sem nota)", "Search Console, Bing Webmaster Tools e analytics só aparecem com login. Viram uma lista "
         "para o dono conferir."),
        ("Práticas populares (fora da nota)", "Itens muito pedidos que as fontes não sustentam. Recebem uma nota própria, "
         "que não entra em nenhum modo, e cada item cita a evidência."),
    ]
    out += [f'<article class="m-card"><h3>{esc(t)}</h3><p>{esc(d)}</p></article>' for t, d in tiers]
    out.append('</div></section>')
    cited: list[str] = []

    def cite(keys):
        cited.extend(k for k in keys or [] if k not in cited)

    for m in model["modes_selected"]:
        mode = model["modes"][m]
        out.append(f'<section class="wrap section" aria-labelledby="m-{m}"><div class="sec-head"><p class="kicker">Critérios</p>'
                   f'<h2 id="m-{m}">{esc(mode["name"])}</h2>'
                   + (f'<p class="desc">{rich(mode["description"])}</p>' if mode["description"] else "") + '</div>')
        for cat in mode["categories"]:
            out.append(f'<div class="m-cat"><h3 class="m-cat-h"><span>{esc(cat["name"])}</span>'
                       f'<span class="cat-meta">peso {half_up(cat["weight"])}</span></h3>')
            if cat["description"]:
                out.append(f'<p class="sub-desc">{rich(cat["description"])}</p>')
            out.append('<ul class="m-checks">')
            for c in cat["checks"]:
                cite(c["sources"])
                tags = [f'peso {c["weight"]}', TIER_LABEL.get(c["tier"], c["tier"] or "")]
                tags += ["exclusão"] if c["exclusion"] else []
                tags += ["herdado do SEO"] if c.get("inherited") else []
                out.append(f'<li><p class="m-check-label">{rich(c["label"])}</p>'
                           f'<p class="cat-meta">{esc(" · ".join(t for t in tags if t))}</p>'
                           f'{source_links(c["sources"], sources, "src-list src-inline")}</li>')
            out.append('</ul></div>')
        for i in model["indicators"].get(m) or []:
            cite(i.get("sources"))
        for o in model["owner"].get(m) or []:
            cite(o.get("sources"))
        out.append('</section>')
    if model["popular"]["checks"]:
        out.append('<section class="wrap section" aria-labelledby="m-pop"><div class="sec-head"><p class="kicker">Fora da nota</p>'
                   '<h2 id="m-pop">Práticas populares</h2></div><ul class="m-checks">')
        for p in model["popular"]["checks"]:
            cite(p["sources"])
            out.append(f'<li><p class="m-check-label">{rich(p["label"])}</p><p class="pop-why">{rich(p["why_not_scored"])}</p>'
                       f'{source_links(p["sources"], sources, "src-list src-inline")}</li>')
        out.append('</ul></section>')
    out.append('<section class="wrap section" aria-labelledby="m-fontes"><div class="sec-head"><p class="kicker">Fontes</p>'
               '<h2 id="m-fontes">Fontes citadas</h2><p class="desc">OFICIAL: documentação de quem opera o buscador ou o robô. '
               'ESTUDO: pesquisa publicada. PRÁTICA: dado de mercado.</p></div><ul class="m-sources">')
    for key in cited:
        s = sources.get(key) or {}
        kind = f'<span class="src-type">{esc(s["type"])}</span>' if s.get("type") else ""
        out.append(f'<li><span class="m-src-key">{esc(key)}</span>{kind}{ext_link(s.get("url"), esc(s.get("title") or key))}</li>')
    out.append('</ul></section></main>')
    out.append('<footer class="footer"><div class="wrap footer-in">'
               f'<p><a class="footer-link" href="{esc(report_href)}">{icon("arrow_left")}Voltar ao relatório</a></p>'
               f'<p class="footer-small">{esc(site.get("name") or site.get("url") or "")} · {esc(site.get("audited_at", ""))} · '
               f'rubrica {esc(rubric.get("version", ""))}</p></div></footer>')
    return page_shell(f"Metodologia · {site.get('name') or site.get('url') or ''}", css, "\n".join(out))


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def run_verify(report_path: Path, rubric_path: Path) -> bool:
    if not VERIFY.exists():
        return True
    proc = subprocess.run([sys.executable, str(VERIFY), str(report_path), "--rubric", str(rubric_path)],
                          capture_output=True, text=True)
    if proc.stdout:
        print(proc.stdout, end="")
    if proc.stderr:
        print(proc.stderr, end="", file=sys.stderr)
    return proc.returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Render report.json v3 to HTML + metodologia.html.")
    ap.add_argument("report", help="path to report.json")
    ap.add_argument("--out", required=True, help="output HTML path")
    ap.add_argument("--methodology-out", help="methodology HTML path (default: metodologia.html next to --out)")
    ap.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    ap.add_argument("--sources", default=str(DEFAULT_SOURCES))
    ap.add_argument("--skip-verify", action="store_true", help="tests only: do not run verify_report.py")
    args = ap.parse_args()

    report_path, rubric_path = Path(args.report), Path(args.rubric)
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        rubric = json.loads(rubric_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"cannot read input: {exc}", file=sys.stderr)
        return 1
    if report.get("schema") != 3 or "modes" not in rubric:
        print("render_report.py needs report.json schema 3 and rubric.json v3.", file=sys.stderr)
        return 1
    if not args.skip_verify and not run_verify(report_path, rubric_path):
        print("Render refused: verify_report.py failed. Fix the errors above and run again.", file=sys.stderr)
        return 1
    sources_path = Path(args.sources)
    sources = normalize_sources(json.loads(sources_path.read_text(encoding="utf-8"))) if sources_path.exists() else {}
    if not sources and isinstance(rubric.get("sources"), dict):
        sources = normalize_sources(rubric["sources"])
    model = compute(report, rubric)
    if not model["modes_selected"]:
        print("report.modes selects no mode present in the rubric.", file=sys.stderr)
        return 1
    css = CSS_PATH.read_text(encoding="utf-8")
    out_path = Path(args.out)
    method_path = Path(args.methodology_out) if args.methodology_out else out_path.parent / "metodologia.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    method_path.parent.mkdir(parents=True, exist_ok=True)
    method_href = os.path.relpath(method_path, out_path.parent).replace(os.sep, "/")
    report_href = os.path.relpath(out_path, method_path.parent).replace(os.sep, "/")
    out_path.write_text(build_report_html(model, report, sources, css, method_href), encoding="utf-8")
    method_path.write_text(build_methodology_html(model, rubric, sources, css, report_href), encoding="utf-8")
    print(f"Report: {out_path}")
    print(f"Methodology: {method_path}")
    for m in model["modes_selected"]:
        md = model["modes"][m]
        flags = (" · Bloqueio" if md["blocked"] else "") + (" · provisório" if md["provisional"] else "")
        print(f"{md['name']}: {md['score'] if md['score'] is not None else '—'}/100 ({md['band'] or 'sem nota'}) · "
              f"cobertura {pct(md['coverage'])}{flags}")
    pop = model["popular"]
    if pop["checks"]:
        print(f"{pop['name']} (fora da nota): {pop['score'] if pop['score'] is not None else '—'}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
