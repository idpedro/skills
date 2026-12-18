#!/usr/bin/env python3
"""Deterministic gate for report.json v3. Exit 1 on any error; warnings do not fail.

Usage:
  python3 verify_report.py <report.json> [--rubric reference/rubric.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RUBRIC = SKILL_DIR / "reference" / "rubric.json"

RESULTS = {"pass", "partial", "fail", "na", "unverifiable"}
SIGNALS = {"forte", "moderado", "fraco", "nao_avaliado"}
EFFORTS = {"baixo", "medio", "alto"}
PRIORITIES = {"agora", "depois"}
MODES = ("seo", "geo")
MAX_AGORA = 3
ACTION_FIELDS = ("title", "why", "expected_outcome", "verify_how")
PT_BANNED = {
    "nao", "voce", "voces", "tecnico", "tecnica", "tecnicos", "pagina", "paginas", "conteudo", "conteudos",
    "indexacao", "descricao", "titulo", "titulos", "otimizacao", "usuario", "usuarios", "codigo", "informacao",
    "configuracao", "tambem", "sao", "ja", "alem", "numero", "metrica", "metricas", "acao", "acoes",
    "solucao", "seguranca", "relatorio", "unico", "unica", "conclusao",
    "versao", "indice", "padrao", "excecao", }


# ---------- rubric helpers (shared with scaffold_report.py) ----------

def load_rubric(path: Path | str | None = None) -> dict:
    return json.loads(Path(path or DEFAULT_RUBRIC).read_text(encoding="utf-8"))


def seo_check_defs(rubric: dict) -> dict:
    """id -> check definition for every scored check owned by a mode (not inherited)."""
    defs: dict[str, dict] = {}
    for mode, m in rubric["modes"].items():
        for cat in m["categories"]:
            for c in cat["checks"]:
                if c.get("kind") != "inherited":
                    defs[c["id"]] = {**c, "_mode": mode, "_category": cat["id"]}
    return defs


def inherited_ids(rubric: dict, mode: str) -> list[str]:
    m = rubric["modes"][mode]
    ids = list(m.get("inherits", []))
    for cat in m["categories"]:
        for c in cat["checks"]:
            if c.get("kind") == "inherited" and c["id"] not in ids:
                ids.append(c["id"])
    return ids


def required_check_ids(rubric: dict, modes: list[str]) -> list[str]:
    """Own checks of the selected modes, plus inherited gates, without duplicates."""
    ids: list[str] = []
    for mode in modes:
        for cat in rubric["modes"][mode]["categories"]:
            for c in cat["checks"]:
                if c.get("kind") != "inherited" and c["id"] not in ids:
                    ids.append(c["id"])
    for mode in modes:
        for i in inherited_ids(rubric, mode):
            if i not in ids:
                ids.append(i)
    return ids


def profile_features(profile: dict) -> set[str]:
    """Features declared in the profile; the ymyl/multilingual flags count as features too."""
    feats = set(profile.get("features") or [])
    feats |= {flag for flag in ("ymyl", "multilingual") if profile.get(flag)}
    return feats


def applicable(item: dict, profile: dict) -> bool:
    """applies_to holds "all", site types, or the flags "ymyl" / "multilingual".
    applies_when (optional) names a site feature from rubric["applies_when"] that must be present."""
    feats = profile_features(profile)
    when = item.get("applies_when")
    if when and when not in feats:
        return False
    at = item.get("applies_to") or ["all"]
    if "all" in at:
        return True
    if profile.get("type") in at:
        return True
    return any(flag in feats and flag in at for flag in ("ymyl", "multilingual"))


def popular_mode(item: dict) -> str | None:
    """Explicit `mode`, else inferred from spec_ids prefix; None means both."""
    if item.get("mode") in MODES:
        return item["mode"]
    prefixes = {s.split("-")[0].lower() for s in item.get("spec_ids", [])}
    return next(iter(prefixes)) if len(prefixes) == 1 and next(iter(prefixes)) in MODES else None


def indicator_defs(rubric: dict, modes: list[str]) -> dict:
    return {i["id"]: {**i, "_mode": m} for m in modes for i in rubric.get("indicators", {}).get(m, [])}


def owner_defs(rubric: dict, modes: list[str]) -> dict:
    return {i["id"]: {**i, "_mode": m} for m in modes for i in rubric.get("owner_checklist", {}).get(m, [])}


def popular_defs(rubric: dict, modes: list[str]) -> dict:
    out = {}
    for p in rubric.get("popular", {}).get("checks", []):
        pm = popular_mode(p)
        if pm is None or pm in modes:
            out[p["id"]] = p
    return out


def known_sources(rubric: dict, rubric_path: Path) -> set[str]:
    keys: set[str] = set()
    sj = rubric_path.parent / "sources.json"
    if sj.exists():
        data = json.loads(sj.read_text(encoding="utf-8"))
        keys |= set(data.keys() if isinstance(data, dict) else [s.get("key") for s in data])
    if isinstance(rubric.get("sources"), dict):
        keys |= set(rubric["sources"])
    if not keys:  # fall back to every key the rubric cites
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "sources" and isinstance(v, list):
                        keys.update(x for x in v if isinstance(x, str))
                    else:
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(rubric)
    return keys


# ---------- prose / diacritics ----------

_URL = re.compile(r"https?://\S+|www\.\S+")
_CODE = re.compile(r"```.*?```|`[^`]*`", re.S)
_ID = re.compile(r"\b(?:[A-Za-z0-9]+[_-]){1,}[A-Za-z0-9]+\b|\b[a-z]+_[a-z0-9_]+\b|(?:/[\w.\-]+)+/?")
_ACCENT = re.compile(r"[áàâãäéèêëíìîïóòôõöúùûüçñÁÀÂÃÉÈÊÍÓÒÔÕÚÇ]")


_QUOTED = re.compile(r'"[^"\n]*"|“[^”\n]*”|«[^»\n]*»')
_WORD = re.compile(r"[A-Za-zÀ-ÿ]+")
# Language codes common on the web. Portuguese function words (de, da, do, no, em, se, as, os) are left out
# so that "ja e se" or "ja no" still read as prose.
LOCALE_CODES = {
    "ar", "bg", "ca", "cs", "el", "en", "es", "et", "eu", "fa", "fi", "fr", "gl", "he", "hi", "hr", "hu", "id",
    "it", "ja", "ko", "lt", "lv", "ms", "nb", "nl", "pl", "pt", "ro", "ru", "sk", "sl", "sr", "sv", "th", "tr",
    "uk", "vi", "zh",
}
LOCALE_CONTEXT = {
    "idioma", "idiomas", "língua", "línguas", "lingua", "linguas", "locale", "locales", "hreflang", "hreflangs",
    "versão", "versões", "versao", "versoes", "lang", "language", "languages", "tradução", "traduções",
    "código", "códigos", "iso", "alvos", "alvo",
}
_LIST_SEP = r"(?:,|/|\||;|\be\b|\band\b|\bou\b|\bor\b)"


def strip_non_prose(text: str) -> str:
    text = _CODE.sub(" ", text)
    text = _URL.sub(" ", text)
    text = _QUOTED.sub(" ", text)
    return _ID.sub(" ", text)


def _is_locale_code(prose: str, m: re.Match) -> bool:
    """A banned word that is also a language code ("ja") is exempt when the context says it is a code:
    written in capitals, in parentheses, next to idioma/locale/hreflang/versão, or in a list of codes."""
    word = m.group()
    if word.lower() not in LOCALE_CODES:
        return False
    if word.isupper():
        return True
    before, after = prose[:m.start()], prose[m.end():]
    if re.search(r"\(\s*$", before) and re.match(r"\s*\)", after):
        return True
    if any(w.lower() in LOCALE_CONTEXT for w in _WORD.findall(before)[-3:]):
        return True
    nxt = _WORD.match(after.lstrip(" :=,"))
    if nxt and nxt.group().lower() in LOCALE_CONTEXT:
        return True
    prev_code = re.search(r"([A-Za-zÀ-ÿ]+)\s*" + _LIST_SEP + r"\s*$", before)
    if prev_code and prev_code.group(1).lower() in LOCALE_CODES:
        return True
    next_code = re.match(r"\s*" + _LIST_SEP + r"\s*([A-Za-zÀ-ÿ]+)", after)
    return bool(next_code and next_code.group(1).lower() in LOCALE_CODES)


def diacritics_problems(texts: list[str]) -> list[str]:
    prose = " ".join(strip_non_prose(t) for t in texts if isinstance(t, str))
    problems = []
    letters = len(re.sub(r"\s", "", prose))
    accents = len(_ACCENT.findall(prose))
    need = max(1 if letters >= 100 else 0, letters // 400)
    if accents < need:
        problems.append(f"only {accents} accented characters in {letters} characters of prose (need at least {need})")
    bad = sorted({m.group().lower() for m in _WORD.finditer(prose)
                  if m.group().lower() in PT_BANNED and not _is_locale_code(prose, m)})
    if bad:
        problems.append("unaccented words: " + ", ".join(bad))
    return problems


def prose_fields(report: dict) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []

    def add(path, val):
        if isinstance(val, str) and val.strip():
            out.append((path, val))

    site = report.get("site", {})
    for k in ("summary", "scope"):
        add(f"site.{k}", site.get(k))
    add("site.profile.notes", site.get("profile", {}).get("notes"))
    for section in ("checks", "indicators", "popular", "owner_checklist"):
        for cid, c in _section(report, section).items():
            if isinstance(c, dict):
                add(f"{section}.{cid}.note", c.get("note"))
                for n, ev in enumerate(c.get("evidence") or []):
                    if isinstance(ev, dict):
                        add(f"{section}.{cid}.evidence[{n}].observed", ev.get("observed"))
    for n, a in enumerate(report.get("actions") or []):
        for k in ("title", "why", "expected_outcome"):
            add(f"actions[{n}].{k}", a.get(k))
    for n, s in enumerate(report.get("strengths") or []):
        add(f"strengths[{n}].title", s.get("title"))
        add(f"strengths[{n}].detail", s.get("detail"))
    for n, note in enumerate((report.get("methodology") or {}).get("notes") or []):
        add(f"methodology.notes[{n}]", note)
    return out


# ---------- verification ----------

class Issues:
    def __init__(self):
        self.errors: list[dict] = []
        self.warnings: list[dict] = []

    def err(self, rule, path, msg, fix, pending=False):
        """`pending` marks work not done yet (a null result, a missing action), not a wrong value.
        verify_report.py treats it as an error; fill_report.py reports it apart and exits 0."""
        e = {"rule": rule, "path": path, "message": msg, "fix": fix}
        if pending:
            e["pending"] = True
        self.errors.append(e)

    def warn(self, rule, path, msg, fix=""):
        self.warnings.append({"rule": rule, "path": path, "message": msg, "fix": fix})


def _evidence_ok(ev) -> bool:
    if not isinstance(ev, list) or not ev:
        return False
    for item in ev:
        if isinstance(item, dict) and (str(item.get("url", "")).strip() or str(item.get("observed", "")).strip()):
            return True
    return False


def _score_ok(result, score) -> str | None:
    if result == "pass":
        return None if score == 1 else "pass needs score 1"
    if result == "fail":
        return None if score == 0 else "fail needs score 0"
    if result == "partial":
        ok = isinstance(score, (int, float)) and not isinstance(score, bool) and 0 < score < 1
        return None if ok else "partial needs 0 < score < 1"
    return None if score is None else f"{result} needs score null"


def _section(report: dict, name: str) -> dict:
    """A keyed section without its `_`-prefixed keys (read-only hints and comments)."""
    sec = report.get(name) or {}
    return {k: v for k, v in sec.items() if not str(k).startswith("_")} if isinstance(sec, dict) else {}


def rubric_hint(d: dict) -> dict:
    """The read-only `_rubric` hint scaffold writes on each check: weight, exclusion, category and the
    rubric's source keys for the check (cite them in an action's `sources`)."""
    return {"weight": d.get("weight"), "exclusion": bool(d.get("exclusion")), "category": d.get("_category"),
            "sources": list(d.get("sources") or [])}


def popular_hint(d: dict) -> dict:
    return {"weight": d.get("weight"), "sources": list(d.get("sources") or [])}


def owner_hint(d: dict) -> dict:
    """Owner items carry the rubric's label and the `how` path the owner should open."""
    return {"label": d.get("label", ""), "how": d.get("how", "")}


def rubric_sources_by_id(rubric: dict) -> dict[str, list[str]]:
    """id -> source keys for every check, popular item, indicator and owner item in the rubric."""
    out: dict[str, list[str]] = {}
    for cid, d in seo_check_defs(rubric).items():
        out[cid] = list(d.get("sources") or [])
    for p in rubric.get("popular", {}).get("checks", []):
        out[p["id"]] = list(p.get("sources") or [])
    for sec in ("indicators", "owner_checklist"):
        for items in (rubric.get(sec) or {}).values():
            for i in items:
                out[i["id"]] = list(i.get("sources") or [])
    return out


def mode_source_keys(rubric: dict, mode: str) -> list[str]:
    """Source keys the rubric cites for one mode (its checks, inherited gates, indicators, owner and popular items)."""
    by_id = rubric_sources_by_id(rubric)
    ids = [c["id"] for cat in rubric["modes"][mode]["categories"] for c in cat["checks"]]
    ids += inherited_ids(rubric, mode)
    ids += [i["id"] for sec in ("indicators", "owner_checklist") for i in (rubric.get(sec) or {}).get(mode, [])]
    ids += [p["id"] for p in rubric.get("popular", {}).get("checks", []) if popular_mode(p) in (mode, None)]
    keys: list[str] = []
    for i in ids:
        for k in by_id.get(i, []):
            if k not in keys:
                keys.append(k)
    return keys


def suggest_sources(rubric: dict, check_ids, mode, valid: set[str], bad: str, n: int = 10) -> list[str]:
    """Up to n valid source keys for an action: the rubric's keys for its checks, then near matches of
    the bad key, then keys of the action's mode."""
    by_id = rubric_sources_by_id(rubric)
    out: list[str] = []

    def add(keys):
        for k in keys:
            if k in valid and k not in out and len(out) < n:
                out.append(k)

    for cid in check_ids or []:
        add(by_id.get(cid, []))
    import difflib
    add(difflib.get_close_matches(bad, sorted(valid), n=3, cutoff=0.5))
    for m in ([mode] if mode in MODES else list(MODES)):
        if m in rubric.get("modes", {}):
            add(mode_source_keys(rubric, m))
    return out


def _check_hint(iss: Issues, cid: str, entry, d: dict | None) -> None:
    hint = entry.get("_rubric") if isinstance(entry, dict) else None
    if not isinstance(hint, dict) or not d:
        return
    want = rubric_hint(d)
    diff = [k for k, v in want.items() if k in hint and hint[k] != v]
    if diff:
        iss.warn(1, f"checks.{cid}._rubric", f"hint disagrees with the rubric on {', '.join(diff)} (rubric: "
                 + ", ".join(f"{k}={want[k]!r}" for k in diff) + ")", "ignore it, or re-run scaffold_report.py to refresh hints")


def _action_modes(cids, defs: dict, pop_defs: dict, geo_inherited) -> set[str]:
    """Modes whose score an action's check_ids touch. An inherited gate counts for SEO and GEO."""
    out: set[str] = set()
    for cid in cids:
        if cid in geo_inherited:
            out |= set(MODES)
        elif cid in defs:
            out.add(defs[cid]["_mode"])
        elif cid in pop_defs:
            pm = popular_mode(pop_defs[cid])
            out |= {pm} if pm else set(MODES)
    return out


def verify(report: dict, rubric: dict, sources: set[str] | None = None) -> Issues:
    iss = Issues()
    modes = report.get("modes")
    if not isinstance(modes, list) or not modes or any(m not in MODES for m in modes):
        iss.err(10, "modes", f"modes must be a non-empty subset of {list(MODES)}", 'set "modes": ["seo"], ["geo"] or ["seo","geo"]')
        return iss
    other_modes = [m for m in MODES if m not in modes]
    profile = (report.get("site") or {}).get("profile") or {}
    defs = seo_check_defs(rubric)
    required = required_check_ids(rubric, modes)
    checks = _section(report, "checks")
    popular = _section(report, "popular")
    indicators = _section(report, "indicators")
    owner = _section(report, "owner_checklist")
    pop_defs = popular_defs(rubric, modes)
    ind_defs = indicator_defs(rubric, modes)
    own_defs = owner_defs(rubric, modes)

    # Rule 1 and 10 on check presence
    for cid in required:
        if cid not in checks:
            iss.err(1, f"checks.{cid}", "applicable check is missing", f'add "{cid}" with result, score, evidence and note')
    for cid in checks:
        if cid in required:
            continue
        d = defs.get(cid)
        if d and d["_mode"] in other_modes:
            iss.err(10, f"checks.{cid}", f"{d['_mode'].upper()} check in a report with modes {modes}", "remove it, or add that mode to modes and audit the whole mode")
        else:
            iss.err(1, f"checks.{cid}", "id is not in the rubric", "remove it or fix the id")
    for pid, p in pop_defs.items():
        if pid not in popular:
            iss.err(1, f"popular.{pid}", "popular item is missing", f'add "{pid}" with result, score, evidence and note')
    for pid in popular:
        if pid not in pop_defs:
            all_pop = {p["id"]: p for p in rubric.get("popular", {}).get("checks", [])}
            if pid in all_pop:
                iss.err(10, f"popular.{pid}", f"popular item belongs to a mode not selected ({modes})", "remove it")
            else:
                iss.err(1, f"popular.{pid}", "id is not in the rubric", "remove it or fix the id")
    for iid, d in ind_defs.items():
        if iid not in indicators and applicable(d, profile):
            iss.err(1, f"indicators.{iid}", "indicator is missing", f'add "{iid}" with signal, evidence and note')
    all_ind = {i["id"]: m for m in MODES for i in rubric.get("indicators", {}).get(m, [])}
    for iid in indicators:
        if iid not in ind_defs:
            if all_ind.get(iid) in other_modes:
                iss.err(10, f"indicators.{iid}", f"{all_ind[iid].upper()} indicator in a report with modes {modes}", "remove it")
            else:
                iss.err(1, f"indicators.{iid}", "id is not in the rubric", "remove it or fix the id")
    all_own = {i["id"]: m for m in MODES for i in rubric.get("owner_checklist", {}).get(m, [])}
    for oid in owner:
        if oid not in own_defs:
            if all_own.get(oid) in other_modes:
                iss.err(10, f"owner_checklist.{oid}", f"{all_own[oid].upper()} owner item in a report with modes {modes}", "remove it")
            else:
                iss.err(1, f"owner_checklist.{oid}", "id is not in the rubric", "remove it or fix the id")

    # Rules 1-4 on scored checks and popular items
    def check_scored(section, cid, c, d):
        base = f"{section}.{cid}"
        if not isinstance(c, dict):
            iss.err(1, base, "entry must be an object", "use {result, score, evidence, note}")
            return
        result, score = c.get("result"), c.get("score")
        if result is None:
            iss.err(1, f"{base}.result", "not judged yet (result is null)", f"use one of {sorted(RESULTS)}", pending=True)
            return
        if result not in RESULTS:
            iss.err(1, f"{base}.result", f"invalid result {result!r}", f"use one of {sorted(RESULTS)}")
            return
        msg = _score_ok(result, score)
        if msg:
            iss.err(2, f"{base}.score", f"{msg}, got {score!r}", "pass=1, fail=0, partial=fraction between 0 and 1 (exclusive), na/unverifiable=null")
        if result != "na" and not _evidence_ok(c.get("evidence")):
            iss.err(3, f"{base}.evidence", f"{result} without evidence", 'add {"url": "..."} or {"observed": "<probe and what it returned>"}')
        if d and section == "checks" and d.get("kind") == "info" and result != "na":
            iss.err(4, f"{base}.result", "info-only check must stay na (it never scores)", 'set result "na", score null; describe the policy in note')
            return
        if d and section == "checks" and (d.get("applies_to") or d.get("applies_when")) and not applicable(d, profile) and result != "na":
            iss.err(4, f"{base}.result", f"applies_to {d['applies_to']} excludes profile type {profile.get('type')!r}, result is {result}", 'set result "na", score null, and a note naming the profile')
        if (d and section == "checks" and d.get("kind") != "info" and applicable(d, profile) and result == "na"
                and not str(c.get("note") or "").strip()):
            iss.warn(4, f"{base}.result", "applicable check marked na without a note",
                     "say in note why it does not apply to this site, or use unverifiable if the probe could not run")

    for cid in required:
        if cid in checks:
            check_scored("checks", cid, checks[cid], defs.get(cid))
            _check_hint(iss, cid, checks[cid], defs.get(cid))
    for pid in pop_defs:
        if pid in popular:
            check_scored("popular", pid, popular[pid], None)

    for oid in own_defs:
        o = owner.get(oid)
        if isinstance(o, dict) and not str(o.get("note") or "").strip():
            iss.warn(1, f"owner_checklist.{oid}.note", "empty note",
                     "tell the owner what to open (the `how` path in the item's _rubric hint) and what to look for")

    # Rule 5: indicators
    for iid, ind in indicators.items():
        if not isinstance(ind, dict):
            iss.err(5, f"indicators.{iid}", "entry must be an object", "use {signal, evidence, note}")
            continue
        if "score" in ind or "result" in ind:
            iss.err(5, f"indicators.{iid}", "indicators carry a signal, never a score or result", "delete score/result and keep signal")
        if ind.get("signal") is None:
            iss.err(5, f"indicators.{iid}.signal", "not judged yet (signal is null)", f"use one of {sorted(SIGNALS)}", pending=True)
        elif ind.get("signal") not in SIGNALS:
            iss.err(5, f"indicators.{iid}.signal", f"invalid signal {ind.get('signal')!r}", f"use one of {sorted(SIGNALS)}")
        elif ind["signal"] != "nao_avaliado" and not any(isinstance(e, dict) and str(e.get("quote", "")).strip() for e in ind.get("evidence") or []):
            iss.err(5, f"indicators.{iid}.evidence", "a judged signal needs a quoted evidence item", 'add {"url": "...", "quote": "<exact text>"}')

    # Actions: rules 5, 6, 7, 8, 10
    actions = report.get("actions") or []
    fail_partial = {cid: c.get("result") for section in (checks, popular) for cid, c in section.items() if isinstance(c, dict) and c.get("result") in ("fail", "partial")}
    referenced: set[str] = set()
    agora = 0
    ids_seen: set[str] = set()
    for n, a in enumerate(actions):
        p = f"actions[{n}]"
        if not isinstance(a, dict):
            iss.err(7, p, "action must be an object", "use the action shape from report-schema.md")
            continue
        if a.get("id") in ids_seen:
            iss.err(7, f"{p}.id", f"duplicate action id {a.get('id')!r}", "make ids unique")
        ids_seen.add(a.get("id"))
        if a.get("priority") not in PRIORITIES:
            iss.err(7, f"{p}.priority", f"invalid priority {a.get('priority')!r}", "use agora or depois")
        if a.get("effort") not in EFFORTS:
            iss.err(7, f"{p}.effort", f"invalid effort {a.get('effort')!r}", "use baixo, medio or alto")
        for f in ACTION_FIELDS:
            if not str(a.get(f, "")).strip():
                iss.err(7, f"{p}.{f}", "empty", f"write {f}; see 'What a good action is' in report-schema.md")
        if not _evidence_ok(a.get("evidence")):
            iss.err(7, f"{p}.evidence", "empty", 'add {"url": "...", "observed": "..."} copied from the check evidence')
        srcs = a.get("sources")
        if not srcs or not isinstance(srcs, list):
            iss.err(7, f"{p}.sources", "empty", "cite at least one source key from the rubric")
        elif sources is not None:
            for s in srcs:
                if s not in sources:
                    tips = suggest_sources(rubric, a.get("check_ids") if isinstance(a.get("check_ids"), list) else [],
                                           a.get("mode"), sources, str(s))
                    iss.err(7, f"{p}.sources", f"unknown source key {s!r}",
                            ("valid keys for this action: " + ", ".join(tips) + ". " if tips else "")
                            + "All keys: python3 scripts/fill_report.py --list-sources [--mode seo|geo]")
        cids = a.get("check_ids")
        if not cids or not isinstance(cids, list):
            iss.err(7, f"{p}.check_ids", "empty", "list the failing check ids this action fixes")
            cids = []
        if a.get("mode") == "both":
            spans = _action_modes(cids, defs, pop_defs, inherited_ids(rubric, "geo") if "geo" in modes else [])
            if set(modes) != set(MODES):
                iss.err(10, f"{p}.mode", f"action mode 'both' in a report with modes {modes}", f'use "{modes[0]}"')
            elif not set(MODES) <= spans:
                iss.err(10, f"{p}.mode", "mode 'both' needs check_ids from both modes, or an inherited GEO gate (a seo_ id GEO inherits)",
                        "use seo or geo: the mode whose checks this action fixes")
        elif a.get("mode") not in modes:
            iss.err(10, f"{p}.mode", f"action mode {a.get('mode')!r} not in report modes {modes}",
                    'use one of the report modes ("both" only for an action whose check_ids span SEO and GEO)')
        for cid in cids:
            referenced.add(cid)
            if cid not in checks and cid not in popular:
                iss.err(7, f"{p}.check_ids", f"{cid!r} does not exist in checks or popular", "use ids present in the report")
            elif cid not in fail_partial:
                iss.err(7, f"{p}.check_ids", f"{cid!r} is {(checks.get(cid) or popular.get(cid) or {}).get('result')}, not fail or partial", "an action may only fix failing or partial checks")
            if cid in popular and a.get("priority") == "agora":
                iss.err(5, f"{p}.priority", f"popular item {cid!r} cannot be priority agora", 'set priority "depois"')
            d = defs.get(cid)
            if d and d["_mode"] in other_modes and cid not in required:
                iss.err(10, f"{p}.check_ids", f"{cid!r} belongs to a mode not selected", "remove it")
        if a.get("priority") == "agora":
            agora += 1
    if agora > MAX_AGORA:
        iss.err(8, "actions", f"{agora} actions with priority agora (max {MAX_AGORA})", "keep the three highest-impact as agora and move the rest to depois")
    for cid, res in fail_partial.items():
        d = defs.get(cid)
        if d and cid in checks and d.get("weight", 0) >= 8 and cid not in referenced:
            iss.err(6, f"checks.{cid}", f"{res} check with weight {d['weight']} has no action", f'add an action whose check_ids contains "{cid}"',
                    pending=True)

    # Rule 9: diacritics
    lang = str((report.get("site") or {}).get("language", ""))
    if lang.lower().startswith("pt"):
        fields = prose_fields(report)
        for path, text in fields:
            bad = [w for w in diacritics_problems([text]) if w.startswith("unaccented")]
            for b in bad:
                iss.err(9, path, b, "write pt-BR with diacritics (não, página, conteúdo)")
        probs = [p for p in diacritics_problems([t for _, t in fields]) if not p.startswith("unaccented")]
        for pr in probs:
            iss.err(9, "site", pr, "the prose looks ASCII-stripped; rewrite it with proper pt-BR diacritics")
    return iss


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--rubric", default=str(DEFAULT_RUBRIC))
    args = ap.parse_args()
    rubric_path = Path(args.rubric)
    rubric = load_rubric(rubric_path)
    try:
        report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR cannot read {args.report}: {e}", file=sys.stderr)
        return 1
    iss = verify(report, rubric, known_sources(rubric, rubric_path))
    return print_issues(iss)


def print_issues(iss: Issues) -> int:
    """Print warnings, errors and the one-line summary; return the exit code."""
    for w in iss.warnings:
        print(f"WARN  [R{w['rule']}] {w['path']}: {w['message']}" + (f" | fix: {w['fix']}" if w["fix"] else ""))
    for e in iss.errors:
        print(f"ERROR [R{e['rule']}] {e['path']}: {e['message']} | fix: {e['fix']}")
    print(f"{len(iss.errors)} error(s), {len(iss.warnings)} warning(s)")
    return 1 if iss.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
