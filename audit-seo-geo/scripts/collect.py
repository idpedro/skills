#!/usr/bin/env python3
"""Collect public SEO, AEO and GEO evidence for a website.

Usage:
  python3 collect.py https://example.com [--out DIR] [--max-pages 10] [--urls /pricing,/blog/x]

Output: evidence.json, evidence.md, pages/*.html, endpoints/*, written to --out
(default: <system temp dir>/seo-audit/<host>, i.e. Path(tempfile.gettempdir()) / "seo-audit" / host).
Standard library only (Python 3.10+). Optional: playwright (headless render) and CRUX_API_KEY
(field data); both degrade to "unavailable" / "unverifiable (no key)".

Cost: sampling only (<= --max-pages pages plus the --urls pages, no crawl). Every request is logged in
evidence["probes"] with its purpose, and evidence["cost"] has the totals.
"""
from __future__ import annotations

import argparse
import email.utils
import gzip
import hashlib
import json
import os
import re
import struct
import sys
import statistics
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

UA_BROWSER = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
# role: "search" (builds an answer/search index), "user" (fetches on a user's request),
# "training" (model training; blocking it does not remove the site from search).
# fetch=False: robots.txt token only (no crawler sends this User-Agent), so only the
# robots policy is evaluated.
AI_BOTS = {
    "OAI-SearchBot": {"ua": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)", "role": "search", "fetch": True},
    "ChatGPT-User": {"ua": "Mozilla/5.0 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)", "role": "user", "fetch": True},
    "GPTBot": {"ua": "Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)", "role": "training", "fetch": True},
    "Claude-SearchBot": {"ua": "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://www.anthropic.com)", "role": "search", "fetch": True},
    "Claude-User": {"ua": "Mozilla/5.0 (compatible; Claude-User/1.0; +https://www.anthropic.com)", "role": "user", "fetch": True},
    "ClaudeBot": {"ua": "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)", "role": "training", "fetch": True},
    "PerplexityBot": {"ua": "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)", "role": "search", "fetch": True},
    "Perplexity-User": {"ua": "Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)", "role": "user", "fetch": True},
    "Googlebot": {"ua": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "role": "search", "fetch": True},
    "Bingbot": {"ua": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "role": "search", "fetch": True},
    "Google-Extended": {"ua": "", "role": "training", "fetch": False},
    "Applebot-Extended": {"ua": "", "role": "training", "fetch": False},
    "CCBot": {"ua": "CCBot/2.0 (https://commoncrawl.org/faq/)", "role": "training", "fetch": True},
    "Applebot": {"ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.1 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)", "role": "search", "fetch": True},
    "Meta-WebIndexer": {"ua": "meta-webindexer/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)", "role": "search", "fetch": True},
    "Meta-ExternalAgent": {"ua": "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)", "role": "training", "fetch": True},
    "Meta-ExternalFetcher": {"ua": "", "role": "user", "fetch": False},
    "Amzn-SearchBot": {"ua": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Amzn-SearchBot/0.1) Chrome/119.0.6045.214 Safari/537.36", "role": "search", "fetch": True},
    "Amazonbot": {"ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_5) AppleWebKit/600.2.5 (KHTML, like Gecko) Version/8.0.2 Safari/600.2.5 (Amazonbot/0.1; +https://developer.amazon.com/support/amazonbot)", "role": "training", "fetch": True},
    "Amzn-User": {"ua": "", "role": "user", "fetch": False},
    "Claude-Agent": {"ua": "", "role": "user", "fetch": False},
    "Google-Agent": {"ua": "", "role": "user", "fetch": False},
}
# Operator table (spec B.3.1.1). robots_authoritative=False: the operator says robots.txt may
# not apply to this fetcher, so the real control is WAF/firewall (GEO-12, owner-only).
BOT_OPERATOR = {
    "Googlebot": "Google", "Google-Extended": "Google", "Google-Agent": "Google", "Bingbot": "Microsoft",
    "OAI-SearchBot": "OpenAI", "GPTBot": "OpenAI", "ChatGPT-User": "OpenAI",
    "Claude-SearchBot": "Anthropic", "ClaudeBot": "Anthropic", "Claude-User": "Anthropic", "Claude-Agent": "Anthropic",
    "PerplexityBot": "Perplexity", "Perplexity-User": "Perplexity",
    "Applebot": "Apple", "Applebot-Extended": "Apple",
    "Meta-WebIndexer": "Meta", "Meta-ExternalAgent": "Meta", "Meta-ExternalFetcher": "Meta",
    "Amzn-SearchBot": "Amazon", "Amazonbot": "Amazon", "Amzn-User": "Amazon", "CCBot": "Common Crawl",
}
ROBOTS_NOT_AUTHORITATIVE = {"ChatGPT-User", "Perplexity-User", "Meta-ExternalFetcher", "Amzn-User", "Claude-Agent", "Google-Agent"}
for _name, _spec in AI_BOTS.items():
    _spec["operator"] = BOT_OPERATOR.get(_name, "Other")
    _spec["robots_authoritative"] = _name not in ROBOTS_NOT_AUTHORITATIVE
AI_BOT_NAMES = list(AI_BOTS.keys()) + [
    "anthropic-ai", "MistralAI-User", "DuckAssistBot", "cohere-ai",
]
UA_MOBILE = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"
GOOGLEBOT_LIMIT = 2 * 1024 * 1024
ROBOTS_LIMIT = 500 * 1024
# Sections that rarely matter for search/AI answers; sampled only after the rest.
LOW_VALUE_SECTION = re.compile(r"(?i)^(jobs?|careers?|vagas?|legal|privacy|privacidade|terms?|termos|layouts?|tags?|category|categoria|author|autor|page|wp-content)$")
IMPORTANT_PATH = re.compile(
    r"(?i)pric|plano|preco|feature|recurso|product|produto|servic|about|sobre|contact|contato|case|portfolio|projet|blog|docs?\b|guide|guia"
)

ANALYTICS_PATTERNS = {
    "gtag/GA4": r"googletagmanager\.com/gtag/js|gtag\s*\(",
    "Google Tag Manager": r"googletagmanager\.com/gtm\.js",
    "Plausible": r"plausible\.io/js|plausible\.js|/js/pa-[\w-]+\.js",
    "Vercel Analytics": r"_vercel/insights|vercel/analytics|@vercel/analytics",
    "Vercel Speed Insights": r"_vercel/speed-insights",
    "Umami": r"umami",
    "PostHog": r"posthog",
    "Matomo": r"matomo",
    "Fathom": r"usefathom",
    "Microsoft Clarity": r"clarity\.ms",
    "Hotjar": r"hotjar",
}

VERIFICATION_META = [
    "google-site-verification",
    "msvalidate.01",
    "yandex-verification",
    "baidu-site-verification",
]

SKIP_TAGS = {"script", "style", "noscript", "svg", "template"}
NAV_TAGS = {"nav", "header", "footer"}
# Framework bindings that hold an anchor's URL when there is no real href (Vue, Alpine, Angular, AngularJS).
JS_BOUND_HREF_ATTRS = (":href", "v-bind:href", "x-bind:href", "[href]", "ng-href", "[attr.href]")

TRACKING_PARAMS = {
    "_pos", "_sid", "_ss", "_kx", "srsltid", "fbclid", "gclid", "gbraid",
    "wbraid", "dclid", "msclkid", "mc_cid", "mc_eid",
}


def norm_url(url: str) -> str:
    """Normalise for dedup/comparison: drop fragment and tracking/UTM params, sort
    the query, lowercase the host and keep the trailing slash (many platforms treat
    it as canonical; stripping it would create false canonical mismatches)."""
    p = urllib.parse.urlparse(url)
    scheme = (p.scheme or "https").lower()
    host = (p.hostname or "").lower()
    port = f":{p.port}" if p.port and p.port not in (80, 443) else ""
    path = p.path or "/"
    params = []
    for key, value in urllib.parse.parse_qsl(p.query, keep_blank_values=True):
        kl = key.lower()
        if kl.startswith("utm_") or kl in TRACKING_PARAMS:
            continue
        params.append((key, value))
    params.sort()
    query = urllib.parse.urlencode(params)
    return urllib.parse.urlunparse((scheme, host + port, path, "", query, ""))


def same_url(a: str, b: str) -> bool:
    return norm_url(a) == norm_url(b)


class RedirectRecorder(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        super().__init__()
        self.history = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.history.append({"from": req.full_url, "status": code, "to": newurl})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


PROBES: list[dict] = []


def fetch(url: str, ua: str = UA_BROWSER, timeout: int = 15, max_bytes: int = 6_000_000, purpose: str = "page",
          method: str = "GET", headers: dict | None = None, data: bytes | None = None, keep_body: bool = False) -> dict:
    req_headers = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.5",
        "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip",
    }
    req_headers.update(headers or {})
    req = urllib.request.Request(url, headers=req_headers, method=method, data=data)
    recorder = RedirectRecorder()
    opener = urllib.request.build_opener(recorder)
    started = time.time()
    status = None
    resp_headers = {}
    header_bytes = 0
    body = b""
    error = None
    final_url = url

    def head_size(raw_items) -> int:
        return 15 + sum(len(k) + len(v) + 4 for k, v in raw_items)

    try:
        with opener.open(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            header_bytes = head_size(resp.headers.items())
            final_url = resp.geturl()
            body = b"" if method == "HEAD" else resp.read(max_bytes)
    except urllib.error.HTTPError as exc:
        status = exc.code
        resp_headers = {k.lower(): v for k, v in exc.headers.items()}
        header_bytes = head_size(exc.headers.items())
        final_url = exc.geturl() if hasattr(exc, "geturl") else url
        try:
            body = b"" if method == "HEAD" else exc.read(max_bytes)
        except Exception:
            body = b""
        error = f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"
    encoding = resp_headers.get("content-encoding", "").lower()
    if "gzip" in encoding:
        try:
            body = gzip.decompress(body)
        except Exception:
            pass
    charset = "utf-8"
    ctype = resp_headers.get("content-type", "")
    m = re.search(r"charset=([\w-]+)", ctype, re.I)
    if m:
        charset = m.group(1)
    try:
        text = body.decode(charset, errors="replace")
    except LookupError:
        text = body.decode("utf-8", errors="replace")
    result = {
        "requested_url": url,
        "final_url": final_url,
        "status": status,
        "headers": resp_headers,
        "header_bytes": header_bytes,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "text": text,
        "error": error,
        "elapsed_ms": round((time.time() - started) * 1000),
        "redirect_history": recorder.history,
    }
    if keep_body:
        result["body"] = body
    PROBES.append({
        "id": len(PROBES) + 1, "url": url, "purpose": purpose, "method": method,
        "ua": "browser" if ua == UA_BROWSER else ua[:70], "status": status, "hops": len(recorder.history),
        "final_url": final_url if final_url != url else None,
    })
    result["probe_id"] = len(PROBES)
    return result


def redirect_summary(res: dict | None) -> dict:
    hist = (res or {}).get("redirect_history") or []
    statuses = [h["status"] for h in hist]
    final = (res or {}).get("final_url") or ""
    return {
        "hops": len(hist),
        "statuses": statuses,
        "permanent": bool(hist) and all(x in (301, 308) for x in statuses),
        "temporary": sum(1 for x in statuses if x in (302, 303, 307)),
        "ends_https": final.lower().startswith("https://"),
    }


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_attrs: dict = {}
        self.meta: list[dict] = []
        self.links: list[dict] = []
        self.title_parts: list[str] = []
        self.headings: dict[str, list[str]] = {f"h{i}": [] for i in range(1, 7)}
        self.heading_sequence: list[str] = []
        self.ids: set[str] = set()
        self._heading_tag: str | None = None
        self._heading_buf: list[str] = []
        self._in_title = False
        self.anchors: list[dict] = []
        self._anchor_buf: list[str] = []
        self._anchor_href: str | None = None
        self._anchor_attrs: dict = {}
        self.imgs: list[dict] = []
        self.times: list[dict] = []
        self.scripts_src: list[str] = []
        self.inline_script_bytes = 0
        self.inline_script_count = 0
        self.inline_script_samples: list[str] = []
        self.stylesheets: list[str] = []
        self.jsonld_blocks: list[str] = []
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []
        self._in_script = False
        self._script_is_jsonld = False
        self._in_style = False
        self._skip_depth = 0
        self._in_head = False
        self.text_parts: list[str] = []
        self.counts = Counter()
        self.aria_labelledby = 0
        self.details = 0
        self.summary = 0
        self.preload_links: list[dict] = []
        self.alternate_links: list[dict] = []
        self.data_nosnippet = 0
        self._anchor_open = False
        self._anchor_imgs: list[dict] = []
        self.anchors_nohref: list[dict] = []
        self.canonical_links: list[dict] = []
        self.icons: list[dict] = []
        self._seen_body = False
        self.video_tags = 0
        self.iframes: list[str] = []
        self.css_background_inline = 0
        self._nav_depth = 0
        self._anchor_in_nav = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if "background-image" in a.get("style", "").lower():
            self.css_background_inline += 1
        if tag == "video":
            self.video_tags += 1
        elif tag == "iframe" and a.get("src"):
            self.iframes.append(a["src"])
        if "data-nosnippet" in a:
            self.data_nosnippet += 1
        if tag in NAV_TAGS:
            self._nav_depth += 1
        if a.get("id"):
            self.ids.add(a["id"])
        elif tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        if tag == "html" and not self.html_attrs:
            self.html_attrs = a
        if tag == "head":
            self._in_head = True
        if tag == "body":
            self._in_head = False
            self._seen_body = True
        if tag == "meta":
            self.meta.append(a)
        elif tag == "link":
            self.links.append(a)
            rel = a.get("rel", "").lower()
            if "stylesheet" in rel:
                self.stylesheets.append(a.get("href", ""))
            if "preload" in rel:
                self.preload_links.append(a)
            if "alternate" in rel:
                self.alternate_links.append(a)
            rel_tokens = rel.split()
            if "canonical" in rel_tokens:
                self.canonical_links.append({"href": a.get("href", ""), "in_head": not self._seen_body})
            if any(t in ("icon", "shortcut", "apple-touch-icon", "mask-icon") for t in rel_tokens) or "icon" in rel_tokens:
                self.icons.append({"rel": rel, "href": a.get("href", ""), "sizes": a.get("sizes", ""), "type": a.get("type", "")})
        elif tag == "title":
            self._in_title = True
        elif tag in self.headings:
            self._heading_tag = tag
            self._heading_buf = []
        elif tag == "a":
            self._anchor_open = True
            self._anchor_href = a.get("href")
            self._anchor_attrs = a
            self._anchor_in_nav = self._nav_depth > 0
            self._anchor_buf = []
            self._anchor_imgs = []
        elif tag == "img":
            self.imgs.append(a)
            if self._anchor_open:
                self._anchor_imgs.append(a)
        elif tag == "time":
            self.times.append(a)
        elif tag == "script":
            self._in_script = True
            self._script_is_jsonld = "ld+json" in a.get("type", "").lower()
            self._in_jsonld = self._script_is_jsonld
            self._jsonld_buf = []
            if a.get("src"):
                self.scripts_src.append(a["src"])
            else:
                self.inline_script_count += 1
            self._skip_depth += 1
            self.counts["script"] += 1
        elif tag == "style":
            self._in_style = True
            self._skip_depth += 1
        elif tag in SKIP_TAGS:
            self._skip_depth += 1
        for landmark in ("header", "nav", "main", "section", "article", "footer", "aside"):
            if tag == landmark:
                self.counts[landmark] += 1
        for structural in ("ul", "ol", "dl", "table", "form", "figure", "picture"):
            if tag == structural:
                self.counts[structural] += 1
        if tag == "details":
            self.details += 1
        elif tag == "summary":
            self.summary += 1
        if "aria-labelledby" in a or "aria-label" in a:
            self.aria_labelledby += 1
        if "itemtype" in a or "itemprop" in a:
            self.counts["microdata_attrs"] += 1

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in NAV_TAGS and self._nav_depth > 0:
            self._nav_depth -= 1
        if tag == "head":
            self._in_head = False
        elif tag == "title":
            self._in_title = False
        elif tag in self.headings and self._heading_tag == tag:
            text = re.sub(r"\s+", " ", "".join(self._heading_buf)).strip()
            if text:
                self.headings[tag].append(text)
                self.heading_sequence.append(tag)
            self._heading_tag = None
            self._heading_buf = []
        elif tag == "a" and self._anchor_open:
            text = re.sub(r"\s+", " ", "".join(self._anchor_buf)).strip()
            alt_text = next(((i.get("alt") or "").strip() for i in self._anchor_imgs if (i.get("alt") or "").strip()), "")
            aria = (self._anchor_attrs.get("aria-label") or "").strip()
            title_attr = (self._anchor_attrs.get("title") or "").strip()
            if text:
                name_src = "text"
            elif aria:
                name_src = "aria-label"
            elif title_attr:
                name_src = "title"
            elif alt_text:
                name_src = "img-alt"
            else:
                name_src = None
            extra = {
                "accessible_text": (text or aria or title_attr or alt_text)[:200],
                "accessible_src": name_src,
                "labelledby": (self._anchor_attrs.get("aria-labelledby") or "").strip(),
                "named": bool(self._anchor_attrs.get("name") or self._anchor_attrs.get("id")),
                "onclick": "onclick" in self._anchor_attrs,
                "img_count": len(self._anchor_imgs),
                "img_alt_missing": any(not (i.get("alt") or "").strip() for i in self._anchor_imgs),
            }
            if self._anchor_in_nav:
                extra["in_nav"] = True
            if self._anchor_href is None:
                bound = next((k for k in JS_BOUND_HREF_ATTRS if k in self._anchor_attrs), None)
                if bound:
                    extra["bound_href"] = f"{bound}={self._anchor_attrs[bound]}"[:100]
                self.anchors_nohref.append({"text": text[:80], **extra})
            else:
                self.anchors.append({"href": self._anchor_href, "text": text[:200], **extra, **{k: self._anchor_attrs.get(k) for k in ("rel", "hreflang", "target") if self._anchor_attrs.get(k)}})
            self._anchor_open = False
            self._anchor_href = None
            self._anchor_buf = []
            self._anchor_attrs = {}
            self._anchor_imgs = []
        elif tag == "script":
            if self._in_script:
                if self._script_is_jsonld:
                    raw = "".join(self._jsonld_buf).strip()
                    if raw:
                        self.jsonld_blocks.append(raw)
                elif self.inline_script_count:
                    sample = "".join(self._jsonld_buf)
                    if sample and len(self.inline_script_samples) < 5:
                        self.inline_script_samples.append(sample[:300])
            self._in_script = False
            self._script_is_jsonld = False
            self._in_jsonld = False
            self._jsonld_buf = []
            if self._skip_depth > 0:
                self._skip_depth -= 1
        elif tag == "style":
            self._in_style = False
            if self._skip_depth > 0:
                self._skip_depth -= 1
        elif tag in SKIP_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1

    def handle_data(self, data):
        if self._in_script:
            # data is captured in buffer both for json-ld and inline samples
            self._jsonld_buf.append(data)
            if not self._script_is_jsonld:
                self.inline_script_bytes += len(data.encode("utf-8", errors="ignore"))
            return
        if self._in_title:
            self.title_parts.append(data)
            return
        if self._heading_tag:
            self._heading_buf.append(data)
        if self._anchor_open:
            self._anchor_buf.append(data)
        if not self._in_head and self._skip_depth == 0 and not self._in_style:
            self.text_parts.append(data)


def compact_val(v, depth=0):
    if isinstance(v, str):
        return v[:400]
    if isinstance(v, (int, float, bool)) or v is None:
        return v
    if isinstance(v, list):
        out = [compact_val(x, depth + 1) for x in v[:15]]
        if len(v) > 15:
            out.append("…")
        return out
    if isinstance(v, dict):
        if depth > 2:
            return {k: v.get(k) for k in ("@type", "@id", "name", "url") if v.get(k) is not None}
        keys = [
            "@type", "@id", "name", "url", "description", "jobTitle", "email", "telephone",
            "image", "sameAs", "knowsAbout", "inLanguage", "datePublished", "dateModified",
            "areaServed", "priceRange", "address", "founder", "author", "publisher", "provider",
            "mainEntity", "isPartOf", "hasOccupation", "worksFor", "alumniOf", "award",
            "nationality", "acceptedAnswer", "step", "itemListElement", "itemOffered", "logo",
            "startDate", "endDate", "operatingSystem", "applicationCategory", "offers",
        ]
        out = {}
        for k in keys:
            if k in v:
                out[k] = compact_val(v[k], depth + 1)
        if not out:
            for k in list(v)[:8]:
                if k != "@context":
                    out[k] = compact_val(v[k], depth + 1)
        return out
    return str(v)[:400]


def analyze_jsonld(blocks: list[str]) -> dict:
    errors: list[str] = []
    nodes_raw: list[dict] = []
    for idx, raw in enumerate(blocks):
        try:
            data = json.loads(raw)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"bloco {idx + 1}: {exc}")
            continue
        stack = [data]
        while stack:
            cur = stack.pop()
            if isinstance(cur, dict):
                if "@type" in cur:
                    nodes_raw.append(cur)
                for key, val in cur.items():
                    if key != "@context" and isinstance(val, (dict, list)):
                        stack.append(val)
            elif isinstance(cur, list):
                stack.extend(cur)
    type_counts = Counter()
    ids: list[str] = []
    same_as: list[str] = []
    dates: dict[str, list] = {"datePublished": [], "dateModified": []}
    languages: list[str] = []
    faq_questions: list[str] = []
    howto_steps: list[str] = []
    names: list[str] = []
    for node in nodes_raw:
        types = node.get("@type")
        if isinstance(types, list):
            for t in types:
                type_counts[str(t)] += 1
        elif types:
            type_counts[str(types)] += 1
        nid = node.get("@id")
        if isinstance(nid, str) and nid not in ids:
            ids.append(nid)
        sa = node.get("sameAs")
        if isinstance(sa, str) and sa not in same_as:
            same_as.append(sa)
        elif isinstance(sa, list):
            for u in sa:
                if isinstance(u, str) and u not in same_as:
                    same_as.append(u)
        for key in ("datePublished", "dateModified"):
            if key in node and isinstance(node[key], str):
                dates[key].append(node[key])
        lang = node.get("inLanguage")
        if isinstance(lang, str) and lang not in languages:
            languages.append(lang)
        elif isinstance(lang, list):
            for item in lang:
                if isinstance(item, str) and item not in languages:
                    languages.append(item)
        if "FAQPage" in (types if isinstance(types, list) else [types]):
            for q in node.get("mainEntity") or []:
                if isinstance(q, dict) and q.get("name"):
                    faq_questions.append(str(q["name"]))
        if "HowTo" in (types if isinstance(types, list) else [types]):
            for s in node.get("step") or []:
                if isinstance(s, dict):
                    howto_steps.append(str(s.get("name") or s.get("text") or ""))
        if isinstance(node.get("name"), str) and str(types) in ("Person", "Organization", "ProfessionalService", "LocalBusiness"):
            if node["name"] not in names:
                names.append(node["name"])
    summaries = [compact_val(n) for n in nodes_raw[:120]]
    return {
        "blocks": len(blocks),
        "errors": errors,
        "types": sorted(type_counts.keys()),
        "type_counts": dict(type_counts),
        "ids": ids[:120],
        "same_as": same_as,
        "dates": dates,
        "in_languages": languages,
        "faq_questions": faq_questions,
        "faq_count": len(faq_questions),
        "howto_step_count": len(howto_steps),
        "howto_steps": howto_steps[:20],
        "entity_names": names,
        "nodes": summaries,
    }


# ---------------------------------------------------------------------------
# v3 helpers: structured data, directives, dates, links, sizes, images, hreflang
# ---------------------------------------------------------------------------

ISO_639_1 = set(
    "aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en eo es et eu "
    "fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kg ki kj kk kl km kn "
    "ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn no nr nv ny oc oj om or os "
    "pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to tr ts tt tw "
    "ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu".split()
)
ISO_3166_1 = set(
    "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG "
    "CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL "
    "GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA "
    "LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP "
    "NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV "
    "SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW".split()
)


def valid_hreflang(code: str) -> bool:
    """x-default or language[-Script][-REGION]: ISO 639-1 (or 3-letter) language, ISO 3166-1 alpha-2 or UN M.49 region."""
    if not code:
        return False
    if code.lower() == "x-default":
        return True
    m = re.fullmatch(r"([A-Za-z]{2,3})(?:-([A-Za-z]{4}))?(?:-([A-Za-z]{2}|\d{3}))?", code)
    if not m:
        return False
    lang, _script, region = m.groups()
    if len(lang) == 2 and lang.lower() not in ISO_639_1:
        return False
    if region and not region.isdigit() and region.upper() not in ISO_3166_1:
        return False
    return True


def url_hygiene(url: str) -> list[str]:
    """SEO-31 signals on one URL (no fetch)."""
    p = urllib.parse.urlparse(url)
    issues: list[str] = []
    if "_" in p.path:
        issues.append("underscore")
    if re.search(r"[A-Z]", p.path):
        issues.append("uppercase")
    if re.search(r"(?i)(phpsessid|jsessionid|sessionid|sid|session_id)=", p.query) or re.search(r"(?i);jsessionid=", p.path):
        issues.append("session_id")
    if p.fragment:
        issues.append("fragment")
    if len(urllib.parse.parse_qsl(p.query)) >= 4:
        issues.append("many_params")
    if re.search(r"[ \"<>{}|\\^`]", url):
        issues.append("unencoded_chars")
    return issues


W3C_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?)?)?$")

# --- structured data (spec A.3.10.1) ---------------------------------------
LOCAL_TYPES = {
    "LocalBusiness", "Restaurant", "Store", "ProfessionalService", "Dentist", "Physician", "MedicalBusiness", "LegalService",
    "AutoRepair", "HealthAndBeautyBusiness", "HairSalon", "BarOrPub", "CafeOrCoffeeShop", "Hotel", "LodgingBusiness",
    "RealEstateAgent", "FinancialService", "AccountingService", "Bakery", "ElectronicsStore", "ClothingStore", "HomeAndConstructionBusiness",
    "Plumber", "Electrician", "GroceryStore", "TravelAgency", "SportsActivityLocation", "GymOrHealthClub",
}
ORG_TYPES = LOCAL_TYPES | {"Organization", "Corporation", "NGO", "OnlineStore", "EducationalOrganization"}
_ARTICLE = {"required": [], "recommended": ["author", "datePublished", "dateModified", "headline", "image"]}
SCHEMA_RULES: dict[str, dict] = {
    "Article": _ARTICLE, "NewsArticle": _ARTICLE, "BlogPosting": _ARTICLE,
    "Organization": {"recommended": ["logo", "sameAs", "contactPoint"]},
    "WebSite": {"required": ["name", "url"]},
    "LocalBusiness": {"required": ["name", "address"], "recommended": ["geo", "openingHoursSpecification", "telephone"]},
    "Product": {"required": ["name"], "one_of": [["review", "aggregateRating", "offers"]], "if_present": {"offers": ["price"]},
                "recommended": ["image"]},
    "Review": {"required": ["author", "reviewRating.ratingValue"], "needs_item": True},
    "AggregateRating": {"required": ["ratingValue"], "required_any": [["ratingCount", "reviewCount"]], "needs_item": True},
    "Event": {"required": ["name", "startDate", "location"], "if_present": {"location": ["address", "name"]}},
    "ProfilePage": {"required": ["mainEntity", "name"]},
    "DiscussionForumPosting": {"required": ["author.name", "datePublished"], "one_of": [["text", "image", "video"]]},
    "SoftwareApplication": {"required": ["name", "offers.price"], "one_of": [["aggregateRating", "review"]]},
    "VideoObject": {"required": ["name", "thumbnailUrl", "uploadDate"]},
    "Dataset": {"required": ["name", "description"]},
    "ImageObject": {"required": ["contentUrl"], "one_of": [["creator", "creditText", "copyrightNotice", "license"]], "top_only": True},
}


def _present(v) -> bool:
    return v not in (None, "", [], {})


def _has(node, path: str) -> bool:
    head, _, rest = path.partition(".")
    if not isinstance(node, dict) or not _present(node.get(head)):
        return False
    if not rest:
        return True
    val = node[head]
    items = val if isinstance(val, list) else [val]
    return any(_has(i, rest) for i in items)


def _walk_nodes(data, top=True, parent_prop=None):
    if isinstance(data, list):
        for item in data:
            yield from _walk_nodes(item, top, parent_prop)
    elif isinstance(data, dict):
        if "@graph" in data:
            yield from _walk_nodes(data["@graph"], top, None)
        if "@type" in data:
            yield data, top, parent_prop
        for key, val in data.items():
            if key not in ("@context", "@graph") and isinstance(val, (dict, list)):
                yield from _walk_nodes(val, False, key)


def schema_check(blocks: list[str]) -> dict:
    """Which required/recommended properties are missing per JSON-LD item of a type in A.3.10.1."""
    items: list[dict] = []
    errors: list[str] = []
    website = {"present": False, "has_name": False, "has_url": False}
    self_serving = False
    paywall = False
    for idx, raw in enumerate(blocks):
        try:
            data = json.loads(raw)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"bloco {idx + 1}: {exc}")
            continue
        for node, top, parent_prop in _walk_nodes(data):
            types = node.get("@type")
            types = types if isinstance(types, list) else [types]
            types = [str(t) for t in types if t]
            if str(node.get("isAccessibleForFree")).lower() == "false":
                paywall = True
            if any(t in ORG_TYPES for t in types) and (_present(node.get("aggregateRating")) or _present(node.get("review"))):
                self_serving = True
            if "WebSite" in types and not website["present"]:
                website = {"present": True, "has_name": _present(node.get("name")), "has_url": _present(node.get("url"))}
            for t in types:
                key = "LocalBusiness" if t in LOCAL_TYPES else t
                if t == "BreadcrumbList":
                    items.append(_check_breadcrumb(node, top))
                    continue
                rules = SCHEMA_RULES.get(key)
                if not rules or (rules.get("top_only") and not top):
                    continue
                missing_required = [p for p in rules.get("required", []) if not _has(node, p)]
                for group in rules.get("required_any", []):
                    if not any(_has(node, g) for g in group):
                        missing_required.append("|".join(group))
                for parent, subs in rules.get("if_present", {}).items():
                    if _has(node, parent):
                        missing_required += [f"{parent}.{sub}" for sub in subs if not _has(node, f"{parent}.{sub}")]
                if rules.get("needs_item") and parent_prop not in ("aggregateRating", "review") and not _has(node, "itemReviewed"):
                    missing_required.append("itemReviewed")
                if key == "Dataset" and _has(node, "description"):
                    n = len(str(node.get("description")))
                    if not 50 <= n <= 5000:
                        missing_required.append("description(50-5000 chars)")
                missing_one_of = ["|".join(g) for g in rules.get("one_of", []) if not any(_has(node, x) for x in g)]
                recommended = [p for p in rules.get("recommended", []) if not _has(node, p)] if top else []
                items.append({"type": t, "top_level": top, "missing_required": missing_required,
                              "missing_one_of": missing_one_of, "missing_recommended": recommended})
    return {
        "items": items[:60],
        "parse_errors": errors,
        "website_node": website,
        "self_serving_review": self_serving,
        "paywall_markup": paywall,
        "items_with_missing_required": sum(1 for i in items if i["missing_required"] or i["missing_one_of"]),
    }


def _check_breadcrumb(node: dict, top: bool) -> dict:
    elems = node.get("itemListElement")
    elems = elems if isinstance(elems, list) else ([elems] if elems else [])
    missing: list[str] = []
    if len(elems) < 2:
        missing.append("itemListElement(>=2)")
    for n, el in enumerate(elems, 1):
        if not isinstance(el, dict):
            continue
        if not _present(el.get("position")):
            missing.append(f"itemListElement[{n}].position")
        if not (_present(el.get("name")) or _has(el, "item.name")):
            missing.append(f"itemListElement[{n}].name")
        if n < len(elems) and not _present(el.get("item")):
            missing.append(f"itemListElement[{n}].item")
    return {"type": "BreadcrumbList", "top_level": top, "missing_required": missing, "missing_one_of": [], "missing_recommended": []}


# --- robots meta / X-Robots-Tag (SEO-07/09, GEO-01/07/10) ------------------
DIRECTIVE_KEYWORDS = r"index|noindex|follow|nofollow|none|all|nosnippet|noarchive|nocache|noimageindex|notranslate|max-[a-z-]+|unavailable_after"


def _directive_tokens(value: str) -> list[tuple[str | None, str]]:
    """Split a robots/X-Robots-Tag value into (bot scope, token). Scope is None when the token applies to everyone."""
    if not value:
        return []
    out: list[tuple[str | None, str]] = []
    unavailable = None
    m = re.search(rf"unavailable_after\s*:\s*(.+?)(?=,\s*(?:{DIRECTIVE_KEYWORDS})\b|$)", value, re.I | re.S)
    if m:
        unavailable = m.group(1).strip()
        value = value[:m.start()] + value[m.end():]
    scope = None
    for part in value.split(","):
        token = part.strip().lower()
        if not token:
            continue
        mm = re.match(r"^([a-z0-9_-]+)\s*:\s*(.*)$", token)
        if mm and not mm.group(1).startswith("max-") and mm.group(1) not in ("unavailable_after",):
            scope, token = mm.group(1), mm.group(2).strip()
        out.append((scope, token))
    if unavailable:
        out.append((None, f"unavailable_after:{unavailable}"))
    return out


def _parse_http_or_iso_date(raw: str):
    try:
        dt = email.utils.parsedate_to_datetime(raw)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:  # noqa: BLE001
        pass
    d, tz, dt = parse_iso_datetime(raw)
    if dt is not None:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return None


def robots_directives(meta_robots: str, meta_googlebot: str, meta_bingbot: str, x_robots: str) -> dict:
    sources = {"meta robots": _directive_tokens(meta_robots), "meta googlebot": _directive_tokens(meta_googlebot),
               "meta bingbot": _directive_tokens(meta_bingbot), "X-Robots-Tag": _directive_tokens(x_robots)}
    restrictive: set[str] = set()
    unavailable_after = None
    families: dict[str, dict[str, str]] = {}
    google_tokens: list[str] = []
    for src, toks in sources.items():
        for scope, tok in toks:
            if scope not in (None, "googlebot", "google") and src == "X-Robots-Tag":
                continue
            if src == "meta bingbot":
                continue
            google_tokens.append(tok)
            if tok.startswith("unavailable_after:"):
                unavailable_after = tok.split(":", 1)[1].strip()
                continue
            if tok in ("noindex", "none", "nofollow", "nosnippet", "noarchive", "nocache", "noimageindex", "notranslate"):
                restrictive.add(tok)
            m = re.fullmatch(r"(max-snippet|max-image-preview|max-video-preview)\s*:\s*(\S+)", tok)
            if m:
                fam, val = m.groups()
                families.setdefault(fam, {})[src] = val
                if fam == "max-image-preview" and val in ("none", "standard"):
                    restrictive.add(f"{fam}:{val}")
                elif fam != "max-image-preview" and val != "-1":
                    restrictive.add(f"{fam}:{val}")
            if tok in ("index", "noindex", "none", "all"):
                fam_val = "noindex" if tok in ("noindex", "none") else "index"
                families.setdefault("indexing", {})[src] = fam_val
            if tok in ("follow", "nofollow"):
                families.setdefault("following", {})[src] = tok
    conflicts = [f"{fam}: " + " vs ".join(f"{s}={v}" for s, v in vals.items())
                 for fam, vals in families.items() if len(set(vals.values())) > 1]
    expired = False
    if unavailable_after:
        dt = _parse_http_or_iso_date(unavailable_after)
        expired = bool(dt and dt < datetime.now(timezone.utc))
    return {
        "restrictive": sorted(restrictive),
        "noindex": bool({"noindex", "none"} & set(google_tokens)),
        "unavailable_after": unavailable_after,
        "unavailable_after_expired": expired,
        "conflicts": conflicts,
        "sources": {k: [(f"{sc}:" if sc else "") + t for sc, t in v] for k, v in sources.items() if v},
    }


def ai_prefs(meta_bingbot: str, x_robots: str, meta_robots: str) -> dict:
    x_tokens = _directive_tokens(x_robots)
    x_ai = [(f"{sc}:" if sc else "") + t for sc, t in x_tokens if "ai-" in t]
    all_tokens = {t for _, t in x_tokens} | {t for _, t in _directive_tokens(meta_robots)} | {t for _, t in _directive_tokens(meta_bingbot)}
    return {"bingbot_meta": meta_bingbot or None, "x_robots_ai": x_ai,
            "noarchive": "noarchive" in all_tokens or "none" in all_tokens, "nocache": "nocache" in all_tokens,
            "noindex_any_agent": bool({"noindex", "none"} & all_tokens)}


# --- dates (SEO-35/48) ----------------------------------------------------
MONTHS = {"jan": 1, "feb": 2, "fev": 2, "mar": 3, "apr": 4, "abr": 4, "may": 5, "mai": 5, "jun": 6, "jul": 7, "aug": 8, "ago": 8,
          "sep": 9, "set": 9, "oct": 10, "out": 10, "nov": 11, "dec": 12, "dez": 12}


def parse_iso_datetime(raw: str):
    """-> (date | None, has_timezone, datetime | None). Accepts date-only and full ISO 8601."""
    raw = (raw or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2})?)?$", raw)
    if not m:
        return None, False, None
    y, mo, d, hh, mi, ss, tz = m.groups()
    try:
        day = date(int(y), int(mo), int(d))
    except ValueError:
        return None, False, None
    if hh is None:
        return day, False, None
    tzinfo = None
    if tz:
        if tz == "Z":
            tzinfo = timezone.utc
        else:
            sign = 1 if tz[0] == "+" else -1
            digits = tz[1:].replace(":", "")
            tzinfo = timezone(sign * timedelta(hours=int(digits[:2]), minutes=int(digits[2:])))
    dt = datetime(day.year, day.month, day.day, int(hh), int(mi), int(ss or 0), tzinfo=tzinfo)
    return day, bool(tz), dt


def visible_dates(text: str, time_values: list[str]) -> list[str]:
    found: set[str] = set()
    for v in time_values:
        d, _, _ = parse_iso_datetime(v)
        if d:
            found.add(d.isoformat())
    head = text[:3000]
    for y, mo, d in re.findall(r"\b((?:19|20)\d{2})-(\d{2})-(\d{2})\b", head):
        try:
            found.add(date(int(y), int(mo), int(d)).isoformat())
        except ValueError:
            pass
    for d, mo, y in re.findall(r"\b(\d{1,2})[/.](\d{1,2})[/.]((?:19|20)\d{2})\b", head):
        try:
            found.add(date(int(y), int(mo), int(d)).isoformat())
        except ValueError:
            pass
    for d, name, y in re.findall(r"\b(\d{1,2})\s+(?:de\s+)?([A-Za-zçãéú]{3,10})\.?,?\s+(?:de\s+)?((?:19|20)\d{2})\b", head):
        mo = MONTHS.get(name[:3].lower())
        if mo:
            try:
                found.add(date(int(y), mo, int(d)).isoformat())
            except ValueError:
                pass
    for name, d, y in re.findall(r"\b([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+((?:19|20)\d{2})\b", head):
        mo = MONTHS.get(name[:3].lower())
        if mo:
            try:
                found.add(date(int(y), mo, int(d)).isoformat())
            except ValueError:
                pass
    return sorted(found)


def date_issues(d: dict) -> list[str]:
    """Consistency between visible date, JSON-LD, sitemap lastmod and Last-Modified for one URL."""
    issues: list[str] = []
    pub_raw, mod_raw = d.get("date_published"), d.get("date_modified")
    pub_d, pub_tz, pub_dt = parse_iso_datetime(pub_raw) if pub_raw else (None, False, None)
    mod_d, mod_tz, mod_dt = parse_iso_datetime(mod_raw) if mod_raw else (None, False, None)
    today = datetime.now(timezone.utc).date()
    if pub_dt is not None and not pub_tz:
        issues.append("published_no_timezone")
    if mod_dt is not None and not mod_tz:
        issues.append("modified_no_timezone")
    if pub_d and mod_d and mod_d < pub_d:
        issues.append("modified_before_published")
    if (pub_d and pub_d > today) or (mod_d and mod_d > today):
        issues.append("future_date")
    visible = set(d.get("visible") or [])
    if visible and (pub_d or mod_d) and not ({pub_d.isoformat() if pub_d else None, mod_d.isoformat() if mod_d else None} & visible):
        issues.append("visible_vs_published")
    lm = d.get("sitemap_lastmod")
    lm_d, _, _ = parse_iso_datetime(lm) if lm else (None, False, None)
    if lm_d and mod_d and abs((lm_d - mod_d).days) > 1:
        issues.append("sitemap_lastmod_vs_modified")
    hdr = d.get("last_modified_header")
    if hdr and lm_d:
        hdt = _parse_http_or_iso_date(hdr)
        if hdt and abs((hdt.date() - lm_d).days) > 1:
            issues.append("header_vs_sitemap_lastmod")
    return issues


# --- links (SEO-27/29/30/77) ----------------------------------------------
GENERIC_ANCHORS = {
    "click here", "clique aqui", "clique", "here", "aqui", "read more", "leia mais", "saiba mais", "learn more", "more", "mais",
    "link", "this link", "veja mais", "ver mais", "continue reading", "continue lendo", "continuar lendo", "details", "detalhes",
}


def resolve_labelledby(ids: str, html: str) -> str:
    """Simple aria-labelledby: text of elements by id, only when the element has no nested tags."""
    parts = []
    for i in ids.split():
        m = re.search(r"<(\w+)\b[^>]*\bid\s*=\s*[\"']" + re.escape(i) + r"[\"'][^>]*>([^<]*)</\1>", html or "", re.I)
        if m and m.group(2).strip():
            parts.append(m.group(2).strip())
    return " ".join(parts)


def parse_meta_refresh(content: str | None) -> dict | None:
    if content is None:
        return None
    m = re.match(r"\s*(\d+(?:\.\d+)?)\s*(?:[;,]\s*(?:url\s*=\s*)?[\"']?([^\"']*)[\"']?)?\s*$", content, re.I)
    if not m:
        return {"delay": None, "target": None, "raw": content[:200]}
    return {"delay": int(float(m.group(1))), "target": (m.group(2) or "").strip() or None, "raw": content[:200]}


def link_quality(parser: PageParser, html: str = "") -> dict:
    # nohref: <a> with no href and no framework binding (js_bound_href holds those); disjoint counts.
    bound = [a for a in parser.anchors_nohref if a.get("bound_href")]
    nohref = [a for a in parser.anchors_nohref if not a.get("named") and not a.get("bound_href")]
    js = [a for a in parser.anchors if (a.get("href") or "").strip().lower().startswith("javascript:")]
    hashes = [a for a in parser.anchors if (a.get("href") or "").strip() in ("#", "#!") or (a.get("href") or "").strip().startswith("#!")]
    # in-page jumps (#section): crawlable-neutral, common on one-page sites; disjoint from hash_only_count
    fragments = [a for a in parser.anchors if (a.get("href") or "").strip().startswith("#") and a not in hashes]
    onclick = [a for a in parser.anchors if a.get("onclick")]
    for a in parser.anchors:
        if not a.get("accessible_text") and a.get("labelledby"):
            lbl = resolve_labelledby(a["labelledby"], html)
            if lbl:
                a["accessible_text"], a["accessible_src"] = lbl[:200], "aria-labelledby"
    empty = [a for a in parser.anchors if not a.get("accessible_text")]
    generic = [a for a in parser.anchors if re.sub(r"[^\w\s]", "", (a.get("accessible_text") or "").lower()).strip() in GENERIC_ANCHORS]
    long_ = [a for a in parser.anchors if len(a.get("text") or "") > 120]
    img_noalt = [a for a in parser.anchors if not a.get("accessible_text") and a.get("img_count")]
    return {
        "nohref_count": len(nohref), "javascript_count": len(js), "hash_only_count": len(hashes), "onclick_count": len(onclick),
        "empty_anchor_count": len(empty), "generic_anchor_count": len(generic), "long_anchor_count": len(long_),
        "img_link_without_alt": len(img_noalt),
        "js_bound_href": {"count": len(bound), "examples": [a["bound_href"] for a in bound[:5]]},
        "fragment_only": {"count": len(fragments), "examples": [a["href"].strip() for a in fragments[:5]]},
        "named_without_visible_text": sum(1 for a in parser.anchors if a.get("accessible_text") and not a.get("text")),
        "samples": {
            "nohref": [a.get("text") for a in nohref[:3]], "javascript": [a["href"] for a in js[:3]],
            "empty": [a["href"] for a in empty[:3]], "generic": [f"{a['accessible_text']} -> {a['href']}" for a in generic[:3]],
        },
    }


def external_rel(parser: PageParser, url: str, site_host: str) -> dict:
    out = {"total": 0, "nofollow": 0, "sponsored": 0, "ugc": 0, "no_rel": 0, "internal_nofollow": 0, "sample_no_rel": []}
    for a in parser.anchors:
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
            continue
        parsed = urllib.parse.urlparse(urllib.parse.urljoin(url, href))
        if not parsed.hostname:
            continue
        rel = (a.get("rel") or "").lower().split()
        if parsed.hostname.lower().endswith(site_host):
            if "nofollow" in rel:
                out["internal_nofollow"] += 1
            continue
        out["total"] += 1
        flagged = False
        for key in ("nofollow", "sponsored", "ugc"):
            if key in rel:
                out[key] += 1
                flagged = True
        if not flagged:
            out["no_rel"] += 1
            if len(out["sample_no_rel"]) < 3:
                out["sample_no_rel"].append(parsed.hostname.lower())
    return out


# --- sizes (SEO-13) ---------------------------------------------------------
def size_info(res: dict, html_text: str) -> dict:
    body_bytes = res.get("bytes") or 0
    header_bytes = res.get("header_bytes") or 0
    low = html_text.lower()
    def pos(pattern: str) -> int:
        m = re.search(pattern, low)
        return m.start() if m else -1

    probes = {
        "title": low.find("<title"),
        "canonical": pos(r"<link[^>]+rel=[\"']?canonical"),
        "meta_robots": pos(r"<meta[^>]+name=[\"']?robots"),
        "jsonld": low.find("application/ld+json"),
    }
    offsets = {k: (len(html_text[:v].encode("utf-8", errors="ignore")) + header_bytes if v >= 0 else None) for k, v in probes.items()}
    past = [k for k, v in offsets.items() if v is not None and v > GOOGLEBOT_LIMIT]
    return {
        "body_bytes": body_bytes, "header_bytes": header_bytes, "total_bytes": body_bytes + header_bytes,
        "over_2mb": body_bytes + header_bytes > GOOGLEBOT_LIMIT, "offsets": offsets, "past_limit": past,
    }


# --- image / favicon dimensions ---------------------------------------------
def image_dims(body: bytes, ctype: str = "", url: str = "") -> tuple[int | None, int | None]:
    try:
        if body[:8] == b"\x89PNG\r\n\x1a\n" and len(body) >= 24:
            return struct.unpack(">II", body[16:24])
        if body[:6] in (b"GIF87a", b"GIF89a") and len(body) >= 10:
            return struct.unpack("<HH", body[6:10])
        if body[:4] == b"\x00\x00\x01\x00" and len(body) >= 8:  # ICO: largest entry
            count = struct.unpack("<H", body[4:6])[0]
            best = (0, 0)
            for i in range(min(count, 16)):
                off = 6 + i * 16
                w, h = body[off] or 256, body[off + 1] or 256
                if w * h > best[0] * best[1]:
                    best = (w, h)
            return best
        if body[:2] == b"\xff\xd8":
            i = 2
            while i + 9 < len(body):
                if body[i] != 0xFF:
                    i += 1
                    continue
                marker = body[i + 1]
                if marker in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack(">HH", body[i + 5:i + 9])
                    return w, h
                i += 2 + struct.unpack(">H", body[i + 2:i + 4])[0]
        if body[:4] == b"RIFF" and body[8:12] == b"WEBP":
            chunk = body[12:16]
            if chunk == b"VP8X":
                return 1 + int.from_bytes(body[24:27], "little"), 1 + int.from_bytes(body[27:30], "little")
            if chunk == b"VP8L":
                bits = int.from_bytes(body[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
            if chunk == b"VP8 ":
                return struct.unpack("<HH", body[26:30])[0] & 0x3FFF, struct.unpack("<HH", body[26:30])[1] & 0x3FFF
        head = body[:2000].decode("utf-8", errors="ignore")
        if "<svg" in head:
            m = re.search(r'viewBox="[\d.\- ]*?\s([\d.]+)\s+([\d.]+)"', head)
            if m:
                return int(float(m.group(1))), int(float(m.group(2)))
            w, h = re.search(r'\swidth="([\d.]+)', head), re.search(r'\sheight="([\d.]+)', head)
            if w and h:
                return int(float(w.group(1))), int(float(h.group(1)))
    except Exception:  # noqa: BLE001
        pass
    return None, None


FILE_TYPES = {".pdf": "application/pdf", ".doc": "application/msword", ".docx": "officedocument.wordprocessingml",
              ".xls": "ms-excel", ".xlsx": "officedocument.spreadsheetml", ".ppt": "ms-powerpoint", ".pptx": "officedocument.presentationml"}


def parse_crux(resp: dict) -> dict | None:
    metrics = ((resp or {}).get("record") or {}).get("metrics")
    if not metrics:
        return None

    def p75(name):
        v = (metrics.get(name) or {}).get("percentiles", {}).get("p75")
        try:
            return float(v) if isinstance(v, str) else v
        except ValueError:
            return None

    return {"lcp_p75_ms": p75("largest_contentful_paint"), "inp_p75_ms": p75("interaction_to_next_paint"),
            "cls_p75": p75("cumulative_layout_shift")}


def crux_collect(key: str | None, origin: str, home_url: str, timeout: int) -> dict | str:
    if not key:
        return "unverifiable (no key)"
    out: dict = {}
    endpoint = f"https://chromeuxreport.googleapis.com/v1/records:queryRecord?key={urllib.parse.quote(key)}"
    for scope, payload in (("origin", {"origin": origin}), ("url", {"url": home_url})):
        for form in ("PHONE", "DESKTOP"):
            body = json.dumps({**payload, "formFactor": form,
                               "metrics": ["largest_contentful_paint", "interaction_to_next_paint", "cumulative_layout_shift"]}).encode()
            res = fetch(endpoint, timeout=timeout, purpose=f"crux:{scope}:{form}", method="POST", data=body,
                        headers={"Content-Type": "application/json"})
            parsed = None
            try:
                parsed = parse_crux(json.loads(res.get("text") or "{}"))
            except Exception:  # noqa: BLE001
                pass
            out.setdefault(scope, {})[form.lower()] = parsed or ("no data" if res.get("status") == 404 else f"unavailable (HTTP {res.get('status')})")
    return out


def headless_collect(urls: list[str], pw_factory=None, timeout_ms: int = 15000) -> dict:
    """Render pages in a headless browser (optional dependency). Never raises."""
    try:
        if pw_factory is None:
            from playwright.sync_api import sync_playwright as pw_factory  # type: ignore
        ctx = pw_factory()
    except Exception as exc:  # noqa: BLE001
        return {"status": "unavailable", "reason": f"{type(exc).__name__}: {exc}"[:200], "pages": []}
    rows: list[dict] = []
    try:
        with ctx as pw:
            browser = pw.chromium.launch()
            try:
                for url in urls:
                    page = browser.new_page()
                    try:
                        page.goto(url, wait_until="networkidle", timeout=timeout_ms)
                        html = page.content()
                        text = page.inner_text("body")
                    finally:
                        page.close()
                    parser = PageParser()
                    parser.feed(html)
                    metas = {(m.get("name") or m.get("property") or "").lower(): m.get("content", "") for m in parser.meta}
                    canon = next((c["href"] for c in parser.canonical_links), None)
                    rows.append({
                        "url": url, "text_chars": len(text.strip()), "links": len(parser.anchors),
                        "noindex": "noindex" in metas.get("robots", "").lower(), "canonical": canon,
                        "jsonld_blocks": len(parser.jsonld_blocks), "h1_count": len(parser.headings["h1"]),
                    })
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001
        return {"status": "unavailable" if not rows else "partial", "reason": f"{type(exc).__name__}: {exc}"[:200], "pages": rows}
    return {"status": "ok", "pages": rows}


HIDDEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?:px|em|rem|%)?\s*(?:;|$|\")|(?:left|top|text-indent)\s*:\s*-\d{3,}|opacity\s*:\s*0\s*(?:;|$)", re.I)
HIDDEN_EL = re.compile(r"<(?P<tag>div|span|p|section|ul|li|a|h[1-6])\b(?P<attrs>[^>]*)>(?P<inner>.*?)</(?P=tag)>", re.I | re.S)
STOPWORDS = set("with that this from have your will they their about there which would could should been were what when into than then them also more most some such only over under these those just like very here each other".split())


def text_signals(html_text: str, visible_text: str) -> dict:
    """Hidden-text, term-repetition and paragraph-length signals for cloaking, stuffing and AI-formatting checks."""
    hidden_els, hidden_links, samples = 0, 0, []
    for m in HIDDEN_EL.finditer(html_text):
        attrs = m.group("attrs")
        style = re.search(r"style\s*=\s*[\"']([^\"']*)[\"']", attrs, re.I)
        is_hidden = bool(style and HIDDEN_STYLE.search(style.group(1))) or bool(re.search(r"\bhidden\b(?!\s*=)", attrs))
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group("inner"))).strip()
        if is_hidden and text:
            hidden_els += 1
            hidden_links += len(re.findall(r"<a\s[^>]*href", m.group("inner"), re.I))
            if len(samples) < 3:
                samples.append(text[:120])
    words = [w for w in re.findall(r"[^\W\d_]{4,}", visible_text.lower()) if w not in STOPWORDS]
    top = Counter(words).most_common(5)
    total = len(words) or 1
    paras = [len(re.sub(r"<[^>]+>", " ", m).split()) for m in re.findall(r"<p\b[^>]*>(.*?)</p>", html_text, re.I | re.S)]
    paras = [n for n in paras if n]
    paras_sorted = sorted(paras)
    return {
        "hidden": {"elements": hidden_els, "links": hidden_links, "samples": samples},
        "top_terms": [{"term": t, "count": c, "share": round(c / total, 3)} for t, c in top],
        "paragraphs": {
            "count": len(paras),
            "median_words": paras_sorted[len(paras_sorted) // 2] if paras_sorted else 0,
            "short_share": round(sum(1 for n in paras if n <= 25) / len(paras), 2) if paras else 0,
        },
    }


def head_extras(links: list[dict], metas: dict) -> dict:
    """rel=next/prev and geo meta tags (popular-practice items)."""
    def rel(name: str):
        for l in links:
            if name in l.get("rel", "").lower().split():
                return l.get("href")
        return None
    geo = {k: v[:100] for k, v in metas.items() if k.startswith("geo.") or k == "icbm"}
    return {"rel_next": rel("next"), "rel_prev": rel("prev"), "geo_meta": geo}


def shingles(text: str, k: int = 5) -> Counter:
    """5-word shingles as a multiset, so repeated boilerplate keeps its weight in the comparison."""
    w = (text or "").lower().split()
    return Counter(" ".join(w[i:i + k]) for i in range(max(len(w) - k + 1, 0)))


LOCALE_SEGMENT = re.compile(r"(?i)^[a-z]{2,3}(?:[-_][a-z]{2,4})?$")


def sitemap_sections(locs: list[str], home_url: str, max_alternates: int = 2) -> tuple[dict, list]:
    """Group sitemap URLs into site sections for stratified sampling.

    On sites whose URLs start with a locale segment (/en/, /pt-br/), the section is the next
    segment and only the primary locale (the home's, else the most common) feeds the sections;
    a few URLs from other locales are returned separately for hreflang checks. Elsewhere the
    section is the first segment ("_top" for single-segment paths)."""
    paths = [[x for x in urllib.parse.urlparse(u).path.split("/") if x] for u in locs]
    firsts = [segs[0].lower() for segs in paths if segs]
    locale_firsts = [f for f in firsts if LOCALE_SEGMENT.match(f)]
    distinct = set(locale_firsts)
    localized = len(distinct) >= 2 and len(locale_firsts) >= 0.6 * max(len(firsts), 1)
    sections: dict[str, list[str]] = {}
    alternates: list[str] = []
    if not localized:
        for u, segs in zip(locs, paths):
            key = segs[0].lower() if len(segs) > 1 else "_top"
            sections.setdefault(key, []).append(u)
        return sections, alternates
    home_segs = [x for x in urllib.parse.urlparse(home_url).path.split("/") if x]
    primary = home_segs[0].lower() if home_segs and home_segs[0].lower() in distinct else Counter(locale_firsts).most_common(1)[0][0]
    alt_by_locale: dict[str, str] = {}
    for u, segs in zip(locs, paths):
        first = segs[0].lower() if segs else ""
        if first == primary:
            rest = segs[1:]
            key = rest[0].lower() if len(rest) > 1 else "_top"
            sections.setdefault(key, []).append(u)
        elif first in distinct and first not in alt_by_locale:
            alt_by_locale[first] = u
        elif not first or first not in distinct:
            sections.setdefault("_top" if len(segs) <= 1 else first, []).append(u)
    alternates = list(alt_by_locale.values())[:max_alternates]
    return sections, alternates


def near_duplicate_groups(pages: list[dict], threshold: float = 0.8) -> list[dict]:
    """Groups of sampled pages whose visible text overlaps at least `threshold` (weighted Jaccard on 5-word shingles)."""
    sh = {}
    for p in pages:
        if p.get("status") == 200 and p.get("_shingles"):
            sh[p["url"]] = p["_shingles"]
    urls = list(sh)
    parent = {u: u for u in urls}

    def find(u):
        while parent[u] != u:
            parent[u] = parent[parent[u]]
            u = parent[u]
        return u
    sims: dict = {}
    for i, a in enumerate(urls):
        for b in urls[i + 1:]:
            inter = sum((sh[a] & sh[b]).values())
            union = sum((sh[a] | sh[b]).values()) or 1
            j = inter / union
            if j >= threshold:
                parent[find(a)] = find(b)
                sims[(a, b)] = j
    groups: dict = {}
    for u in urls:
        groups.setdefault(find(u), []).append(u)
    out = []
    for members in groups.values():
        if len(members) > 1:
            m = set(members)
            out.append({"urls": members, "min_similarity": round(min(v for (a, b), v in sims.items() if a in m and b in m), 2)})
    return out


def analyze_page(url: str, res: dict, out_dir: Path, site_host: str, save: bool = True) -> dict:
    html_text = res.get("text", "") if res else ""
    parser = PageParser()
    try:
        parser.feed(html_text)
        parser.close()
    except Exception:  # noqa: BLE001
        pass
    visible_text = re.sub(r"\s+", " ", " ".join(parser.text_parts)).strip()
    title = re.sub(r"\s+", " ", "".join(parser.title_parts)).strip()
    metas = {}
    for m in parser.meta:
        key = m.get("name") or m.get("property") or m.get("http-equiv")
        if key and m.get("content") is not None:
            metas.setdefault(key.lower(), m["content"])
    links = parser.links
    canonical = next((l.get("href") for l in links if "canonical" in l.get("rel", "").lower().split()), None)
    canon_links = parser.canonical_links
    canonical_info = {
        "count": len(canon_links),
        "multiple_conflicting": len({c["href"] for c in canon_links}) > 1,
        "in_head": all(c["in_head"] for c in canon_links) if canon_links else None,
        "absolute": bool(canonical and re.match(r"^https?://", canonical)),
        "has_fragment": bool(canonical and "#" in canonical),
    }
    hreflang = []
    for l in links:
        if "alternate" in l.get("rel", "").lower() and l.get("hreflang"):
            hreflang.append({"lang": l.get("hreflang"), "href": l.get("href")})
    alternate_links = [
        {"rel": l.get("rel"), "type": l.get("type"), "href": l.get("href"), "title": l.get("title")}
        for l in parser.alternate_links
    ]
    html_lang = parser.html_attrs.get("lang", "")
    meta_robots = metas.get("robots", "")
    x_robots = (res.get("headers") or {}).get("x-robots-tag", "")
    directives = robots_directives(meta_robots, metas.get("googlebot", ""), metas.get("bingbot", ""), x_robots)
    noindex = directives["noindex"]
    snippet = snippet_policy(meta_robots, metas.get("googlebot", ""), x_robots, parser.data_nosnippet)

    # expected language from hreflang matching current URL/canonical
    expected_lang = None
    current_candidates = [u for u in (res.get("final_url"), url, canonical) if u]
    for alt in hreflang:
        if any(same_url(alt["href"], cand) for cand in current_candidates):
            expected_lang = alt["lang"]
            break
    lang_mismatch = False
    if expected_lang and html_lang:
        e = expected_lang.lower()
        h = html_lang.lower()
        if e.split("-")[0] != h.split("-")[0]:
            lang_mismatch = True
    if not lang_mismatch and html_lang and re.search(r"/en(?:/|$)", urllib.parse.urlparse(url).path):
        if not html_lang.lower().startswith("en"):
            lang_mismatch = True
    canonical_mismatch = False
    if canonical:
        canonical_mismatch = not same_url(canonical, res.get("final_url") or url)
    link_header = (res.get("headers") or {}).get("link", "")
    link_header_canonical = None
    for part in link_header.split(","):
        m = re.search(r'<([^>]+)>\s*;\s*rel\s*=\s*"?canonical"?', part, re.I)
        if m:
            link_header_canonical = m.group(1).strip()
            break
    canonical_header_conflict = bool(
        canonical and link_header_canonical and not same_url(canonical, link_header_canonical)
    )

    heading_sequence = parser.heading_sequence
    heading_skips: list[str] = []
    prev_level = None
    prev_tag = None
    for tag_name in heading_sequence:
        level = int(tag_name[1])
        if prev_level is not None and level > prev_level + 1:
            heading_skips.append(f"{prev_tag}->{tag_name}")
        prev_level = level
        prev_tag = tag_name

    broken_anchors: list[str] = []
    for a in parser.anchors:
        href = (a.get("href") or "").strip()
        if href.startswith("#") and len(href) > 1:
            target = urllib.parse.unquote(href[1:])
            if target not in parser.ids and target not in broken_anchors:
                broken_anchors.append(target)

    img_count = len(parser.imgs)
    missing_alt = sum(1 for i in parser.imgs if "alt" not in i)
    empty_alt = sum(1 for i in parser.imgs if "alt" in i and not (i.get("alt") or "").strip())
    lazy = sum(1 for i in parser.imgs if i.get("loading", "").lower() == "lazy")
    responsive = sum(1 for i in parser.imgs if i.get("srcset") or i.get("srcSet"))
    dimensions = sum(1 for i in parser.imgs if i.get("width") and i.get("height"))
    fetchpriority = any(i.get("fetchpriority", "").lower() == "high" for i in parser.imgs)
    img_formats = Counter()
    srcset_without_src = sum(1 for i in parser.imgs if i.get("srcset") and not i.get("src"))
    generic_filenames = 0
    for i in parser.imgs:
        stem = Path(urllib.parse.urlparse(i.get("src") or "").path).stem.lower()
        if stem and re.fullmatch(r"(img|image|dsc|photo|foto|screenshot|untitled|banner)[-_ ]?\d*|\d+|[0-9a-f]{16,}", stem):
            generic_filenames += 1
    for i in parser.imgs:
        src = i.get("src") or (i.get("srcset") or "").split(",")[0].strip().split(" ")[0]
        ext = Path(urllib.parse.urlparse(src).path).suffix.lower()
        if ext:
            img_formats[ext] += 1

    anchors = parser.anchors
    internal_paths: set[str] = set()  # slash-stripped paths: set comparison only (orphans, inbound counts)
    internal_urls: list[str] = []  # same-host hrefs as written, absolute, fragment dropped, in order: these get fetched
    external_hosts: set[str] = set()
    nav_urls: list[str] = []  # same-host links inside <nav>/<header>/<footer>, absolute, no fragment, in order
    for a in anchors:
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
            continue
        parsed = urllib.parse.urlparse(urllib.parse.urljoin(url, href))
        if parsed.hostname and parsed.hostname.lower().endswith(site_host):
            path = parsed.path or "/"
            if path != "/":
                path = path.rstrip("/")
            internal_paths.add(path)
            nu = urllib.parse.urlunparse(parsed._replace(fragment=""))
            if nu not in internal_urls:
                internal_urls.append(nu)
            if a.get("in_nav"):
                if nu not in nav_urls:
                    nav_urls.append(nu)
        elif parsed.hostname:
            external_hosts.add(parsed.hostname.lower().removeprefix("www."))

    # Match trackers only inside <script> tags: nav links like "vs Matomo" are not trackers.
    script_blob = " ".join(re.findall(r"<script\b[^>]*>.*?</script>", html_text, re.I | re.S))
    analytics = [name for name, pat in ANALYTICS_PATTERNS.items() if re.search(pat, script_blob, re.I)]
    verification = {k: metas[k] for k in VERIFICATION_META if k in metas}
    years = sorted(set(re.findall(r"\b(?:19|20)\d{2}\b", visible_text)))
    number_tokens = re.findall(r"\b\d[\d.,%+]*\b", visible_text)

    rel_path = None
    if save and res is not None and html_text:
        url_path = urllib.parse.urlparse(url).path.strip("/")
        slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", url_path.replace("/", "__"))[:100] or "home"
        pages_dir = out_dir / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        file_path = pages_dir / f"{slug}.html"
        file_path.write_text(html_text, encoding="utf-8", errors="replace")
        rel_path = str(file_path.relative_to(out_dir))

    refresh = parse_meta_refresh(next((m.get("content", "") for m in parser.meta if m.get("http-equiv", "").lower() == "refresh"), None))
    js_redirect = bool(re.search(r"(?:window\.|document\.|top\.)?location(?:\.href)?\s*=\s*[\"']|location\.(?:replace|assign)\s*\(", " ".join(parser.inline_script_samples)))
    hist = (res or {}).get("redirect_history") or []
    redirect_types = {
        "permanent": sum(1 for h in hist if h["status"] in (301, 308)),
        "temporary": sum(1 for h in hist if h["status"] in (302, 303, 307)),
        "chain_length": len(hist),
    }
    low_text = visible_text[:4000].lower()
    link_texts = " ".join(((a.get("text") or "") + " " + (a.get("href") or "")).lower() for a in parser.anchors)
    trust_links = {
        "privacy": bool(re.search(r"privacy|privacidade", link_texts)),
        "terms": bool(re.search(r"terms|termos", link_texts)),
        "contact": bool(re.search(r"contact|contato", link_texts)),
        "about": bool(re.search(r"\babout\b|sobre", link_texts)),
    }
    jsonld_info = analyze_jsonld(parser.jsonld_blocks)
    author_signals = {
        "meta_author": metas.get("author"),
        "jsonld_author": any(re.search(r'"author"', b) for b in parser.jsonld_blocks),
        "rel_author_link": any("author" in (a.get("rel") or "").lower().split() for a in parser.anchors),
        "visible_byline": bool(re.search(r"\b(?:by|por)\s+[A-ZÀ-Ú][\wÀ-ú]+", visible_text[:1500])),
    }
    dates_info = {
        "visible": visible_dates(visible_text, [t.get("datetime", "") for t in parser.times]),
        "date_published": (jsonld_info["dates"].get("datePublished") or [None])[0] or metas.get("article:published_time"),
        "date_modified": (jsonld_info["dates"].get("dateModified") or [None])[0] or metas.get("article:modified_time") or metas.get("og:updated_time"),
        "date_modified_source": ("dateModified" if (jsonld_info["dates"].get("dateModified") or [None])[0] else
                                 "article:modified_time" if metas.get("article:modified_time") else
                                 "og:updated_time" if metas.get("og:updated_time") else None),
        "last_modified_header": (res.get("headers") or {}).get("last-modified") if res else None,
        "sitemap_lastmod": None,
        "issues": [],
    }
    resource_urls = {
        "scripts": [urllib.parse.urljoin(url, u) for u in parser.scripts_src[:40]],
        "styles": [urllib.parse.urljoin(url, u) for u in parser.stylesheets[:20] if u],
        "images": [urllib.parse.urljoin(url, i.get("src")) for i in parser.imgs[:40] if i.get("src")],
    }
    return {
        "probe_id": res.get("probe_id") if res else None,
        "viewport": metas.get("viewport", ""),
        "robots_directives": directives,
        "ai_prefs": ai_prefs(metas.get("bingbot", ""), x_robots, meta_robots),
        "canonical_info": canonical_info,
        "noindex_canonical_other": bool(noindex and canonical and not same_url(canonical, res.get("final_url") or url)),
        "meta_refresh": refresh,
        "js_redirect_suspected": js_redirect,
        "redirect_types": redirect_types,
        "retry_after": (res.get("headers") or {}).get("retry-after") if res else None,
        "size": size_info(res, html_text) if res else None,
        "link_quality": link_quality(parser, html_text),
        "external_rel": external_rel(parser, url, site_host),
        "trust_links": trust_links,
        "text_signals": text_signals(html_text, visible_text),
        "head_extras": head_extras(links, metas),
        "_shingles": shingles(visible_text),
        "_internal_paths": internal_paths,
        "_nav_urls": nav_urls,
        "_internal_urls": internal_urls[:300],
        "author_signals": author_signals,
        "dates": dates_info,
        "structured_data": schema_check(parser.jsonld_blocks),
        "icons": parser.icons[:6],
        "video": {"video_tags": parser.video_tags, "embeds": sum(1 for u in parser.iframes if re.search(r"youtube|youtu\.be|vimeo|wistia|dailymotion", u)),
                  "jsonld_videoobject": "VideoObject" in jsonld_info["types"]},
        "assets": {"fingerprinted": sum(1 for u in parser.scripts_src + parser.stylesheets if re.search(r"[.-][0-9a-f]{8,}(?:\.|$)", Path(urllib.parse.urlparse(u).path).name)),
                   "total": len(parser.scripts_src) + len(parser.stylesheets)},
        "resource_urls": resource_urls,
        "url": url,
        "final_url": res.get("final_url") if res else url,
        "status": res.get("status") if res else None,
        "error": res.get("error") if res else None,
        "redirect_history": res.get("redirect_history") if res else [],
        "content_type": (res.get("headers") or {}).get("content-type", "") if res else "",
        "html_bytes": res.get("bytes") if res else 0,
        "saved_html": rel_path,
        "html_lang": html_lang,
        "expected_lang": expected_lang,
        "lang_mismatch": lang_mismatch,
        "title": title,
        "title_length": len(title),
        "description": metas.get("description", ""),
        "description_length": len(metas.get("description", "")),
        "canonical": canonical,
        "canonical_mismatch": canonical_mismatch,
        "hreflang": hreflang,
        "alternate_links": alternate_links,
        "meta_robots": meta_robots,
        "x_robots_tag": x_robots,
        "noindex": noindex,
        "snippet": snippet,
        "meta_tags": {k: v[:300] for k, v in metas.items() if k.startswith("og:") or k.startswith("twitter:") or k in ("keywords", "author", "robots", "googlebot", "bingbot", "viewport")},
        "og": {k: v[:300] for k, v in metas.items() if k.startswith("og:")},
        "twitter": {k: v[:300] for k, v in metas.items() if k.startswith("twitter:")},
        "headings": parser.headings,
        "h1_count": len(parser.headings["h1"]),
        "h2_count": len(parser.headings["h2"]),
        "h3_count": len(parser.headings["h3"]),
        "word_count": len(visible_text.split()),
        "text_chars": len(visible_text),
        "text_excerpt": visible_text[:700],
        "question_marks": visible_text.count("?"),
        "numbers_count": len(number_tokens),
        "sample_numbers": number_tokens[:25],
        "years_found": years,
        "counts": dict(parser.counts),
        "aria_labelledby": parser.aria_labelledby,
        "details_count": parser.details,
        "summary_count": parser.summary,
        "time_count": len(parser.times),
        "time_datetimes": [t.get("datetime") for t in parser.times if t.get("datetime")][:20],
        "images": {
            "count": img_count,
            "missing_alt": missing_alt,
            "empty_alt": empty_alt,
            "lazy": lazy,
            "responsive": responsive,
            "with_dimensions": dimensions,
            "fetchpriority_high": fetchpriority,
            "css_background_inline": parser.css_background_inline,
            "srcset_without_src": srcset_without_src,
            "generic_filenames": generic_filenames,
            "formats": dict(img_formats),
            "sample": [{k: v[:180] for k, v in i.items() if k in ("src", "alt", "width", "height", "loading", "fetchpriority")} for i in parser.imgs[:5]],
        },
        "scripts": {
            "external": parser.scripts_src[:30],
            "external_count": len(parser.scripts_src),
            "inline_count": parser.inline_script_count,
            "inline_bytes": parser.inline_script_bytes,
            "inline_samples": parser.inline_script_samples,
        },
        "stylesheets_count": len(parser.stylesheets),
        "preloads": parser.preload_links[:10],
        "links": {
            "anchor_count": len(anchors),
            "internal_paths_count": len(internal_paths),
            "internal_paths_sample": sorted(internal_paths)[:60],
            "internal_paths_all": sorted(internal_paths)[:150],
            "nav_links_count": len(nav_urls),
            "external_hosts": sorted(external_hosts)[:40],
            "broken_anchors": broken_anchors[:30],
            "outgoing_links_count": sum(
                1
                for a in anchors
                if (a.get("href") or "").strip() and not (a.get("href") or "").strip().startswith("#")
            ),
        },
        "analytics_detected": analytics,
        "verification_meta": verification,
        "jsonld": jsonld_info,
        "text_hash": hashlib.sha256(visible_text.lower().encode("utf-8")).hexdigest() if visible_text else None,
        "heading_sequence": heading_sequence[:100],
        "heading_skips": heading_skips[:20],
        "h4_plus_count": sum(len(parser.headings[f"h{i}"]) for i in range(4, 7)),
        "link_header_canonical": link_header_canonical,
        "canonical_header_conflict": canonical_header_conflict,
        "broken_anchors": broken_anchors[:30],
        "ids_count": len(parser.ids),
        "js_shell_suspected": bool(
            res.get("status") == 200
            and len(visible_text.split()) < 60
            and not any(parser.headings[h] for h in parser.headings)
            and len(parser.anchors) < 3
        ),
        "challenge_suspected": bool(
            res.get("status") in (401, 403, 429, 503)
            or re.search(r"cf-chl|just a moment|attention required|verify you are human", html_text[:5000], re.I)
        ),
        "response_ms": res.get("elapsed_ms") if res else None,
    }


def snippet_policy(meta_robots: str, meta_googlebot: str, x_robots: str, data_nosnippet: int) -> dict:
    """A page with nosnippet or max-snippet:0 cannot be quoted in Google snippets,
    AI Overviews or AI Mode. data-nosnippet only hides the marked elements."""
    directives: list[str] = []
    for source, value in (("meta robots", meta_robots), ("meta googlebot", meta_googlebot), ("X-Robots-Tag", x_robots)):
        for part in re.split(r"[,;]", value or ""):
            token = part.strip().lower()
            # X-Robots-Tag may be scoped: "googlebot: nosnippet"
            if ":" in token and not token.startswith("max-"):
                token = token.split(":", 1)[1].strip()
            if token == "nosnippet" or re.fullmatch(r"max-snippet\s*:\s*0", token):
                directives.append(f"{source}: {token}")
    return {"blocked": bool(directives), "directives": directives, "data_nosnippet_count": data_nosnippet}


def robots_match(pattern: str, path: str = "/") -> bool:
    if not pattern:
        return False
    pat = re.escape(pattern).replace(r"\*", ".*")
    if pat.endswith(r"\$"):
        pat = pat[:-2] + "$"
    else:
        pat += ".*"
    return re.match("^" + pat, path) is not None


def robots_bot_policy(groups: list[dict], bot: str, path: str = "/") -> dict:
    specific = []
    wildcard = []
    for group in groups:
        agents = [str(a).strip().lower() for a in group.get("agents", [])]
        if any(a == bot.lower() for a in agents):
            specific.append(group)
        elif "*" in agents:
            wildcard.append(group)
    active = specific or wildcard
    rules = []
    for group in active:
        for rule in group.get("rules", []):
            rule_path = rule.get("path", "")
            if rule_path:
                rules.append((rule["type"], rule_path))
    best = None
    for rule_type, rule_path in rules:
        if robots_match(rule_path, path):
            score = len(rule_path)
            if best is None or score > best[0] or (score == best[0] and rule_type == "allow"):
                best = (score, rule_type, rule_path)
    allowed = True if best is None else best[1] == "allow"
    return {
        "allowed": allowed,
        "matched_type": best[1] if best else "default",
        "matched_path": best[2] if best else None,
        "group": "specific" if specific else ("wildcard" if wildcard else "none"),
    }


def parse_robots(text: str, status: int | None = 200) -> dict:
    """Parse robots.txt. status decides the semantics: 2xx parsed; 4xx (except 429) = allow-all;
    5xx, 429 or network error = full disallow (Google treats an unreachable robots.txt as a full disallow)."""
    if status is not None and 200 <= status < 300:
        semantics = "parsed"
    elif status is not None and 400 <= status < 500 and status != 429:
        semantics = "allow_all"
    elif status is not None and 300 <= status < 400:
        semantics = "unresolved_redirect"
    else:
        semantics = "full_disallow"
    lines = [l.strip() for l in (text or "").splitlines()]
    sitemaps = []
    groups = []
    current = {"agents": [], "rules": []}
    noindex_lines: list[str] = []
    crawl_delay: dict[str, str] = {}
    content_signal: list[str] = []
    content_usage: list[str] = []
    for line in lines:
        if not line or line.startswith("#"):
            continue
        key, _, val = line.partition(":")
        key = key.strip().lower()
        val = val.split(" #")[0].strip()
        if key == "sitemap":
            sitemaps.append(val)
        elif key == "user-agent":
            if current["rules"] and current["agents"]:
                groups.append(current)
                current = {"agents": [], "rules": []}
            current["agents"].append(val)
        elif key in ("allow", "disallow"):
            current["rules"].append({"type": key, "path": val})
        elif key == "noindex":
            noindex_lines.append(val)
        elif key == "crawl-delay":
            for ag in current["agents"]:
                crawl_delay[ag.lower()] = val
        elif key == "content-signal":
            content_signal.append(val)
        elif key == "content-usage":
            content_usage.append(val)
    if current["agents"] or current["rules"]:
        groups.append(current)
    ai_mentions = [name for name in AI_BOT_NAMES if re.search(rf"(?im)^\s*user-agent:\s*{re.escape(name)}\s*$", text or "")]
    wildcard = next((g for g in groups if "*" in g["agents"]), None)
    wildcard_blocks_all = False
    if wildcard:
        rules = wildcard["rules"]
        disallow_all = any(r["type"] == "disallow" and r["path"] == "/" for r in rules)
        allow_any = any(r["type"] == "allow" for r in rules)
        wildcard_blocks_all = disallow_all and not allow_any
    # per-token view: every user-agent token named in the file, with its merged rules
    bot_groups: dict[str, dict] = {}
    for g in groups:
        for ag in g["agents"]:
            rec = bot_groups.setdefault(ag.lower(), {"disallows": [], "allows": []})
            for r in g["rules"]:
                if r["path"]:
                    rec["disallows" if r["type"] == "disallow" else "allows"].append(r["path"])
    bing = bot_groups.get("bingbot")
    star = bot_groups.get("*")
    bingbot_group = None
    if bing is not None:
        base = {f"{t} {path}" for t, path in
                [("allow", x) for x in (star or {}).get("allows", []) if x != "/"] + [("disallow", x) for x in (star or {}).get("disallows", [])]}
        own = {f"{t} {path}" for t, path in
               [("allow", x) for x in bing["allows"]] + [("disallow", x) for x in bing["disallows"]]}
        bingbot_group = {"present": True, "missing_wildcard_rules": sorted(base - own)}
    if semantics == "full_disallow":
        policy = {name: {"allowed": False, "matched_type": "robots_unreachable", "matched_path": "/", "group": "none"} for name in AI_BOTS}
    else:
        use = groups if semantics == "parsed" else []
        policy = {name: robots_bot_policy(use, name) for name in AI_BOTS}
    return {
        "status_semantics": semantics,
        "sitemaps": sitemaps,
        "sitemap_declared_absolute": bool(sitemaps) and all(re.match(r"^https?://", sm) for sm in sitemaps),
        "ai_bot_mentions": ai_mentions,
        "wildcard_blocks_all": wildcard_blocks_all,
        "groups": groups[:40],
        "bot_groups": bot_groups,
        "bingbot_group": bingbot_group or {"present": False, "missing_wildcard_rules": []},
        "noindex_lines": noindex_lines,
        "crawl_delay": crawl_delay,
        "ai_preferences": {
            "content_signal": content_signal, "content_usage": content_usage,
            "usage_ai_training_group": "__usage_ai-training" in bot_groups,
        },
        "ai_bot_policy": policy,
    }


def local_name(tag: str) -> str:
    return tag.split("}")[-1].lower()


def parse_sitemap_xml(text: str) -> tuple[list[dict], list[str]]:
    entries: list[dict] = []
    children: list[str] = []
    try:
        root = ET.fromstring(text.encode("utf-8", errors="replace"))
    except Exception:  # noqa: BLE001
        return entries, children
    root_name = local_name(root.tag)
    if root_name == "sitemapindex":
        for child in root:
            loc = next((c.text for c in child if local_name(c.tag) == "loc"), None)
            if loc:
                children.append(loc.strip())
        return entries, children
    for url_el in root:
        if local_name(url_el.tag) != "url":
            continue
        entry = {"loc": None, "lastmod": None, "changefreq": None, "priority": None, "alternates": []}
        for child in url_el:
            name = local_name(child.tag)
            if name == "loc":
                entry["loc"] = (child.text or "").strip()
            elif name == "lastmod":
                entry["lastmod"] = (child.text or "").strip()
            elif name == "changefreq":
                entry["changefreq"] = (child.text or "").strip()
            elif name == "priority":
                entry["priority"] = (child.text or "").strip()
            elif name == "link" and child.attrib.get("rel") == "alternate":
                entry["alternates"].append({"lang": child.attrib.get("hreflang"), "href": child.attrib.get("href")})
        if entry["loc"]:
            entries.append(entry)
    return entries, children


SEARCH_ENGINE_BOTS = ("Googlebot", "Bingbot")


def bot_block_flags(ai_matrix: list[dict]) -> list[str]:
    """Severity for blocked search/user bots. robots.txt disallow of a search/user bot, or any block of
    Googlebot/Bingbot, is a BLOCKER. A non-200 answer to the User-Agent string alone while robots allows the
    bot is a WARN: the real crawler comes from published IPs and may get through (WAF rules often key on
    UA + IP), so it makes the operator's check partial, not an exclusion."""
    hard: dict = {}
    soft: dict = {}
    for b in ai_matrix:
        if b.get("role") not in ("search", "user") or not b.get("blocked"):
            continue
        robots_ok = (b.get("robots_policy") or {}).get("allowed", True)
        if not robots_ok or b["bot"] in SEARCH_ENGINE_BOTS:
            hard[b["bot"]] = b.get("block_reason")
        else:
            soft[b["bot"]] = b.get("block_reason")
    out = []
    if hard:
        out.append(f"BLOCKER AI search/user bots blocked: {hard}")
    if soft:
        out.append(f"WARN AI search/user bot User-Agent refused while robots.txt allows it: {soft} "
                   "(UA-string test only; the real crawler may pass, so treat the operator's check as partial, not excluded)")
    return out


JSONLD_KEEP = ("@type", "@id", "name", "url", "sameAs")


def jsonld_line(node, rest_cap: int = 300, value_cap: int = 300, list_cap: int = 20) -> str:
    """One JSON-LD node for evidence.md, values exactly as written in the source (no URL relativising).
    @type/@id/name/url/sameAs are kept whole (each string up to value_cap, sameAs up to list_cap items);
    the remaining properties share rest_cap characters."""
    if not isinstance(node, dict):
        return json.dumps(node, ensure_ascii=False)[:rest_cap]

    def cap(v):
        if isinstance(v, str):
            return v if len(v) <= value_cap else v[:value_cap] + "…"
        if isinstance(v, list):
            return [cap(x) for x in v[:list_cap]] + (["…"] if len(v) > list_cap else [])
        return v

    head = {k: cap(node[k]) for k in JSONLD_KEEP if k in node}
    rest = {k: v for k, v in node.items() if k not in JSONLD_KEEP}
    text = json.dumps(head, ensure_ascii=False)
    if rest:
        tail = json.dumps(rest, ensure_ascii=False)[1:-1]
        if len(tail) > rest_cap:
            tail = tail[:rest_cap] + "…"
        text = text[:-1] + (", " if head else "") + tail + "}"
    return text


def _cell(v, n: int = 70) -> str:
    return str(v if v not in (None, "") else "—").replace("|", "/").replace("\n", " ")[:n]


def build_evidence_md(evidence: dict, ai_matrix: list[dict], raw: str, host: str, final_root: str) -> str:
    """Compact evidence.md. Section headings are cited by reference/*.md ("Evidence:" lines); keep them stable."""
    origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(final_root))
    pages = evidence["pages"]

    def rel(u):
        return u.replace(origin, "", 1) or "/" if isinstance(u, str) else u

    def relt(text):
        return str(text).replace(origin, "") if text is not None else text

    def paths(urls, cap=6):
        urls = list(urls)
        return ", ".join(rel(u) for u in urls[:cap]) + (f" (+{len(urls) - cap})" if len(urls) > cap else "")

    md: list[str] = []
    w = md.append
    w(f"# Evidence — {host}")
    w(f"Generated {evidence['generated_at']} · target {raw} · final {final_root}. URLs below are relative to `{origin}`. "
      "Facts that are not here live in `evidence.json` (paths in `reference/*.md` \"Evidence:\" lines); HTML of every sampled page is in `pages/`.\n")
    w("## Flags\n")
    flags = evidence["flags"]
    for f in ([f for f in flags if f.startswith("BLOCKER")] + [f for f in flags if f.startswith("WARN")]
              + [f for f in flags if not f.startswith(("BLOCKER", "WARN"))]):
        w(f"- {relt(f)}")
    if not flags:
        w("- (none)")

    # ---- site-level
    w("\n## Site\n")
    hr, hp, rt = evidence["http_root"], evidence["http_plain"], evidence["root_response_ms"]
    w(f"- Root `{hr.get('status')}` final `{rel(final_root)}` {hr.get('bytes')} B; median {rt.get('median')} ms {rt.get('samples')}. "
      f"Plain http: `{hp.get('status')}` hops={hp.get('hops')} statuses={hp.get('statuses')} ends_https={hp.get('ends_https')}.")
    ah, uv, s4, lp = evidence["alternative_host"], evidence["url_variants"], evidence["soft404"], evidence["language_probe"]
    ah_txt = (f"skipped ({ah.get('skipped_reason')})" if ah.get("skipped_reason") else
              f"{ah.get('statuses')} permanent={ah.get('permanent')} converges={ah.get('converges')}")
    def vtxt(k):
        v = uv.get(k) or {}
        return v.get("skipped_reason") or f"{v.get('behaviour')} ({v.get('status')})"
    w(f"- Forged URL `{s4['status']}` soft404={s4['soft_404']} noindex_meta={s4['noindex_meta']}. Alt host: {ah_txt}. "
      f"Variants: trailing slash {vtxt('trailing_slash')}; upper-case path {vtxt('uppercase_path')}; tracking param {vtxt('tracking_param')}. "
      f"Language probe: applicable={lp.get('applicable')} redirected={lp.get('redirected')}.")
    mo, cg = evidence["mobile"], evidence.get("conditional_get") or {}
    w(f"- Mobile UA home `{mo['status']}`; differs from desktop in: {mo['differences'] or 'none (OK)'}. "
      f"Conditional GET: validators={'yes' if any((cg.get('validators') or {}).values()) else 'none'} status={cg.get('status')} 304={cg.get('supports_304')}.")
    fv = evidence["favicon"]
    imgs = [i for i in evidence["images_checked"]]
    bad_imgs = [i for i in imgs if i["status"] != 200 or not i.get("ext_matches_type", True)]
    w(f"- Favicon declared={fv['declared']} `{fv['status']}` {fv.get('width')}x{fv.get('height')} same_host={fv['same_host']}. "
      f"Images checked {len(imgs)}: " + ("OK: all 200" if not bad_imgs else "problems: " + "; ".join(f"{rel(i['url'])} {i['status']}" for i in bad_imgs))
      + "; og:image/main: " + "; ".join(f"{rel(i['url']).rsplit('/', 1)[-1]} {i['width']}x{i['height']}" for i in imgs if i["status"] == 200)[:200] + ".")
    ra = evidence["resources"]
    asset_issues = [a for a in ra["assets"] if a["status"] != 200 or a["over_2mb"] or a["robots_blocked_googlebot"]]
    file_issues = [f for f in ra["files"] if f["status"] != 200 or not f["content_type_ok"] or f.get("x_robots_tag")]
    w(f"- Assets {len(ra['assets'])}: " + ("OK" if not asset_issues else "; ".join(f"{rel(a['url'])} {a['status']} {a['bytes']}B{' >2MB' if a['over_2mb'] else ''}{' BLOCKED' if a['robots_blocked_googlebot'] else ''}" for a in asset_issues))
      + f". Files {len(ra['files'])}: " + ("OK" if not file_issues else "; ".join(f"{rel(f['url'])} {f['status']} {f['content_type']}" for f in file_issues)) + ".")
    hl = evidence["headless"]
    w(f"- Headless: {hl if isinstance(hl, str) else hl['pages']}. CrUX: {evidence['crux']}.")
    cost = evidence["cost"]
    w(f"- Cost: {cost['http_requests']} HTTP requests ({cost['probes']} probes, purposes in `evidence.json` `probes`), {cost['headless_renders']} headless renders, {cost['crux_requests']} CrUX requests.")

    # ---- robots.txt
    rob = evidence["robots"]
    w("\n## robots.txt\n")
    odd = []
    if rob["bom"]: odd.append("BOM")
    if rob["over_500kib"]: odd.append(">500KiB")
    if not rob["utf8_valid"]: odd.append("not UTF-8")
    if rob["noindex_lines"]: odd.append(f"Noindex lines {rob['noindex_lines']}")
    if rob["crawl_delay"]: odd.append(f"crawl-delay {rob['crawl_delay']}")
    if rob["noindex_and_disallowed"]: odd.append("noindex+disallowed " + paths(h["url"] for h in rob["noindex_and_disallowed"]))
    if rob["blocked_resources"]:
        odd.append("blocked resources " + "; ".join(f"{rel(b['page'])}→{rel(b['resource'])} ({b['bot']})" for b in rob["blocked_resources"][:5]) + (f" (+{len(rob['blocked_resources']) - 5})" if len(rob["blocked_resources"]) > 5 else ""))
    bg = rob.get("bingbot_group") or {}
    if bg.get("present") and bg.get("missing_wildcard_rules"): odd.append(f"Bingbot group omits default rules {bg['missing_wildcard_rules']}")
    ai_pref = rob["ai_preferences"]
    if ai_pref.get("content_signal") or ai_pref.get("content_usage"): odd.append(f"AI prefs {ai_pref}")
    w(f"- `{rob['status']}` ({rob['status_semantics']}), {rob['bytes']} B, sitemaps {[rel(x) for x in rob.get('sitemaps', [])]} absolute={rob.get('sitemap_declared_absolute')}; "
      f"wildcard blocks all={rob.get('wildcard_blocks_all')}; named groups {sorted((rob.get('bot_groups') or {}))}.")
    w("- " + ("OK: no BOM, UTF-8, under 500 KiB, no Noindex/crawl-delay lines, no blocked rendering resources." if not odd else "Findings: " + "; ".join(odd) + "."))

    # ---- sitemap
    sm = evidence["sitemap"]
    w("\n## Sitemap\n")
    sc = sm.get("checks", {})
    hy = sm.get("hygiene", {})
    si = sm.get("sample_issues", {})
    w(f"- `{sm['status']}` via {sm.get('discovered_via') or 'none'} {sm['url_count']} URLs index={sm['is_index']} bytes={sc.get('bytes')} declared_in_robots={sc.get('declared_in_robots')}; sections {evidence['sampling']['sections']}; "
      f"sampled {len(pages)}/{sm['url_count']} (forced --urls on top of --max-pages: {len(evidence['sampling'].get('forced') or [])}); lastmod distinct={len(sm['lastmod_values'])} all_same={sm['all_same_lastmod']} invalid={sm.get('lastmod_invalid') or 'none'}; "
      f"hreflang entries={sm['with_hreflang']}; image entries={sm.get('image_entries')}; duplicates={len(sm['duplicate_urls'])}; "
      f"priority/changefreq filled on {sum(1 for e in sm['entries_sample'] if e.get('priority'))}/{sum(1 for e in sm['entries_sample'] if e.get('changefreq'))} of {len(sm['entries_sample'])} entries.")
    sm_bad = {k: v for k, v in [("relative_urls", sc.get("relative_urls")), ("other_host_urls", sc.get("other_host_urls")), ("over_50mb", sc.get("over_50mb")), ("over_50k_urls", sc.get("over_50k_urls"))] if v}
    si_bad = {k: [rel(u) for u in v] for k, v in si.items() if isinstance(v, list) and v}
    w("- " + ("OK: absolute same-host URLs, within limits, every sampled sitemap page is 200, indexable and canonical-to-self." if not (sm_bad or si_bad) else "Findings: " + "; ".join(x for x in [f"limits {sm_bad}" if sm_bad else "", f"sampled-page issues {si_bad}" if si_bad else ""] if x) + "."))
    w(f"- URL hygiene over {hy.get('checked')} URLs: " + ("OK" if not hy.get("issues_total") else f"{hy['by_issue']} e.g. {[x['url'] for x in hy['examples'][:3]]}"))
    if sm["url_count"] <= 40:
        w("- Paths: " + " ".join(rel(e["loc"]) for e in sm["entries_sample"]))

    # ---- endpoints
    w("\n## Endpoints\n")
    eps = evidence["endpoints"]
    w("| endpoint | status | type | bytes |\n|---|---|---|---|")
    for name, rec in eps.items():
        if isinstance(rec, dict):
            w(f"| {name} | {rec.get('status')} | {_cell(rec.get('content_type'), 28)} | {rec.get('bytes')} |")
    if eps["llms.txt"]["status"] == 200:
        w("\nllms.txt preview:\n```text\n" + eps["llms.txt"].get("text_preview", "")[:1200] + "\n```")
    alts = [a for a in evidence.get("declared_alternates", []) if not a.get("href") or "hreflang" not in str(a)]
    w("- Alternates declared on home: " + (", ".join(f"{a.get('type') or 'html'} {rel(a.get('href'))}" for a in alts[:8]) or "none"))

    # ---- AI and search bots: one row per token, so the auditor never needs evidence.json for this
    w("\n## AI and search bots\n")
    w(f"Home `{rel(final_root)}` fetched with each User-Agent; robots verdict for `/` with the group that decided it (`*` = wildcard group).\n")
    w("| bot | operator | purpose | robots / (group) | HTTP | same HTML |\n|---|---|---|---|---|---|")
    for row in ai_matrix:
        pol = row.get("robots_policy") or {}
        grp = {"specific": row["bot"], "wildcard": "*", "none": "no group"}.get(pol.get("group"), "—")
        verdict = ("yes" if pol.get("allowed", True) else "no") + f" ({grp})"
        if row.get("fetched"):
            http = str(row.get("status") or (row.get("error") or "error"))[:30]
            same = {True: "yes", False: "no"}.get(row.get("same_hash_as_browser"), "—")
        else:
            http, same = "not fetched", "—"
        w(f"| {row['bot']} | {row.get('operator')} | {row['role']} | {verdict} | {_cell(http, 30)} | {same} |")
    na = [r["bot"] for r in ai_matrix if r.get("robots_authoritative") is False]
    if na:
        w(f"- User-triggered fetchers that may not follow robots.txt: {', '.join(na)}. Not fetched = token without a public User-Agent (robots verdict only).")
    bpc = evidence.get("bot_page_checks", [])
    bad_bp = [b for b in bpc if not b["same_bytes"] or b["status"] != b["browser_status"] or not b["robots_allowed"]]
    w(f"- Googlebot UA on {len(bpc)} inner pages: " + ("OK: same status and bytes as browser" if not bad_bp else "; ".join(f"{rel(b['url'])} {b['status']} vs {b['browser_status']}" for b in bad_bp)) + ".")

    # ---- pages
    w("\n## Pages\n")
    w("| page | st | lang (expected) | H1 | title (len) | description (len) | words | snippet | JSON-LD |\n|---|---|---|---|---|---|---|---|---|")
    def label(p):
        return rel(p["url"]) + (f" (redirect stub → {rel(p['redirect_stub'])})" if p.get("redirect_stub") else "")

    for p in pages:
        snip = "BLOCKED" if (p.get("snippet") or {}).get("blocked") else "ok"
        lg = _cell(p.get("html_lang"), 8) + (f" ({p.get('expected_lang')})" if p.get("lang_mismatch") else "")
        w(f"| {label(p)} | {p.get('status')} | {lg} | {p.get('h1_count')}: {_cell(' / '.join(p.get('headings', {}).get('h1', [])), 45)} | "
          f"{_cell(p.get('title'), 60)} ({p.get('title_length')}) | {_cell(p.get('description'), 70)} ({p.get('description_length')}) | {p.get('word_count')} | {snip} | {_cell(', '.join(p.get('jsonld', {}).get('types', [])[:6]), 40)} |")
    w("\n### Page signals\n")
    w("| page | canonical | robots / x-robots | hreflang | img n/noalt | anchors out | nohref/js/hash/empty/generic | ext rel tot/nf/sp/ugc/none | scripts ext/inline | bytes | ms |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for p in pages:
        im, lq, er = p.get("images", {}), p.get("link_quality", {}), p.get("external_rel", {})
        cn = p.get("canonical")
        canon = "self" if cn and not p.get("canonical_mismatch") else (rel(cn) if cn else "none")
        rb = "/".join(x for x in [p.get("meta_robots"), p.get("x_robots_tag")] if x) or "—"
        w(f"| {label(p)} | {_cell(canon, 30)} | {_cell(rb, 40)} | {len(p.get('hreflang') or [])} | {im.get('count')}/{im.get('missing_alt')} | {p.get('links', {}).get('outgoing_links_count')} | "
          f"{lq.get('nohref_count')}/{lq.get('javascript_count')}/{lq.get('hash_only_count')}/{lq.get('empty_anchor_count')}/{lq.get('generic_anchor_count')} | "
          f"{er.get('total')}/{er.get('nofollow')}/{er.get('sponsored')}/{er.get('ugc')}/{er.get('no_rel')} | {p.get('scripts', {}).get('external_count')}/{p.get('scripts', {}).get('inline_count')} | {(p.get('size') or {}).get('total_bytes')} | {p.get('response_ms')} |")
    jb = [f"{rel(p['url'])} {p['link_quality']['js_bound_href']['count']} {p['link_quality']['js_bound_href']['examples'][:2]}" for p in pages if (p.get("link_quality") or {}).get("js_bound_href", {}).get("count")]
    fr = [f"{rel(p['url'])} {p['link_quality']['fragment_only']['count']}" for p in pages if (p.get("link_quality") or {}).get("fragment_only", {}).get("count")]
    if jb or fr:
        w("- js-bound hrefs (URL only in :href/x-bind/ng-href, not crawlable): " + ("; ".join(jb[:6]) or "none")
          + ". #fragment-only links (in-page, not counted as non-crawlable): " + (", ".join(fr[:8]) + (f" (+{len(fr) - 8})" if len(fr) > 8 else "") if fr else "none") + ".")
    anomalies = []
    for p in pages:
        x = []
        if p.get("redirect_history"): x.append(f"redirects {p['redirect_history']} types {p.get('redirect_types')}")
        if p.get("js_shell_suspected") and not p.get("redirect_stub"): x.append("JS shell suspected")
        if p.get("challenge_suspected"): x.append("challenge page suspected")
        if p.get("heading_skips"): x.append(f"heading skips {p['heading_skips']}")
        if p.get("broken_anchors"): x.append(f"broken anchors {p['broken_anchors'][:3]}")
        if p.get("canonical_header_conflict"): x.append("Link-header canonical conflicts")
        if (p.get("size") or {}).get("past_limit"): x.append(f"past 2 MiB: {p['size']['past_limit']}")
        if p.get("meta_refresh") or p.get("js_redirect_suspected"): x.append(f"meta refresh/JS redirect {(p.get('meta_refresh') or {}).get('target')}/{p.get('js_redirect_suspected')}")
        if p.get("retry_after"): x.append(f"Retry-After {p['retry_after']}")
        ci = p.get("canonical_info") or {}
        if ci.get("multiple_conflicting") or (ci.get("count") and not ci.get("in_head")) or ci.get("has_fragment"): x.append(f"canonical oddities {ci}")
        if p.get("noindex_canonical_other"): x.append("noindex page with a canonical to another URL")
        rd = p.get("robots_directives") or {}
        if rd.get("restrictive") or rd.get("conflicts") or rd.get("unavailable_after"): x.append(f"directives {rd.get('restrictive')} conflicts {rd.get('conflicts')} unavailable_after {rd.get('unavailable_after')} (expired={rd.get('unavailable_after_expired')})")
        ap = p.get("ai_prefs") or {}
        if ap.get("bingbot_meta") or ap.get("x_robots_ai") or ap.get("noarchive") or ap.get("nocache"): x.append(f"AI prefs {ap}")
        ts = p.get("text_signals") or {}
        if ts.get("hidden", {}).get("elements"): x.append(f"hidden text {ts['hidden']}")
        he = p.get("head_extras") or {}
        if he.get("rel_next") or he.get("rel_prev") or he.get("geo_meta"): x.append(f"head extras {he}")
        if p.get("meta_tags", {}).get("keywords"): x.append(f"meta keywords {_cell(p['meta_tags']['keywords'], 60)}")
        im = p.get("images", {})
        if im.get("empty_alt") or im.get("css_background_inline") or im.get("srcset_without_src") or im.get("generic_filenames"): x.append(f"images empty_alt={im.get('empty_alt')} css_bg={im.get('css_background_inline')} srcset_no_src={im.get('srcset_without_src')} generic_names={im.get('generic_filenames')}")
        vd = p.get("video") or {}
        if vd.get("video_tags") or vd.get("embeds"): x.append(f"video {vd}")
        if p.get("analytics_detected"): x.append(f"analytics {p['analytics_detected']}")
        if x:
            anomalies.append(f"- {rel(p['url'])}: " + "; ".join(x))
    w("\n### Page anomalies\n")
    w("\n".join(anomalies) if anomalies else "- OK: no redirects, shells, heading skips, oversize, directives or hidden text on sampled pages.")

    # ---- structured data
    w("\n## Structured data\n")
    sd_rows = []
    for p in pages:
        sd = p.get("structured_data") or {}
        bad = [f"{i['type']} missing {i['missing_required'] + i['missing_one_of']}" for i in sd.get("items", []) if i["missing_required"] or i["missing_one_of"]]
        extra = []
        if sd.get("parse_errors"): extra.append(f"parse errors {sd['parse_errors'][:2]}")
        if sd.get("self_serving_review"): extra.append("self-serving review markup")
        if sd.get("paywall_markup"): extra.append("paywall markup")
        if bad or extra:
            sd_rows.append(f"- {rel(p['url'])}: " + "; ".join(bad + extra))
    home = pages[0] if pages else {}
    wn = (home.get("structured_data") or {}).get("website_node", {})
    w(f"- Types per page: " + "; ".join(f"{rel(p['url'])}: {','.join(p.get('jsonld', {}).get('types', [])) or 'none'}" for p in pages if p.get("jsonld", {}).get("types")) + f". Pages with no JSON-LD: {sum(1 for p in pages if not p.get('jsonld', {}).get('types'))}/{len(pages)}.")
    w(f"- Home WebSite node: present={wn.get('present')} name={wn.get('has_name')} url={wn.get('has_url')}. FAQ/HowTo: " + (", ".join(f"{rel(p['url'])} faq={p['jsonld']['faq_count']} howto_steps={p['jsonld']['howto_step_count']}" for p in pages if p.get("jsonld", {}).get("faq_count") or p.get("jsonld", {}).get("howto_step_count")) or "none") + ".")
    w("\n".join(sd_rows) if sd_rows else "- OK: every typed node has its required properties; no parse errors.")
    recs = {}
    for p in pages:
        for i in (p.get("structured_data") or {}).get("items", []):
            if i["missing_recommended"]:
                recs.setdefault(f"{i['type']} {i['missing_recommended']}", []).append(rel(p["url"]))
    if recs:
        w("- Missing recommended: " + "; ".join(f"{k} on {v[:3]}" for k, v in recs.items()))

    # ---- dates, authors, trust
    w("\n## Dates, authors and trust\n")
    drows = []
    for p in pages:
        d = p.get("dates") or {}
        au = p.get("author_signals") or {}
        tl = p.get("trust_links") or {}
        parts = []
        if d.get("date_published") or d.get("date_modified") or d.get("visible"):
            parts.append(f"published {d.get('date_published')} modified {d.get('date_modified')} visible {d.get('visible')} Last-Modified {d.get('last_modified_header')} sitemap {d.get('sitemap_lastmod')} issues {d.get('issues')}")
        if any(au.values()): parts.append(f"author {au}")
        if any(tl.values()): parts.append(f"trust links {[k for k, v in tl.items() if v]}")
        if p.get("time_count"): parts.append(f"<time> x{p['time_count']}")
        if parts:
            drows.append(f"- {rel(p['url'])}: " + "; ".join(parts))
    w("\n".join(drows) if drows else "- OK: no dated, authored or trust-linked pages in the sample (none needed unless the profile is blog/news/ecommerce).")
    same = (evidence.get("dates") or {}).get("identical_across_pages")
    if same:
        w(f"- Same {same['source']} `{same['value']}` on all {same['pages']} sampled pages: likely a build-time stamp, not an edit date.")
    w(f"- Pages with no author signal: {sum(1 for p in pages if not any((p.get('author_signals') or {}).values()))}/{len(pages)}; with no privacy/terms/contact/about link: {sum(1 for p in pages if not any((p.get('trust_links') or {}).values()))}/{len(pages)}.")

    # ---- text
    w("\n## Text and content\n")
    w("Excerpts are short; read `pages/<file>.html` for the full text before judging any indicator.\n")
    seen: dict = {}
    for p in pages:
        ex = (p.get("text_excerpt") or "")[:240]
        ts = p.get("text_signals") or {}
        pg = ts.get("paragraphs", {})
        if p.get("redirect_stub"):
            w(f"- {label(p)}: meta-refresh stub, no content; text checks use the effective home.")
            continue
        head = f"- {rel(p['url'])} ({p.get('saved_html')}): words {p.get('word_count')}, numbers {p.get('numbers_count')}, years {p.get('years_found')}, '?' {p.get('question_marks')}, details/summary {p.get('details_count')}/{p.get('summary_count')}, paragraphs {pg.get('count')} (median {pg.get('median_words')} words, short {pg.get('short_share')}), top terms " + ", ".join(f"{t['term']} {t['count']}" for t in (ts.get("top_terms") or [])[:3]) + ". "
        if p.get("text_hash") in seen:
            head += f"Text identical to {rel(seen[p['text_hash']])}."
        else:
            seen[p.get("text_hash")] = p["url"]
            head += f"Excerpt: {ex}"
        w(head)
    w("\n### JSON-LD nodes (deduplicated)\n")
    shown = set()
    for p in pages:
        out = []
        for node in p.get("jsonld", {}).get("nodes", [])[:10]:
            key = re.sub(r"https?://[^/\"]+", "", json.dumps(node, ensure_ascii=False))
            if key not in shown:
                shown.add(key)
                out.append(jsonld_line(node))
        if out:
            w(f"- {rel(p['url'])}:")
            for o in out:
                w(f"  - {o}")
    if not shown:
        w("- none")

    # ---- cross-page
    w("\n## Cross-page\n")
    dup = evidence.get("duplicates", {})
    near = dup.get("near_content") or []
    cc_bad = [c for c in evidence["canonical_checks"] if c["status"] != 200 or c["redirected"] or (c["target_noindex"] and not c["self_ref"]) or not c["self_ref"] or not c["absolute"] or c["has_fragment"] or c["multiple_conflicting"] or not c["in_head"]]
    mq = evidence["meta_quality"]
    w(f"- Identical text: {[[rel(u) for u in g] for g in dup.get('content', [])] or 'none'}. Near-duplicate text (≥80% shingle overlap): " + ("none" if not near else "; ".join(f"{paths(g['urls'], 5)} ({g['min_similarity']})" for g in near[:4])) + ".")
    w(f"- Titles: missing={len(mq['titles']['missing'])} duplicate pages={mq['titles']['duplicate_pages']} generic={mq['titles'].get('generic')} suffixes={mq['titles']['suffixes']}; descriptions: missing={len(mq['descriptions']['missing'])} duplicate pages={mq['descriptions']['duplicate_pages']} boilerplate groups={len(mq['descriptions']['boilerplate'])}. Duplicate title groups: {[[rel(u) for u in g][:6] for g in dup.get('titles', [])] or 'none'}.")
    w("- Canonical targets: " + ("OK: every canonical is absolute, in head, self-referencing, 200, not redirected, not noindex" if not cc_bad else "; ".join(f"{rel(c['page'])} → {rel(c['canonical'])} status {c['status']} redirected={c['redirected']} noindex={c['target_noindex']}" for c in cc_bad)) + ".")
    hc = evidence["hreflang_check"]
    hbad = [h for h in hc["pages"] if h["invalid_codes"] or h["reciprocal_missing"] or not h["self_ref"] or h["duplicate_codes"]]
    w(f"- hreflang: pages with tags={sum(1 for h in hc['pages'] if h['count'])}, x-default anywhere={hc['x_default_anywhere']}, methods={hc.get('methods')}. " + ("OK" if not hbad else "; ".join(f"{rel(h['url'])} invalid={h['invalid_codes']} self={h['self_ref']} missing={[rel(m['to']) for m in h['reciprocal_missing']]}" for h in hbad if h["count"])))
    orp = evidence["orphans"]
    w(f"- Possible orphans (hint only; every link counts, nav included): {paths(orp['possible_orphans'], 8) or 'none'}. Linked from another page's nav/header/footer: {orp.get('nav_linked')}/{orp.get('checked')}.")
    nlc = evidence.get("nav_link_check") or {}
    w(f"- Nav links outside the sample (home nav/header/footer, HEAD): checked {nlc.get('checked')}{' (capped at 30)' if nlc.get('capped') else ''}, broken: "
      + ("; ".join(f"{rel(b['url'])} {b['status']}" for b in nlc.get("broken", [])[:8]) + (f" (+{len(nlc['broken']) - 8})" if len(nlc.get("broken", [])) > 8 else "") if nlc.get("broken") else "none (OK)") + ".")
    ilc = evidence.get("internal_link_checks", {})
    w(f"- Internal link targets outside the sample: checked {ilc.get('checked')}, broken {len(ilc.get('broken', []))}, redirected {len(ilc.get('redirected', []))}: " + ("OK" if not (ilc.get("broken") or ilc.get("redirected")) else "; ".join(f"{rel(r['url'])} {r.get('status')}" for r in ilc.get("results", []) if r.get("status") != 200)[:300]))

    w("\n## Limits\n")
    w("- Anonymous public requests; no GSC, analytics or backlinks. Raw HTML only unless Playwright is installed. CrUX only with `CRUX_API_KEY`. Sample only, no crawl: orphans, duplicate scale and sitemap quality hold inside the sample. Bot checks use the User-Agent string, not Google's IPs. Force key pages with `--urls`.")
    w("- prompt-tracking.csv: template for measuring citations, see reference/prompt-tracking.md.")
    return "\n".join(md) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Collect public SEO/AEO/GEO evidence for a site.")
    ap.add_argument("url", help="URL or domain (e.g. https://example.com or example.com)")
    ap.add_argument("--out", help=f"Output dir (default: {Path(tempfile.gettempdir()) / 'seo-audit'}/<host>)")
    ap.add_argument("--max-pages", type=int, default=10, help="Max pages to sample, home included; --urls pages come on top (default: 10)")
    ap.add_argument("--urls", default="", help="Comma-separated paths or URLs that must be sampled, added on top of --max-pages (e.g. /pricing,/blog/post)")
    ap.add_argument("--timeout", type=int, default=15)
    ap.add_argument("--alt-host", default="", help="host[:port] to test as the www/apex alternative (default: derived from the site host)")
    ap.add_argument("--bot-pages", type=int, default=5, help="Googlebot UA re-fetch of up to N sampled pages besides home (default 5; 0 disables)")
    ap.add_argument("--no-headless", action="store_true", help="skip the optional Playwright render even if it is installed")
    args = ap.parse_args()
    PROBES.clear()

    raw = args.url.strip()
    if not re.match(r"^https?://", raw):
        raw = "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    host = (parsed.hostname or "").lower()
    if not host:
        print("Invalid URL", file=sys.stderr)
        return 2
    site_url = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path or "/", "", "", ""))
    out_dir = Path(args.out) if args.out else Path(tempfile.gettempdir()) / "seo-audit" / host
    out_dir.mkdir(parents=True, exist_ok=True)
    site_host = host.removeprefix("www.")

    evidence: dict = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target": raw,
        "site_host": host,
        "timeout_seconds": args.timeout,
        "max_pages": args.max_pages,
    }

    # 1. Root: https and http redirect
    https_res = fetch(site_url, timeout=args.timeout, purpose="root")
    final_root = https_res.get("final_url") or site_url
    # internal vs external is judged against the host the home ends up on (the target may redirect
    # to another host); www/apex stay equivalent because the www. prefix is dropped
    final_host = (urllib.parse.urlparse(final_root).hostname or host).lower()
    site_host = final_host.removeprefix("www.")
    evidence["final_host"] = final_host
    evidence["http_root"] = {k: v for k, v in https_res.items() if k not in ("text", "headers")}
    evidence["http_root"]["headers"] = https_res.get("headers", {})
    http_url = urllib.parse.urlunparse(("http", parsed.netloc, parsed.path or "/", "", "", ""))
    http_res = fetch(http_url, timeout=args.timeout, purpose="http-plain")
    evidence["http_plain"] = {k: v for k, v in http_res.items() if k not in ("text", "headers")}
    evidence["http_plain"].update(redirect_summary(http_res))
    evidence["http_plain"]["target_is_https"] = parsed.scheme == "https"

    # Response time: median of 3 fresh requests to the final URL (a single request
    # often includes a cold start or the redirect chain).
    rt_samples = [fetch(final_root, timeout=args.timeout, max_bytes=2_000_000, purpose="root-timing").get("elapsed_ms") for _ in range(3)]
    rt_samples = [x for x in rt_samples if x is not None]
    evidence["root_response_ms"] = {
        "url": final_root,
        "samples": rt_samples,
        "median": statistics.median_low(rt_samples) if rt_samples else None,
    }

    # other root candidates (www/apex)
    root_parsed = urllib.parse.urlparse(final_root)
    parsed_final = root_parsed
    cur_host = (root_parsed.hostname or "").lower()
    is_ip = bool(re.fullmatch(r"[\d.]+|\[?[\da-f]*:[\da-f:]*\]?", cur_host)) or cur_host == "localhost"
    alt_netloc = args.alt_host.strip()
    if not alt_netloc and not is_ip:
        alt_netloc = f"www.{cur_host}" if not cur_host.startswith("www.") else cur_host.removeprefix("www.")
        if root_parsed.port:
            alt_netloc += f":{root_parsed.port}"
    alt = {"url": None, "checked": False}
    if alt_netloc:
        alt_url = f"{root_parsed.scheme}://{alt_netloc}{root_parsed.path or '/'}"
        alt_res = fetch(alt_url, timeout=args.timeout, purpose="alt-host")
        summ = redirect_summary(alt_res)
        final_host = (urllib.parse.urlparse(alt_res.get("final_url") or "").hostname or "").lower()
        alt = {
            "url": alt_url, "checked": True, "status": alt_res.get("status"), "final_url": alt_res.get("final_url"),
            "error": alt_res.get("error") if not alt_res.get("status") else None,
            "redirect_history": alt_res.get("redirect_history"), **summ,
            "converges": bool(alt_res.get("status") and final_host == cur_host and summ["hops"] >= 1),
            "served_directly": bool(alt_res.get("status") == 200 and summ["hops"] == 0),
        }
    else:
        alt["skipped_reason"] = "IP or localhost host: no www/apex counterpart"
    evidence["alternative_host"] = alt
    evidence["url_variants"] = {"alt_host": alt, "http_to_https": evidence["http_plain"]}

    # SEO-02: forged URL must be a real 404/410
    forged = urllib.parse.urljoin(final_root, f"/__x404-{hashlib.sha1(cur_host.encode()).hexdigest()[:10]}")
    f404 = fetch(forged, timeout=args.timeout, purpose="forged-404")
    f_text = f404.get("text") or ""
    f_title = re.search(r"(?is)<title[^>]*>(.*?)</title>", f_text)
    evidence["soft404"] = {
        "url": forged, "status": f404.get("status"), "final_url": f404.get("final_url"), "bytes": f404.get("bytes"),
        "redirect_history": f404.get("redirect_history"),
        "title": re.sub(r"\s+", " ", f_title.group(1)).strip()[:120] if f_title else "",
        "noindex_meta": bool(re.search(r"(?i)<meta[^>]+name=[\"']robots[\"'][^>]*noindex", f_text)),
        "looks_like_not_found": bool(re.search(r"(?i)not found|404|n[ãa]o encontrad|n[ãa]o existe|doesn.t exist", f_text[:6000])),
        "soft_404": bool(f404.get("status") and 200 <= f404["status"] < 300),
    }

    # 2. Standard endpoints
    endpoints = {}
    endpoint_names = [
        ("robots.txt", "/robots.txt"),
        ("sitemap.xml", "/sitemap.xml"),
        ("llms.txt", "/llms.txt"),
        ("llms-full.txt", "/llms-full.txt"),
        ("profile.json", "/profile.json"),
        ("resume.md", "/resume.md"),
        ("curriculo.md", "/curriculo.md"),
    ]
    endpoints_dir = out_dir / "endpoints"
    endpoints_dir.mkdir(parents=True, exist_ok=True)
    for name, path in endpoint_names:
        url = urllib.parse.urljoin(final_root, path)
        res = fetch(url, timeout=args.timeout, purpose=name)
        if name == "robots.txt":
            robots_res = res
        if name == "sitemap.xml":
            sitemap_probe_res = res
        rec = {
            "url": url,
            "status": res.get("status"),
            "content_type": res.get("headers", {}).get("content-type", ""),
            "bytes": res.get("bytes"),
            "error": res.get("error"),
            "final_url": res.get("final_url"),
            "redirect_history": res.get("redirect_history"),
            "probe_id": res.get("probe_id"),
            "text_preview": res.get("text", "")[:1500],
        }
        if res.get("status") == 200 and res.get("text"):
            saved = endpoints_dir / name
            saved.write_text(res["text"], encoding="utf-8", errors="replace")
            rec["saved_to"] = str(saved.relative_to(out_dir))
            rec["chars"] = len(res["text"])
        endpoints[name] = rec

    robots_rec = endpoints["robots.txt"]
    robots_text = robots_res.get("text", "") if robots_res.get("status") and 200 <= robots_res["status"] < 300 else ""
    robots_analysis = parse_robots(robots_text, robots_res.get("status"))
    if robots_text:
        robots_rec["raw"] = robots_text[:5000]
    charset = re.search(r"charset=([\w-]+)", robots_rec.get("content_type", ""), re.I)
    rhost = (urllib.parse.urlparse(robots_res.get("final_url") or "").hostname or "").lower()
    robots_analysis.update({
        "status": robots_res.get("status"),
        "bytes": robots_res.get("bytes"),
        "over_500kib": (robots_res.get("bytes") or 0) > ROBOTS_LIMIT,
        "bom": robots_text.startswith("\ufeff"),
        "utf8_valid": "\ufffd" not in robots_text and (not charset or charset.group(1).lower().replace("_", "-") in ("utf-8", "utf8")),
        "redirect_history": robots_res.get("redirect_history"),
        "redirect_hops": len(robots_res.get("redirect_history") or []),
        "same_host_as_site": rhost == (urllib.parse.urlparse(final_root).hostname or "").lower(),
        "probe_id": robots_res.get("probe_id"),
    })
    robots_groups = robots_analysis["groups"]
    evidence["robots"] = robots_analysis

    # 3. Sitemap discovery (robots.txt Sitemap: lines first, then probes) + parsing (index + children)
    sitemap_entries: list[dict] = []
    sitemap_children: list[str] = []
    discovered_via = None
    sm_url_found = None
    sm_res = None
    probed_sitemaps: list[dict] = []
    root_probe = {"url": endpoints["sitemap.xml"]["url"], "status": endpoints["sitemap.xml"]["status"]}

    def try_sitemap(url: str, known: dict | None = None, purpose: str = "sitemap-discovery"):
        res_ = known if known is not None else fetch(url, timeout=args.timeout, purpose=purpose)
        ok = False
        if res_.get("status") == 200 and res_.get("text"):
            ents, kids = parse_sitemap_xml(res_["text"])
            ok = bool(ents or kids)
        probed_sitemaps.append({"url": url, "status": res_.get("status"), "valid": ok})
        return ok, res_

    for sm in robots_analysis.get("sitemaps", [])[:5]:
        ok, r_ = try_sitemap(urllib.parse.urljoin(final_root, sm))
        if ok:
            discovered_via, sm_url_found, sm_res = "robots", urllib.parse.urljoin(final_root, sm), r_
            break
    if not sm_res:
        for sp in ("/sitemap.xml", "/sitemap_index.xml", "/sitemap-index.xml", "/wp-sitemap.xml"):
            u_ = urllib.parse.urljoin(final_root, sp)
            known = sitemap_probe_res if sp == "/sitemap.xml" else None
            ok, r_ = try_sitemap(u_, known)
            if ok:
                discovered_via, sm_url_found, sm_res = f"probe:{sp}", u_, r_
                break
    sitemap_raw_text = ""
    if sm_res:
        sitemap_raw_text = sm_res.get("text", "") or ""
        entries, children = parse_sitemap_xml(sitemap_raw_text)
        sitemap_children = children
        sitemap_entries.extend(entries)
        for child in children[:5]:
            cres = fetch(child, timeout=args.timeout, purpose="sitemap-child")
            if cres.get("status") == 200:
                child_entries, _ = parse_sitemap_xml(cres.get("text", ""))
                sitemap_entries.extend(child_entries)
            else:
                endpoints.setdefault("sitemap_children_errors", []).append({"url": child, "status": cres.get("status"), "error": cres.get("error")})
        if discovered_via != "probe:/sitemap.xml":
            saved = endpoints_dir / "sitemap.xml"
            saved.write_text(sitemap_raw_text, encoding="utf-8", errors="replace")
            endpoints["sitemap.xml"] = {
                "url": sm_url_found, "status": sm_res.get("status"), "content_type": sm_res.get("headers", {}).get("content-type", ""),
                "bytes": sm_res.get("bytes"), "error": None, "final_url": sm_res.get("final_url"),
                "redirect_history": sm_res.get("redirect_history"), "probe_id": sm_res.get("probe_id"),
                "text_preview": sitemap_raw_text[:1500], "saved_to": str(saved.relative_to(out_dir)), "chars": len(sitemap_raw_text),
            }
    sitemap_norm_groups: dict[str, list[str]] = {}
    for entry in sitemap_entries:
        sitemap_norm_groups.setdefault(norm_url(entry["loc"]), []).append(entry["loc"])
    sitemap_duplicate_urls = [urls for urls in sitemap_norm_groups.values() if len(urls) > 1]
    evidence["sitemap"] = {
        "url": endpoints["sitemap.xml"]["url"],
        "status": endpoints["sitemap.xml"]["status"],
        "discovered_via": discovered_via,
        "declared_in_robots": bool(robots_analysis.get("sitemaps")),
        "probes": probed_sitemaps,
        "is_index": bool(sitemap_children),
        "children_count": len(sitemap_children),
        "url_count": len(sitemap_entries),
        "lastmod_values": sorted({e["lastmod"] for e in sitemap_entries if e.get("lastmod")})[:20],
        "all_same_lastmod": len({e["lastmod"] for e in sitemap_entries if e.get("lastmod")}) == 1 if any(e.get("lastmod") for e in sitemap_entries) else False,
        "with_hreflang": sum(1 for e in sitemap_entries if e.get("alternates")),
        "entries_sample": sitemap_entries[:120],
        "entries_truncated": len(sitemap_entries) > 120,
        "image_entries": len(re.findall(r"<image:image\b", sitemap_raw_text)),
        "duplicate_urls": sitemap_duplicate_urls,
    }
    sm_urls = [e["loc"] for e in sitemap_entries]
    hyg = Counter()
    hyg_examples = []
    for u in sm_urls:
        for issue in url_hygiene(u):
            hyg[issue] += 1
            if len(hyg_examples) < 8:
                hyg_examples.append({"url": u, "issue": issue})
    sm_host_ok = lambda u: (urllib.parse.urlparse(u).hostname or "").lower().endswith(site_host)  # noqa: E731
    evidence["sitemap"].update({
        "checks": {
            "declared_in_robots": bool(robots_analysis.get("sitemaps")),
            "relative_urls": sum(1 for u in sm_urls if not re.match(r"^https?://", u)),
            "other_host_urls": sum(1 for u in sm_urls if re.match(r"^https?://", u) and not sm_host_ok(u)),
            "bytes": endpoints["sitemap.xml"].get("bytes"),
            "over_50mb": (endpoints["sitemap.xml"].get("bytes") or 0) > 50 * 1024 * 1024,
            "over_50k_urls": len(sitemap_entries) > 50_000,
        },
        "hygiene": {"checked": len(sm_urls), "issues_total": sum(hyg.values()), "by_issue": dict(hyg), "examples": hyg_examples},
        "lastmod_invalid": [e["lastmod"] for e in sitemap_entries if e.get("lastmod") and not W3C_DATE.match(e["lastmod"])][:10],
    })
    evidence["endpoints"] = endpoints

    # 4. Pages sample
    sample_urls: list[str] = []
    seen = set()

    def add_url(u: str):
        if not u:
            return
        n = norm_url(u)
        if n not in seen:
            seen.add(n)
            sample_urls.append(u)

    # Order: home, forced --urls, then round-robin across site sections so one big
    # section (e.g. 150 calculators) cannot crowd out pricing, blog or docs.
    add_url(final_root)
    root_refresh = parse_meta_refresh(next((m.get("content", "") for m in (lambda pp: (pp.feed(https_res.get("text") or ""), pp.meta)[1])(PageParser()) if m.get("http-equiv", "").lower() == "refresh"), None))
    if root_refresh and root_refresh.get("target"):
        eff = urllib.parse.urljoin(final_root, root_refresh["target"])
        evidence["effective_home"] = {"url": eff, "via": "meta_refresh", "delay": root_refresh["delay"], "root_url": final_root}
        add_url(eff)
    origin_root = urllib.parse.urlunparse((parsed_final.scheme, parsed_final.netloc, "/", "", "", ""))
    # --urls are additive: they sit right after home but do not use --max-pages slots.
    forced_urls: list[str] = []
    for forced in [u.strip() for u in args.urls.split(",") if u.strip()]:
        before = len(sample_urls)
        add_url(urllib.parse.urljoin(origin_root, forced))
        if len(sample_urls) > before:
            forced_urls.append(sample_urls[-1])
    page_cap = max(args.max_pages, 1) + len(forced_urls)
    home_for_locale = evidence.get("effective_home", {}).get("url") or final_root
    sections, locale_alternates = sitemap_sections([e["loc"] for e in sitemap_entries], home_for_locale)
    for key in sections:
        sections[key].sort(key=lambda u: 0 if IMPORTANT_PATH.search(urllib.parse.urlparse(u).path) else 1)
    section_counts = {k: len(v) for k, v in sections.items()}
    main_queues = [v for k, v in sections.items() if not LOW_VALUE_SECTION.match(k)]
    low_queues = [v for k, v in sections.items() if LOW_VALUE_SECTION.match(k)]
    for queues in (main_queues, low_queues):
        while len(sample_urls) < page_cap and any(queues):
            for q in queues:
                if q and len(sample_urls) < page_cap:
                    add_url(q.pop(0))
    sample_urls = sample_urls[:page_cap]
    # one other-locale page (beyond the cap) so hreflang reciprocity can be checked
    for alt in locale_alternates[:1]:
        add_url(alt)
    evidence["sampling"] = {
        "strategy": "home + forced --urls (on top of --max-pages) + round-robin by site section (segment after the locale on localized sites; important slugs first, low-value sections like jobs/legal last) + 1 other-locale page",
        "max_pages": args.max_pages,
        "forced": forced_urls,
        "locale_alternates": locale_alternates,
        "sections": section_counts,
    }

    pages = []
    for idx, url in enumerate(sample_urls):
        if idx == 0 and https_res.get("text"):
            res = https_res
        else:
            res = fetch(url, timeout=args.timeout, purpose="page")
        page = analyze_page(url, res, out_dir, site_host)
        if idx == 0:
            root_page = page
        pages.append(page)
    if evidence.get("effective_home"):
        root_page = next((q for q in pages if same_url(q["url"], evidence["effective_home"]["url"])), root_page)
        # the root is only a meta-refresh stub: page-level content checks belong to the effective home
        for q in pages:
            if q.get("meta_refresh") and same_url(q["url"], evidence["effective_home"]["root_url"]):
                q["redirect_stub"] = evidence["effective_home"]["url"]
    evidence["pages"] = pages
    evidence["pages_analyzed"] = [p["url"] for p in pages]
    evidence["pages_failed"] = [{"url": p["url"], "status": p["status"], "error": p["error"]} for p in pages if not p["status"] or p["status"] >= 400]

    # duplicate detection across sampled pages
    content_hash_groups: dict[str, list[str]] = {}
    title_groups: dict[str, list[str]] = {}
    desc_groups: dict[str, list[str]] = {}
    for p in pages:
        if p.get("text_hash") and p.get("word_count", 0) > 20:
            content_hash_groups.setdefault(p["text_hash"], []).append(p["url"])
        if p.get("title"):
            title_groups.setdefault(p["title"].strip().lower(), []).append(p["url"])
        if p.get("description"):
            desc_groups.setdefault(p["description"].strip().lower(), []).append(p["url"])
    evidence["duplicates"] = {
        "content": [urls for urls in content_hash_groups.values() if len(urls) > 1],
        "titles": [urls for urls in title_groups.values() if len(urls) > 1],
        "descriptions": [urls for urls in desc_groups.values() if len(urls) > 1],
        "near_content": near_duplicate_groups(pages),
    }
    for p in pages:
        p.pop("_shingles", None)

    # check a small sample of internal link targets not already crawled
    static_ext = re.compile(r"\.(?:pdf|jpe?g|png|webp|gif|svg|ico|css|js|zip|xml|txt|mp4|mp3|woff2?)$", re.I)
    sampled_norms = {norm_url(u) for u in sample_urls}
    link_candidates: list[str] = []
    seen_links: set[str] = set()
    origin = urllib.parse.urlunparse((root_parsed.scheme, root_parsed.netloc, "/", "", "", ""))
    # test each href as written (trailing slash kept, fragment dropped): a slash-stripped
    # path turns every /foo/ link on a trailing-slash site into a false redirect
    for p in pages:
        for full in p.get("_internal_urls") or [urllib.parse.urljoin(origin, x) for x in p.get("links", {}).get("internal_paths_all", [])]:
            if len(link_candidates) >= 12:
                break
            if static_ext.search(urllib.parse.urlparse(full).path):
                continue
            n = norm_url(full)
            if n in sampled_norms or n in seen_links:
                continue
            seen_links.add(n)
            link_candidates.append(full)
    link_checks = []
    broken_links = []
    for target in link_candidates:
        res = fetch(target, timeout=min(10, args.timeout), max_bytes=300_000, purpose="internal-link")
        rec = {"url": target, "status": res.get("status"), "error": res.get("error"),
               "final_url": res.get("final_url") if res.get("redirect_history") else None, "redirect_history": res.get("redirect_history")}
        link_checks.append(rec)
        if not res.get("status") or res.get("status") >= 400:
            broken_links.append(rec)
    redirected_links = [r for r in link_checks if r.get("redirect_history")]
    evidence["internal_link_checks"] = {"checked": len(link_checks), "broken": broken_links, "redirected": redirected_links, "results": link_checks}

    # status of the home's nav/header/footer links that are not in the sample (HEAD, GET fallback), max 30
    home_page = root_page  # the effective home when the root is a meta-refresh stub
    known_status = {norm_url(r["url"]): r for r in link_checks}
    nav_targets = [u for u in home_page.get("_nav_urls") or [] if norm_url(u) not in sampled_norms]
    nav_seen: set[str] = set()
    nav_targets = [u for u in nav_targets if not (norm_url(u) in nav_seen or nav_seen.add(norm_url(u)))]
    NAV_CHECK_CAP = 30
    nav_broken = []
    for target in nav_targets[:NAV_CHECK_CAP]:
        prev = known_status.get(norm_url(target))
        if prev is not None:
            status = prev.get("status")
        else:
            res = fetch(target, timeout=min(10, args.timeout), purpose="nav-link", method="HEAD")
            if not res.get("status") or res.get("status") in (403, 405, 501):
                res = fetch(target, timeout=min(10, args.timeout), max_bytes=100_000, purpose="nav-link")
            status = res.get("status")
        if not status or status >= 400:
            nav_broken.append({"url": target, "status": status, "from": home_page.get("url")})
    evidence["nav_link_check"] = {"checked": min(len(nav_targets), NAV_CHECK_CAP), "broken": nav_broken,
                                  "capped": len(nav_targets) > NAV_CHECK_CAP}

    # discover alternate endpoint links declared on home
    evidence["declared_alternates"] = root_page.get("alternate_links", []) if pages else []

    # ---- v3 analyses: sample-based, no crawl ------------------------------------
    by_requested = {norm_url(p["url"]): p for p in pages}
    by_final = {norm_url(p["final_url"]): p for p in pages if p.get("final_url")}
    sitemap_norms = {norm_url(e["loc"]): e for e in sitemap_entries}
    target_cache: dict[str, dict] = {}
    target_budget = [8]

    def parse_target(res: dict) -> dict:
        pr = PageParser()
        try:
            pr.feed(res.get("text", ""))
        except Exception:  # noqa: BLE001
            pass
        mt = {(m.get("name") or m.get("property") or "").lower(): m.get("content", "") for m in pr.meta}
        d = robots_directives(mt.get("robots", ""), mt.get("googlebot", ""), mt.get("bingbot", ""),
                              (res.get("headers") or {}).get("x-robots-tag", ""))
        hl = [{"lang": l.get("hreflang"), "href": l.get("href")} for l in pr.links
              if "alternate" in l.get("rel", "").lower() and l.get("hreflang")]
        return {"status": res.get("status"), "final_url": res.get("final_url"), "hops": len(res.get("redirect_history") or []),
                "noindex": d["noindex"], "hreflang": hl, "source": "fetched"}

    def quick_target(u: str) -> dict:
        n = norm_url(u)
        if n in by_requested:
            q = by_requested[n]
            return {"status": q["status"], "final_url": q["final_url"], "hops": len(q.get("redirect_history") or []),
                    "noindex": q["noindex"], "hreflang": q["hreflang"], "source": "sample"}
        if n in by_final:
            q = by_final[n]
            return {"status": q["status"], "final_url": q["final_url"], "hops": 0, "noindex": q["noindex"],
                    "hreflang": q["hreflang"], "source": "sample"}
        if n in target_cache:
            return target_cache[n]
        if target_budget[0] <= 0:
            return {"status": None, "source": "not fetched (budget)"}
        target_budget[0] -= 1
        target_cache[n] = parse_target(fetch(u, timeout=min(10, args.timeout), max_bytes=400_000, purpose="canonical/hreflang-target"))
        return target_cache[n]

    # robots x sample: noindex that crawlers cannot see, and blocked rendering resources (SEO-03/06)
    def g_allowed(bot: str, target_url: str) -> tuple[bool, str | None]:
        sem = robots_analysis["status_semantics"]
        if sem == "full_disallow":
            return False, "robots.txt unreachable (5xx/429): treated as full disallow"
        if sem != "parsed":
            return True, None
        tp = urllib.parse.urlparse(target_url)
        pol = robots_bot_policy(robots_groups, bot, (tp.path or "/") + (f"?{tp.query}" if tp.query else ""))
        return pol["allowed"], pol.get("matched_path")

    noindex_disallowed = []
    for p in pages:
        if p.get("status") == 200 and p.get("noindex"):
            ok, rule = g_allowed("Googlebot", p["url"])
            if not ok:
                noindex_disallowed.append({"url": p["url"], "path": urllib.parse.urlparse(p["url"]).path or "/", "matched_path": rule})
    blocked_resources = []
    for p in pages:
        if p.get("status") != 200:
            continue
        for kind, urls in p["resource_urls"].items():
            for ru in urls:
                if not (urllib.parse.urlparse(ru).hostname or "").lower().endswith(site_host):
                    continue
                for bot in ("Googlebot", "Bingbot"):
                    ok, rule = g_allowed(bot, ru)
                    if not ok and len(blocked_resources) < 40:
                        blocked_resources.append({"page": p["url"], "resource": ru, "kind": kind, "bot": bot, "matched_path": rule})
    robots_analysis["noindex_and_disallowed"] = noindex_disallowed
    robots_analysis["blocked_resources"] = blocked_resources

    # sitemap x sample (SEO-22/34)
    sm_issues = {"checked": 0, "non_200": [], "noindex": [], "redirected": [], "non_canonical": []}
    for p in pages:
        if norm_url(p["url"]) not in sitemap_norms:
            continue
        sm_issues["checked"] += 1
        if p.get("status") != 200:
            sm_issues["non_200"].append(p["url"])
        elif p.get("noindex"):
            sm_issues["noindex"].append(p["url"])
        # only when this exact URL redirects: the home page reuses the target fetch, whose history
        # may start at another host (apex vs www) than the sitemap URL
        hist_ = p.get("redirect_history") or []
        if hist_ and same_url(hist_[0].get("from") or "", p["url"]):
            sm_issues["redirected"].append(p["url"])
        if p.get("canonical_mismatch"):
            sm_issues["non_canonical"].append(p["url"])
    evidence["sitemap"]["sample_issues"] = sm_issues

    # canonical targets (SEO-21/22/23/40)
    canonical_checks = []
    for p in pages:
        if p.get("status") != 200 or not p.get("canonical"):
            continue
        c = urllib.parse.urljoin(p["final_url"] or p["url"], p["canonical"])
        info = p["canonical_info"]
        rec = {
            "page": p["url"], "canonical": c, "absolute": info["absolute"], "has_fragment": info["has_fragment"],
            "multiple_conflicting": info["multiple_conflicting"], "in_head": info["in_head"],
            "self_ref": same_url(c, p["final_url"] or p["url"]), "in_sitemap": norm_url(p["url"]) in sitemap_norms,
            "canonical_in_sitemap": norm_url(c) in sitemap_norms,
        }
        if rec["self_ref"]:
            rec.update({"status": p["status"], "redirected": False, "target_noindex": p["noindex"]})
        else:
            t = quick_target(c)
            rec.update({"status": t.get("status"), "redirected": (t.get("hops") or 0) > 0, "target_noindex": t.get("noindex"),
                        "target_source": t.get("source")})
        hl_targets = {norm_url(urllib.parse.urljoin(p["final_url"] or p["url"], h["href"] or "")) for h in p["hreflang"]}
        rec["points_to_other_language"] = bool(hl_targets and not rec["self_ref"] and norm_url(c) in hl_targets)
        canonical_checks.append(rec)
    evidence["canonical_checks"] = canonical_checks

    # hreflang (SEO-38/39/40)
    hl_pages = []
    x_default_any = False
    for p in pages:
        if p.get("status") != 200 or not p["hreflang"]:
            continue
        base_u = p["final_url"] or p["url"]
        own = {norm_url(x) for x in (p["url"], base_u, p.get("canonical") and urllib.parse.urljoin(base_u, p["canonical"])) if x}
        codes = [e["lang"] for e in p["hreflang"]]
        xd = any((c or "").lower() == "x-default" for c in codes)
        x_default_any = x_default_any or xd
        missing, unverified = [], []
        for e in p["hreflang"]:
            href = urllib.parse.urljoin(base_u, e["href"] or "")
            if norm_url(href) in own:
                continue
            t = quick_target(href)
            if t.get("status") is None:
                unverified.append(href)
            elif t["status"] != 200:
                missing.append({"to": href, "reason": f"target status {t['status']}"})
            else:
                back = {norm_url(urllib.parse.urljoin(t.get("final_url") or href, x["href"] or "")) for x in t.get("hreflang") or []}
                if not (back & own):
                    missing.append({"to": href, "reason": "no return link"})
        hl_pages.append({
            "url": p["url"], "count": len(codes), "codes": codes, "invalid_codes": [c for c in codes if not valid_hreflang(c)],
            "duplicate_codes": sorted({c for c in codes if codes.count(c) > 1}),
            "self_ref": any(norm_url(urllib.parse.urljoin(base_u, e["href"] or "")) in own for e in p["hreflang"]),
            "x_default": xd, "reciprocal_missing": missing, "unverified_targets": unverified,
        })
    evidence["hreflang_check"] = {
        "pages": hl_pages, "x_default_anywhere": x_default_any,
        "methods": {"html_pages": len(hl_pages), "sitemap_urls": evidence["sitemap"]["with_hreflang"]},
        "mixed_methods": bool(hl_pages and evidence["sitemap"]["with_hreflang"]),
    }
    home_has_hreflang = bool(root_page.get("hreflang"))
    if home_has_hreflang:
        lres = fetch(final_root, timeout=args.timeout, max_bytes=300_000, purpose="language-probe",
                     headers={"Accept-Language": "en-US,en;q=0.9"})
        evidence["language_probe"] = {
            "applicable": True, "accept_language": "en-US,en;q=0.9", "status": lres.get("status"), "final_url": lres.get("final_url"),
            "redirected": bool(lres.get("redirect_history")) and not same_url(lres.get("final_url") or "", final_root),
            "probe_id": lres.get("probe_id"),
        }
    else:
        evidence["language_probe"] = {"applicable": False, "redirected": False}

    # dates (SEO-35/48): join sitemap lastmod, then check consistency
    for p in pages:
        d = p["dates"]
        lm = (sitemap_norms.get(norm_url(p["url"])) or {}).get("lastmod")
        d["sitemap_lastmod"] = lm
        d["issues"] = date_issues(d)

    # build-time stamps: one dateModified / sitemap lastmod shared by every sampled page
    ok_dated = [p for p in pages if p.get("status") == 200]
    identical = None
    if len(ok_dated) >= 3:
        for key in ("date_modified", "sitemap_lastmod"):
            vals = [p["dates"].get(key) for p in ok_dated]
            if all(vals) and len(set(vals)) == 1:
                source = ("sitemap lastmod" if key == "sitemap_lastmod" else
                          ", ".join(sorted({p["dates"].get("date_modified_source") or "?" for p in ok_dated})))
                identical = {"value": vals[0], "source": source, "pages": len(ok_dated)}
                break
    evidence["dates"] = {"identical_across_pages": identical}

    # title / description quality across the sample (SEO-41/44)
    GENERIC_TITLES = {"home", "início", "inicio", "index", "untitled", "página inicial", "pagina inicial", "welcome", "bem-vindo",
                      "new page", "document", "app", "página sem título"}
    ok_pages = [p for p in pages if p.get("status") == 200 and not p.get("redirect_stub")]
    suffix_groups: dict[str, list[str]] = {}
    prefix_groups: dict[str, list[str]] = {}
    for p in ok_pages:
        t = p.get("title") or ""
        m = re.search(r"\s([|\-–—·•])\s+([^|\-–—·•]+)$", t)
        if m:
            suffix_groups.setdefault(f"{m.group(1)} {m.group(2).strip()}", []).append(p["url"])
        m = re.match(r"^([^|\-–—·•]+?)\s+([|\-–—·•])\s", t)
        if m:
            prefix_groups.setdefault(f"{m.group(1).strip()} {m.group(2)}", []).append(p["url"])
    desc_prefix: dict[str, list[str]] = {}
    for p in ok_pages:
        d = (p.get("description") or "").strip().lower()
        if len(d) >= 40:
            desc_prefix.setdefault(d[:40], []).append(p["url"])
    dup = evidence["duplicates"]
    evidence["meta_quality"] = {
        "titles": {
            "missing": [p["url"] for p in ok_pages if not p.get("title")],
            "duplicate_pages": sum(len(g) for g in dup["titles"]),
            "generic": [p["url"] for p in ok_pages if (p.get("title") or "").strip().lower() in GENERIC_TITLES],
            "suffixes": [{"text": k, "pages": len(v)} for k, v in suffix_groups.items() if len(v) >= 3],
            "prefixes": [{"text": k, "pages": len(v)} for k, v in prefix_groups.items() if len(v) >= 3],
        },
        "descriptions": {
            "missing": [p["url"] for p in ok_pages if not p.get("description")],
            "duplicate_pages": sum(len(g) for g in dup["descriptions"]),
            "boilerplate": [{"prefix": k, "urls": v[:8]} for k, v in desc_prefix.items() if len(v) >= 3],
        },
    }

    # possible orphans inside the sample (SEO-28): a hint only, never proof
    # Every link counts, nav/header/footer included, with no per-page cap (a long docs sidebar
    # would otherwise push most targets past internal_paths_all's 150 entries).
    def link_set(q: dict) -> set:
        return q.get("_internal_paths") or set(q.get("links", {}).get("internal_paths_all", []))

    def nav_path_set(q: dict) -> set:
        return {(urllib.parse.urlparse(u).path or "/").rstrip("/") or "/" for u in q.get("_nav_urls") or []}

    inbound: Counter = Counter()
    nav_inbound: Counter = Counter()
    for q in pages:
        for path in link_set(q):
            inbound[path] += 1
        for path in nav_path_set(q):
            nav_inbound[path] += 1
    orphan_candidates = []
    checked_orphans = 0
    nav_linked = 0
    for p in pages[1:]:
        if norm_url(p["url"]) not in sitemap_norms or p.get("status") != 200:
            continue
        checked_orphans += 1
        path = urllib.parse.urlparse(p["url"]).path or "/"
        path = path.rstrip("/") or "/"
        self_links = 1 if path in link_set(p) else 0
        if nav_inbound[path] - (1 if path in nav_path_set(p) else 0) > 0:
            nav_linked += 1
        if inbound[path] - self_links <= 0:
            orphan_candidates.append(p["url"])
    for q in pages:
        q.pop("_internal_paths", None)
        q.pop("_nav_urls", None)
    evidence["orphans"] = {
        "checked": checked_orphans, "possible_orphans": orphan_candidates[:30], "nav_linked": nav_linked,
        "caveat": "only the sampled pages' links are known; treat as a hint, not proof",
    }

    # mobile parity (SEO-19)
    mres = fetch(final_root, ua=UA_MOBILE, timeout=args.timeout, max_bytes=2_000_000, purpose="mobile-home")
    mpage = analyze_page(final_root, mres, out_dir, site_host, save=False)
    mobile_url, m_refresh = final_root, None
    # the desktop side compares the effective home (root meta refresh followed); do the same on mobile
    if evidence.get("effective_home") and (mpage.get("meta_refresh") or {}).get("target"):
        m_refresh = {"from": final_root, "target": mpage["meta_refresh"]["target"], "delay": mpage["meta_refresh"]["delay"]}
        mobile_url = urllib.parse.urljoin(final_root, m_refresh["target"])
        mres = fetch(mobile_url, ua=UA_MOBILE, timeout=args.timeout, max_bytes=2_000_000, purpose="mobile-home")
        mpage = analyze_page(mobile_url, mres, out_dir, site_host, save=False)

    def signature(pg: dict) -> dict:
        return {
            "status": pg.get("status"), "title": pg.get("title"), "description": pg.get("description"), "canonical": pg.get("canonical"),
            "meta_robots": [pg.get("meta_robots"), pg.get("x_robots_tag")], "noindex": pg.get("noindex"),
            "text_chars": pg.get("text_chars"), "links": pg.get("links", {}).get("anchor_count"),
            "jsonld": sorted(pg.get("jsonld", {}).get("types", [])), "jsonld_blocks": pg.get("jsonld", {}).get("blocks"),
            "h1": pg.get("headings", {}).get("h1"), "missing_alt": pg.get("images", {}).get("missing_alt"),
            "viewport": pg.get("viewport"),
        }

    dsig, msig = signature(root_page), signature(mpage)
    diffs = [k for k in ("status", "title", "description", "canonical", "meta_robots", "h1") if dsig[k] != msig[k]]
    if dsig["jsonld"] != msig["jsonld"] or dsig["jsonld_blocks"] != msig["jsonld_blocks"]:
        diffs.append("jsonld")
    for key, dk in (("text_chars", "text_chars"), ("links", "links")):
        dv, mv = dsig[dk] or 0, msig[dk] or 0
        if dv and not 0.8 <= (mv / dv) <= 1.25:
            diffs.append(key)
    if dsig["missing_alt"] != msig["missing_alt"]:
        diffs.append("images_alt")
    evidence["mobile"] = {
        "url": mobile_url, "ua": UA_MOBILE, "status": mres.get("status"), "probe_id": mres.get("probe_id"),
        "meta_refresh_followed": m_refresh, "desktop": dsig, "mobile": msig, "differences": diffs,
    }

    # favicon (SEO-47)
    icons = [i for i in root_page.get("icons", []) if "apple-touch" not in i["rel"].lower()]
    fav: dict = {"declared": bool(icons), "href": icons[0]["href"] if icons else None, "all_declared": root_page.get("icons", [])}
    fav_url = urllib.parse.urljoin(final_root, icons[0]["href"]) if icons and icons[0]["href"] else urllib.parse.urljoin(final_root, "/favicon.ico")
    if fav["href"] and fav["href"].startswith("data:"):
        fres = {"status": 200, "bytes": len(fav["href"]), "headers": {"content-type": "data-uri"}, "body": b"", "probe_id": None}
        fav["embedded_data_uri"] = True
    else:
        fres = fetch(fav_url, timeout=min(10, args.timeout), max_bytes=300_000, purpose="favicon", keep_body=True)
    fw, fh = image_dims(fres.get("body", b""), fres.get("headers", {}).get("content-type", ""), fav_url)
    fav.update({
        "url": fav_url, "status": fres.get("status"), "bytes": fres.get("bytes"),
        "content_type": fres.get("headers", {}).get("content-type", ""), "width": fw, "height": fh,
        "square": bool(fw and fh and fw == fh), "min_8x8": bool(fw and fh and fw >= 8 and fh >= 8),
        "larger_than_48": bool(fw and fh and fw > 48 and fh > 48),
        "same_host": fav.get("embedded_data_uri") or (urllib.parse.urlparse(fav_url).hostname or "").lower().removeprefix("www.") == site_host,
        "fallback_status": None if icons else fres.get("status"), "probe_id": fres.get("probe_id"),
    })
    if not icons:
        fav["status"] = fres.get("status")
    evidence["favicon"] = fav

    # og:image and main images (SEO-49/50/51), at most 6 fetches
    img_sources: dict[str, dict] = {}

    def add_img(u: str, declared: str, page_url: str):
        if not u or u.startswith("data:"):
            return
        full = urllib.parse.urljoin(page_url, u)
        rec = img_sources.setdefault(full, {"declared_in": [], "pages": []})
        if declared not in rec["declared_in"]:
            rec["declared_in"].append(declared)
        if page_url not in rec["pages"] and len(rec["pages"]) < 5:
            rec["pages"].append(page_url)

    ordered = [root_page] + [q for q in pages[1:]]
    add_img((root_page.get("og") or {}).get("og:image", ""), "og:image", root_page["url"])
    for im in (root_page.get("images", {}).get("sample") or [])[:2]:
        add_img(im.get("src", ""), "img", root_page["url"])
    for q in ordered[1:]:
        if q.get("status") == 200:
            add_img((q.get("og") or {}).get("og:image", ""), "og:image", q["url"])
    for q in ordered[1:]:
        if q.get("status") == 200:
            for im in (q.get("images", {}).get("sample") or [])[:1]:
                add_img(im.get("src", ""), "img", q["url"])
    images_checked = []
    for iu, meta in list(img_sources.items())[:6]:
        ires = fetch(iu, timeout=min(10, args.timeout), max_bytes=300_000, purpose="image", keep_body=True)
        w, h = image_dims(ires.get("body", b""), "", iu)
        ctype = ires.get("headers", {}).get("content-type", "")
        ext = Path(urllib.parse.urlparse(iu).path).suffix.lower()
        expect = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif", ".webp": "webp", ".svg": "svg", ".ico": "icon|ico"}.get(ext)
        images_checked.append({
            "url": iu, "status": ires.get("status"), "bytes": ires.get("bytes"), "content_type": ctype, "width": w, "height": h,
            "declared_in": meta["declared_in"], "pages": meta["pages"],
            "ext_matches_type": (bool(re.search(expect, ctype, re.I)) if expect and ctype else None),
            "probe_id": ires.get("probe_id"),
        })
    evidence["images_checked"] = images_checked

    # JS/CSS sizes and linked files (SEO-12/13)
    asset_sources: dict[str, str] = {}
    for q in pages[:6]:
        for kind in ("scripts", "styles"):
            for ru in q["resource_urls"][kind]:
                if (urllib.parse.urlparse(ru).hostname or "").lower().endswith(site_host):
                    asset_sources.setdefault(ru, kind)
    assets = []
    for ru, kind in list(asset_sources.items())[:6]:
        ares = fetch(ru, timeout=min(10, args.timeout), purpose="asset-size", method="HEAD")
        size = None
        try:
            size = int(ares.get("headers", {}).get("content-length", ""))
        except ValueError:
            pass
        if size is None and ares.get("status") == 200:
            gres = fetch(ru, timeout=min(10, args.timeout), max_bytes=GOOGLEBOT_LIMIT + 1024, purpose="asset-size")
            size = gres.get("bytes")
        ok, rule = g_allowed("Googlebot", ru)
        assets.append({"url": ru, "kind": kind, "status": ares.get("status"), "bytes": size,
                       "content_type": ares.get("headers", {}).get("content-type", ""),
                       "over_2mb": bool(size and size > GOOGLEBOT_LIMIT), "robots_blocked_googlebot": not ok})
    file_urls: list[str] = []
    for q in pages:
        for fu in q.get("_internal_urls") or [urllib.parse.urljoin(origin_root, x) for x in q.get("links", {}).get("internal_paths_all", [])]:
            if Path(urllib.parse.urlparse(fu).path).suffix.lower() in FILE_TYPES and fu not in file_urls:
                file_urls.append(fu)
    files = []
    for fu in file_urls[:3]:
        path = urllib.parse.urlparse(fu).path
        fres2 = fetch(fu, timeout=min(10, args.timeout), purpose="linked-file", method="HEAD")
        ct = fres2.get("headers", {}).get("content-type", "")
        files.append({"url": fu, "status": fres2.get("status"), "content_type": ct,
                      "content_type_ok": FILE_TYPES[Path(path).suffix.lower()] in ct.lower(),
                      "x_robots_tag": fres2.get("headers", {}).get("x-robots-tag", ""),
                      "bytes": int(fres2["headers"].get("content-length", 0) or 0) if fres2.get("headers") else None})
    evidence["resources"] = {"assets": assets, "files": files}

    # trailing-slash variant of one inner page (SEO-20)
    inner = next((q for q in pages[1:] if q.get("status") == 200 and not q.get("redirect_history") and urllib.parse.urlparse(q["url"]).path not in ("", "/")), None)
    if inner:
        iu = inner["url"]
        variant = iu.rstrip("/") if iu.endswith("/") else iu + "/"
        vres = fetch(variant, timeout=min(10, args.timeout), max_bytes=300_000, purpose="trailing-slash")
        vs = redirect_summary(vres)
        evidence["url_variants"]["trailing_slash"] = {
            "page": iu, "variant": variant, "status": vres.get("status"), "final_url": vres.get("final_url"), **vs,
            "behaviour": ("redirect" if vs["hops"] else ("404" if vres.get("status") == 404 else "serves_directly")),
        }
    else:
        evidence["url_variants"]["trailing_slash"] = {"skipped_reason": "no inner page in sample"}

    # upper-case path and tracking parameter on the same inner page (SEO-20)
    def variant_probe(label: str, page_url: str, variant: str) -> dict:
        vr = fetch(variant, timeout=min(10, args.timeout), max_bytes=300_000, purpose=label)
        vsum = redirect_summary(vr)
        return {"page": page_url, "variant": variant, "status": vr.get("status"), "final_url": vr.get("final_url"), **vsum,
                "behaviour": ("redirect" if vsum["hops"] else ("404" if vr.get("status") == 404 else "serves_directly"))}
    if inner:
        up = urllib.parse.urlparse(inner["url"])
        evidence["url_variants"]["uppercase_path"] = variant_probe(
            "uppercase-path", inner["url"], urllib.parse.urlunparse(up._replace(path=up.path.upper())))
        evidence["url_variants"]["tracking_param"] = variant_probe(
            "tracking-param", inner["url"], inner["url"] + ("&" if up.query else "?") + "utm_source=audit")
    else:
        evidence["url_variants"]["uppercase_path"] = {"skipped_reason": "no inner page in sample"}
        evidence["url_variants"]["tracking_param"] = {"skipped_reason": "no inner page in sample"}

    # conditional GET on the root (SEO-37): does the server answer 304 to its own validators?
    rh = {k.lower(): v for k, v in (https_res.get("headers") or {}).items()}
    cond_headers = {}
    if rh.get("etag"):
        cond_headers["If-None-Match"] = rh["etag"]
    if rh.get("last-modified"):
        cond_headers["If-Modified-Since"] = rh["last-modified"]
    cg = {"validators": {"etag": rh.get("etag"), "last_modified": rh.get("last-modified")}, "status": None, "supports_304": None}
    if cond_headers:
        cres = fetch(final_root, timeout=min(10, args.timeout), max_bytes=100_000, purpose="conditional-get", headers=cond_headers)
        cg.update({"status": cres.get("status"), "supports_304": cres.get("status") == 304})
    evidence["conditional_get"] = cg

    # Googlebot UA on sampled pages (SEO-10/82): partial proof, a forged UA does not use Google's IPs
    bot_page_checks = []
    for q in pages[1:1 + max(args.bot_pages, 0)]:
        gres = fetch(q["url"], ua=AI_BOTS["Googlebot"]["ua"], timeout=args.timeout, purpose="googlebot-page")
        bot_page_checks.append({
            "url": q["url"], "status": gres.get("status"), "browser_status": q.get("status"), "bytes": gres.get("bytes"),
            "browser_bytes": q.get("html_bytes"), "same_bytes": gres.get("bytes") == q.get("html_bytes"),
            "robots_allowed": g_allowed("Googlebot", q["url"])[0], "retry_after": gres.get("headers", {}).get("retry-after"),
            "probe_id": gres.get("probe_id"),
        })
    evidence["bot_page_checks"] = bot_page_checks

    # optional: headless render of home + first 2 pages (SEO-08/15/16)
    headless_urls = [q["url"] for q in pages[:3] if q.get("status") == 200]
    if args.no_headless or os.environ.get("SEO_AUDIT_NO_HEADLESS"):
        evidence["headless"] = "unavailable"
        evidence["headless_reason"] = "disabled (--no-headless)"
    else:
        hl = headless_collect(headless_urls, timeout_ms=args.timeout * 1000)
        if hl["status"] == "unavailable":
            evidence["headless"] = "unavailable"
            evidence["headless_reason"] = hl.get("reason")
        else:
            raw_by_url = {q["url"]: q for q in pages}
            for row in hl["pages"]:
                raw = raw_by_url.get(row["url"], {})
                row["raw_text_chars"] = raw.get("text_chars")
                row["raw_links"] = raw.get("links", {}).get("anchor_count")
                row["raw_noindex"] = raw.get("noindex")
                row["raw_canonical"] = raw.get("canonical")
            evidence["headless"] = hl
    evidence["headless_renders"] = len(evidence["headless"]["pages"]) if isinstance(evidence["headless"], dict) else 0

    # optional: field data
    origin_only = f"{root_parsed.scheme}://{root_parsed.netloc}"
    evidence["crux"] = crux_collect(os.environ.get("CRUX_API_KEY"), origin_only, final_root, args.timeout)

    # 5. AI bot matrix on root (robots policy for every token; live fetch where a UA exists)
    browser_hash = https_res.get("sha256")
    browser_bytes = https_res.get("bytes")
    ai_matrix = []
    for name, spec in AI_BOTS.items():
        row = {
            "bot": name,
            "operator": spec["operator"],
            "robots_authoritative": spec["robots_authoritative"],
            "role": spec["role"],
            "user_agent": spec["ua"] or None,
            "robots_policy": robots_analysis.get("ai_bot_policy", {}).get(name),
            "fetched": spec["fetch"],
            "status": None,
            "bytes": None,
            "same_hash_as_browser": None,
            "error": None,
        }
        if spec["fetch"]:
            res = fetch(final_root, ua=spec["ua"], timeout=args.timeout, purpose=f"bot:{name}")
            row.update({
                "status": res.get("status"),
                "bytes": res.get("bytes"),
                "same_hash_as_browser": res.get("sha256") == browser_hash,
                "same_bytes_as_browser": res.get("bytes") == browser_bytes,
                "error": res.get("error"),
            })
        robots_ok = (row["robots_policy"] or {}).get("allowed", True)
        fetch_ok = (not spec["fetch"]) or row["status"] == 200
        row["blocked"] = not (robots_ok and fetch_ok)
        row["block_reason"] = ", ".join(
            r for r, bad in (("robots.txt", not robots_ok), (f"HTTP {row['status']}", not fetch_ok)) if bad
        )
        ai_matrix.append(row)
    evidence["ai_bots"] = ai_matrix
    evidence["ai_bots_summary"] = {
        "search_or_user_blocked": [b["bot"] for b in ai_matrix if b["role"] in ("search", "user") and b["blocked"]],
        "training_blocked": [b["bot"] for b in ai_matrix if b["role"] == "training" and b["blocked"]],
        "content_differs_from_browser": [b["bot"] for b in ai_matrix if b["fetched"] and b["status"] == 200 and b["same_hash_as_browser"] is False],
    }
    by_operator: dict[str, dict] = {}
    for b in ai_matrix:
        slot = by_operator.setdefault(b["operator"], {}).setdefault(b["role"], {"bots": [], "blocked": []})
        slot["bots"].append(b["bot"])
        if b["blocked"]:
            slot["blocked"].append(b["bot"])
    evidence["ai_bots_summary"]["by_operator"] = by_operator
    evidence["snippet_blocked_pages"] = [p["url"] for p in pages if p.get("status") == 200 and (p.get("snippet") or {}).get("blocked")]

    evidence["probes"] = list(PROBES)
    evidence["cost"] = {
        "probes": len(PROBES),
        "http_requests": sum(1 + pr["hops"] for pr in PROBES),
        "headless_renders": evidence.get("headless_renders", 0),
        "crux_requests": sum(1 for pr in PROBES if pr["purpose"].startswith("crux")),
        "note": "http_requests counts every redirect hop; sampling only, no crawl",
    }

    # 6. Flags for the agent. Grouped by pattern so one layout defect repeated on
    # every page shows up once with a page count.
    flags: list[str] = []
    grouped: dict[str, list[str]] = {}

    def group_flag(key: str, url: str):
        grouped.setdefault(key, []).append(url)

    stub_skipped = False
    for p in pages:
        u = p["url"]
        stub = bool(p.get("redirect_stub"))  # content checks on a meta-refresh stub would only repeat "empty page"
        if p.get("status") != 200:
            flags.append(f"Status {p.get('status')}: {u}")
        if p.get("challenge_suspected"):
            flags.append(f"Possible bot challenge/WAF (status {p.get('status')}): {u}")
        if p.get("lang_mismatch"):
            flags.append(f"<html lang> mismatch: {u} has lang='{p.get('html_lang')}' but hreflang/URL says '{p.get('expected_lang')}'")
        if p.get("canonical_mismatch"):
            flags.append(f"Canonical differs from final URL: {u} -> {p.get('canonical')}")
        if p.get("canonical_header_conflict"):
            flags.append(f"HTML canonical conflicts with Link header on {u}: HTML={p.get('canonical')} header={p.get('link_header_canonical')}")
        if len(p.get("redirect_history") or []) > 1:
            flags.append(f"Redirect chain with {len(p.get('redirect_history'))} hops: {u}")
        if p.get("noindex") and p.get("status") == 200:
            flags.append(f"BLOCKER noindex: {u}")
        if (p.get("snippet") or {}).get("blocked") and p.get("status") == 200:
            flags.append(f"BLOCKER snippet not allowed ({'; '.join(p['snippet']['directives'])}): {u} is excluded from snippets, AI Overviews and AI Mode")
        if (p.get("snippet") or {}).get("data_nosnippet_count"):
            group_flag("data-nosnippet elements present (hidden from snippets; check they are not key content)", u)
        if stub:
            stub_skipped = True
        elif not p.get("canonical"):
            group_flag("No canonical", u)
        if not stub and not p.get("title"):
            group_flag("No <title>", u)
        if not stub and not p.get("description"):
            group_flag("No meta description", u)
        if not stub and p.get("h1_count") == 0:
            group_flag("No H1 (info only: Google does not require one, but the page topic should be clear)", u)
        if p.get("jsonld", {}).get("errors"):
            flags.append(f"JSON-LD parse error on {u}: {p['jsonld']['errors']}")
        if not stub and p.get("jsonld", {}).get("blocks", 0) == 0:
            group_flag("No JSON-LD", u)
        if p.get("images", {}).get("missing_alt"):
            group_flag(f"{p['images']['missing_alt']} image(s) without alt attribute", u)
        if p.get("broken_anchors"):
            flags.append(f"In-page anchors point to missing IDs on {u}: {p.get('broken_anchors')[:10]}")
        if not stub and p.get("links", {}).get("outgoing_links_count", 0) == 0:
            if ((p.get("link_quality") or {}).get("fragment_only") or {}).get("count"):
                group_flag("Page without outgoing links (only in-page #fragment links; normal for a one-page site)", u)
            else:
                group_flag("Page without outgoing links", u)
        if p.get("js_shell_suspected") and not stub:
            flags.append(f"Content may depend on JavaScript (little text/headings/links in raw HTML): {u}")
        if p.get("status") == 200:
            rt_ = p["redirect_types"]
            if rt_["temporary"]:
                flags.append(f"Temporary redirect (302/303/307) on {u} -> {p.get('final_url')}: use 301/308 if the move is permanent")
            if p.get("meta_refresh") or p.get("js_redirect_suspected"):
                if p.get("meta_refresh") and evidence.get("effective_home") and same_url(u, evidence["effective_home"]["root_url"]):
                    mr = p["meta_refresh"]
                    flags.append(f"root uses meta refresh instead of a server 301/308 redirect ({u} -> {mr.get('target')}, delay {mr.get('delay')}s): Google treats an instant meta refresh as a permanent redirect, but a server redirect is preferred")
                else:
                    flags.append(f"Redirect via meta refresh or JavaScript on {u}: prefer a server-side 301/308")
            sz = p["size"]
            if sz and (sz["over_2mb"] or sz["past_limit"]):
                flags.append(f"Page over Googlebot's 2 MB limit (headers included): {u} is {sz['total_bytes']} bytes; past the cut: {sz['past_limit'] or 'main content'}")
            rd = p["robots_directives"]
            if rd["conflicts"]:
                flags.append(f"Conflicting robots directives on {u}: {rd['conflicts']}")
            if rd["unavailable_after_expired"]:
                flags.append(f"unavailable_after already expired on {u} ({rd['unavailable_after']}): the page is being dropped from results")
            extra_dir = [t for t in rd["restrictive"] if t in ("noimageindex", "notranslate", "noarchive", "nocache", "nofollow")]
            if extra_dir:
                group_flag(f"Info: restrictive robots directives {extra_dir} (check they are intentional)", u)
            lq = p["link_quality"]
            if lq["nohref_count"] or lq["javascript_count"] or lq["hash_only_count"]:
                group_flag("Non-crawlable links (<a> without href, javascript:, bare #)", u)
            if lq["js_bound_href"]["count"]:
                group_flag("Links whose URL exists only in a JS binding (:href, x-bind:href, ng-href…; no href in raw HTML)", u)
            if lq["empty_anchor_count"] or lq["generic_anchor_count"] or lq["img_link_without_alt"]:
                group_flag("Empty, generic or alt-less image anchors", u)
            if p["noindex_canonical_other"]:
                flags.append(f"noindex page whose canonical points elsewhere (mixed signals): {u} -> {p.get('canonical')}")
            sd = p["structured_data"]
            for item in sd["items"]:
                need = item["missing_required"] + item["missing_one_of"]
                if need:
                    group_flag(f"Structured data {item['type']} missing required: {need}", u)
                elif item["missing_recommended"]:
                    group_flag(f"Info: structured data {item['type']} lacks recommended properties {item['missing_recommended']}", u)
            if sd["self_serving_review"]:
                flags.append(f"Self-serving review/rating markup on an Organization/LocalBusiness: {u} (not eligible for review rich results)")
            if p["dates"]["issues"]:
                flags.append(f"Date inconsistency on {u}: {p['dates']['issues']}")
            if p.get("retry_after"):
                flags.append(f"Retry-After header on {u}: {p['retry_after']}")
    for key, urls in grouped.items():
        flags.append(f"{key}: {len(urls)} page(s) {urls[:5]}{' …' if len(urls) > 5 else ''}")
    if stub_skipped:
        eh = evidence["effective_home"]
        flags.append(f"Info: root is a meta-refresh stub to {eh['url']}; page checks (title, description, canonical, H1, JSON-LD, "
                     f"links, JS dependence) use the effective home, not the stub {eh['root_url']}")
    for group in evidence["duplicates"]["content"]:
        flags.append(f"Identical visible content on {len(group)} URLs: {group[:8]}")
    for group in evidence["duplicates"]["titles"]:
        flags.append(f"Duplicate title on {len(group)} URLs: {group[:8]}")
    for group in evidence["duplicates"]["descriptions"]:
        flags.append(f"Duplicate meta description on {len(group)} URLs: {group[:8]}")
    if broken_links:
        flags.append(f"Broken internal links in sample: {[b['url'] for b in broken_links][:8]}")
    nlc = evidence["nav_link_check"]
    nav_new = [b for b in nlc["broken"] if b["url"] not in {x["url"] for x in broken_links}]
    if nav_new:
        flags.append(f"Broken navigation links on home ({len(nlc['broken'])} of {nlc['checked']} checked outside the sample): "
                     f"{[(b['url'], b['status']) for b in nav_new][:6]}")
    same_date = evidence["dates"]["identical_across_pages"]
    if same_date:
        flags.append(f"Info: all {same_date['pages']} sampled pages share {same_date['source']} {same_date['value']} (likely a build-time stamp, not a real edit date)")
    if evidence["sitemap"].get("duplicate_urls"):
        flags.append(f"Duplicate URLs in sitemap: {evidence['sitemap']['duplicate_urls'][:5]}")
    rt = evidence["root_response_ms"]
    if rt.get("median") and rt["median"] > 1500:
        flags.append(f"Slow HTML response: median {rt['median']} ms over {len(rt['samples'])} requests to {rt['url']}")
    if not evidence["sitemap"]["discovered_via"]:
        flags.append(f"No valid sitemap found (robots.txt Sitemap: lines, then {[x['url'] for x in evidence['sitemap']['probes']][:5]}): /sitemap.xml returned {root_probe['status']}")
    elif evidence["sitemap"]["discovered_via"].startswith("probe:") and not evidence["sitemap"]["declared_in_robots"]:
        flags.append(f"Info: sitemap found at {evidence['sitemap']['discovered_via'][6:]} but not declared in robots.txt (add a Sitemap: line; not a failure)")
    if endpoints["robots.txt"]["status"] != 200:
        flags.append(f"/robots.txt returned {endpoints['robots.txt']['status']}")
    summary = evidence["ai_bots_summary"]
    flags.extend(bot_block_flags(ai_matrix))
    if summary["content_differs_from_browser"]:
        flags.append(f"AI bots get different HTML than the browser (check for cloaking/WAF pages): {summary['content_differs_from_browser']}")
    if summary["training_blocked"]:
        flags.append(f"Info: training bots blocked {summary['training_blocked']} (business decision; does not affect search)")
    if evidence["sitemap"].get("all_same_lastmod"):
        flags.append("All sitemap URLs share the same lastmod")
    if pages and not root_page.get("html_lang"):
        flags.append("<html> without lang attribute on home")
    if not any(p.get("analytics_detected") for p in pages):
        flags.append("Info: no analytics script in HTML (may exist server-side; score as not verifiable)")
    if not any(p.get("verification_meta") for p in pages):
        flags.append("Info: no GSC/Bing verification meta in HTML (DNS verification is invisible; score as not verifiable)")
    if endpoints["llms.txt"]["status"] != 200:
        flags.append(f"Info: /llms.txt returned {endpoints['llms.txt']['status']} (weight 0; not a defect)")
    # --- v3 flags (same style: BLOCKER only for status-200 pages, otherwise plain or Info) ---
    s404 = evidence["soft404"]
    if s404["soft_404"]:
        flags.append(f"Soft 404: forged URL {s404['url']} answered {s404['status']} (expected 404/410); title {s404['title']!r}")
    elif s404["status"] not in (404, 410):
        flags.append(f"Forged URL answered {s404['status']} (expected 404/410): {s404['url']}")
    alt_h = evidence["alternative_host"]
    if alt_h.get("checked") and alt_h.get("status"):
        if alt_h["served_directly"]:
            flags.append(f"Alternative host {alt_h['url']} serves content (200) instead of redirecting: two hosts compete as duplicates")
        elif alt_h["hops"] and not alt_h["permanent"]:
            flags.append(f"Alternative host {alt_h['url']} redirects with {alt_h['statuses']} (301/308 expected)")
        elif alt_h["hops"] and not alt_h["converges"]:
            flags.append(f"Alternative host {alt_h['url']} redirects to a different host ({alt_h['final_url']})")
    hp = evidence["http_plain"]
    if hp.get("target_is_https") and hp.get("status"):
        if not hp["ends_https"]:
            flags.append(f"HTTP does not redirect to HTTPS: {http_url} ends at {hp.get('final_url')}")
        elif not hp["permanent"]:
            flags.append(f"HTTP to HTTPS redirect is not permanent: statuses {hp['statuses']}")
    tv = evidence["url_variants"].get("trailing_slash", {})
    if tv.get("behaviour") == "serves_directly":
        flags.append(f"Info: trailing-slash variant {tv['variant']} serves the page too (duplicate unless canonical consolidates it)")
    rb = evidence["robots"]
    if rb["status_semantics"] == "allow_all":
        flags.append(f"Info: robots.txt answered {rb['status']} (4xx means no restrictions; not a failure)")
    elif rb["status_semantics"] == "full_disallow":
        flags.append(f"robots.txt answered {rb['status'] or 'a network error'}: treated as a full disallow until it recovers (all bots counted as blocked)")
    if rb["over_500kib"]:
        flags.append(f"robots.txt is {rb['bytes']} bytes, over Google's 500 KiB limit: rules after the cut are ignored")
    if rb["bom"]:
        flags.append("robots.txt starts with a BOM (spec asks UTF-8 without BOM)")
    if not rb["utf8_valid"] and rb["status_semantics"] == "parsed":
        flags.append("robots.txt is not valid UTF-8")
    if rb["redirect_hops"]:
        flags.append(f"robots.txt redirects ({rb['redirect_hops']} hops); host-root redirects other than www/apex can break it")
    if rb["noindex_lines"]:
        flags.append(f"robots.txt has Noindex: lines {rb['noindex_lines'][:3]} (unsupported by Google since 2019; use meta noindex)")
    if rb["bingbot_group"]["present"] and rb["bingbot_group"]["missing_wildcard_rules"]:
        flags.append(f"Info: robots.txt Bingbot group omits the default rules {rb['bingbot_group']['missing_wildcard_rules']} (a named group replaces the * group)")
    for hit in rb["noindex_and_disallowed"]:
        flags.append(f"BLOCKER noindex cannot be seen: {hit['url']} is noindex but disallowed in robots.txt for Googlebot (rule {hit['matched_path']})")
    if rb["blocked_resources"]:
        pairs = sorted({(b["bot"], b["resource"]) for b in rb["blocked_resources"]})[:5]
        flags.append(f"Rendering resources blocked by robots.txt ({len(rb['blocked_resources'])}): {pairs}")
    mob = evidence["mobile"]
    if mob["status"] == 200 and mob["mobile"]["noindex"] and not mob["desktop"]["noindex"]:
        flags.append("BLOCKER mobile noindex: the home returns noindex to a mobile User-Agent but is indexable on desktop")
    if mob["differences"]:
        flags.append(f"Info: home differs between mobile and desktop UA in {mob['differences']}")
    if not mob["desktop"].get("viewport"):
        flags.append("Info: home has no viewport meta")
    fv = evidence["favicon"]
    if not fv["declared"]:
        flags.append(f"No <link rel=icon> on home (fallback /favicon.ico answered {fv.get('fallback_status')})")
    elif fv.get("status") != 200:
        flags.append(f"Favicon not fetchable: {fv['url']} answered {fv.get('status')}")
    elif not fv.get("same_host") or not fv.get("min_8x8") or not fv.get("square"):
        flags.append(f"Info: favicon {fv['url']} same_host={fv.get('same_host')} size={fv.get('width')}x{fv.get('height')} (square, >=8x8, same host expected)")
    for im in evidence["images_checked"]:
        if im["status"] != 200:
            flags.append(f"Image not fetchable: {im['url']} answered {im['status']} (declared in {im['declared_in']})")
    for a_ in evidence["resources"]["assets"]:
        if a_["over_2mb"]:
            flags.append(f"JS/CSS over Googlebot's 2 MB limit: {a_['url']} ({a_['bytes']} bytes)")
        if a_["robots_blocked_googlebot"]:
            flags.append(f"JS/CSS blocked for Googlebot by robots.txt: {a_['url']}")
    for f_ in evidence["resources"]["files"]:
        if not f_["content_type_ok"] and f_["status"] == 200:
            flags.append(f"Linked file served with wrong Content-Type: {f_['url']} is {f_['content_type']!r}")
    hc = evidence["hreflang_check"]
    for h in hc["pages"]:
        if h["invalid_codes"]:
            flags.append(f"hreflang invalid code(s) {h['invalid_codes']} on {h['url']}")
        if not h["self_ref"]:
            flags.append(f"hreflang without self-reference on {h['url']}")
        if h["reciprocal_missing"]:
            flags.append(f"hreflang reciprocity broken on {h['url']}: {[(m['to'], m['reason']) for m in h['reciprocal_missing']][:4]}")
        if h["duplicate_codes"]:
            flags.append(f"hreflang duplicate code(s) {h['duplicate_codes']} on {h['url']}")
    if hc["pages"] and not hc["x_default_anywhere"]:
        flags.append("Info: hreflang set has no x-default (optional)")
    if hc["mixed_methods"]:
        flags.append("Info: hreflang declared both in HTML and in the sitemap (allowed by Google if both agree; check they match)")
    if evidence["language_probe"].get("redirected"):
        flags.append(f"Automatic redirect by Accept-Language: home with Accept-Language en goes to {evidence['language_probe']['final_url']} (crawlers send no language)")
    for c_ in evidence["canonical_checks"]:
        bad = []
        if c_["status"] != 200:
            bad.append(f"status {c_['status']}")
        if c_["redirected"]:
            bad.append("redirects")
        if c_["target_noindex"] and not c_["self_ref"]:
            bad.append("noindex")
        if not c_["absolute"]:
            bad.append("not absolute")
        if c_["has_fragment"]:
            bad.append("has fragment")
        if c_["in_head"] is False:
            bad.append("outside <head>")
        if c_["points_to_other_language"]:
            bad.append("points to another language version")
        if bad:
            flags.append(f"Canonical target problem on {c_['page']} -> {c_['canonical']}: {', '.join(bad)}")
    sm_i = evidence["sitemap"]["sample_issues"]
    for key, label in (("non_200", "non-200"), ("noindex", "noindex"), ("redirected", "redirecting"), ("non_canonical", "non-canonical")):
        if sm_i[key]:
            flags.append(f"Sitemap lists {label} URLs ({len(sm_i[key])} in sample): {sm_i[key][:4]}")
    if evidence["sitemap"]["lastmod_invalid"]:
        flags.append(f"Sitemap lastmod not in W3C format: {evidence['sitemap']['lastmod_invalid'][:3]}")
    if evidence["sitemap"]["hygiene"]["issues_total"]:
        flags.append(f"Info: URL hygiene issues in sitemap {evidence['sitemap']['hygiene']['by_issue']}")
    sc = evidence["sitemap"]["checks"]
    if evidence["sitemap"]["status"] == 200 and (sc["relative_urls"] or sc["other_host_urls"] or sc["over_50k_urls"] or sc["over_50mb"]):
        flags.append(f"Sitemap structure problem: {sc}")
    mq = evidence["meta_quality"]
    if mq["descriptions"]["boilerplate"]:
        flags.append(f"Info: boilerplate meta descriptions (same first 40 chars): {[(len(g['urls']), g['prefix']) for g in mq['descriptions']['boilerplate']][:3]}")
    if mq["titles"]["generic"]:
        flags.append(f"Generic <title> on {mq['titles']['generic'][:5]}")
    if evidence["orphans"]["possible_orphans"]:
        flags.append(f"Info: {len(evidence['orphans']['possible_orphans'])} sitemap URL(s) in the sample receive no link from other sampled pages (hint only)")
    for b_ in evidence["bot_page_checks"]:
        if b_["status"] in (401, 403, 429) and b_["browser_status"] == 200:
            flags.append(f"Googlebot UA gets {b_['status']} on {b_['url']} while a browser gets 200 (WAF/bot protection?)")
    if evidence["headless"] == "unavailable":
        flags.append(f"Info: headless render unavailable ({evidence.get('headless_reason')}); JS dependence judged from raw HTML only")
    else:
        for row in evidence["headless"]["pages"]:
            if row.get("raw_noindex") is not None and row["noindex"] != row["raw_noindex"]:
                flags.append(f"BLOCKER JS changes noindex: {row['url']} raw={row['raw_noindex']} rendered={row['noindex']}")
            if row.get("raw_canonical") and row.get("canonical") and not same_url(row["raw_canonical"], row["canonical"]):
                flags.append(f"JS changes canonical on {row['url']}: {row['raw_canonical']} -> {row['canonical']}")
    if isinstance(evidence["crux"], str):
        flags.append(f"Info: CrUX field data {evidence['crux']}; Core Web Vitals not scored")
    evidence["flags"] = flags

    # metadata summary
    root_title = root_page.get("title") if pages else ""
    evidence["site_overview"] = {
        "root_final_url": final_root,
        "title": root_title,
        "description": root_page.get("description") if pages else "",
        "html_lang": root_page.get("html_lang") if pages else "",
        "h1": root_page.get("headings", {}).get("h1") if pages else [],
        "primary_entity_names": root_page.get("jsonld", {}).get("entity_names") if pages else [],
    }

    for q in pages:
        q.pop("_internal_urls", None)
    (out_dir / "evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")

    # evidence.md — the agent reads this whole file, so it is compact: aggregated tables, "OK:" lines for
    # all-clear areas, bulky detail (probes, per-image rows, full bot policy) only in evidence.json.
    md = build_evidence_md(evidence, ai_matrix, raw, host, final_root)
    (out_dir / "evidence.md").write_text(md, encoding="utf-8")

    print(f"Evidence saved to: {out_dir}")
    print(f"- {out_dir / 'evidence.json'}")
    print(f"- {out_dir / 'evidence.md'}")
    print(f"- Pages sampled: {len(pages)}/{evidence['sitemap']['url_count']} in sitemap")
    print(f"- Cost: {evidence['cost']['http_requests']} HTTP requests ({evidence['cost']['probes']} probes), {evidence['cost']['headless_renders']} headless renders")
    print(f"- Flags: {len(flags)}")
    for f in flags[:20]:
        print(f"  - {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
