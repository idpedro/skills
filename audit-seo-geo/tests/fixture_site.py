"""Local fixture site for collector tests. Serves a small site on 127.0.0.1 with
known defects so collect.py output can be asserted without touching the network.

Known facts (tests rely on these):
- robots.txt blocks GPTBot (training) and PerplexityBot (search) at /.
- Any request whose User-Agent contains "Claude-SearchBot" gets 403 (WAF-style block).
- /blog/post-1 has <meta name="robots" content="max-snippet:0">  -> snippet blocked.
- /pricing sends header X-Robots-Tag: nosnippet                  -> snippet blocked.
- /docs/start has one data-nosnippet element                       -> partial, not blocked.
- /en has hreflang en but <html lang="pt-BR">                      -> lang mismatch.
- /tools/a .. /tools/k share the same <title>                      -> duplicate titles.
- /tools/l is a near-empty shell                                   -> js shell suspected.
- /tools/b canonical points to /tools/a                            -> canonical mismatch.
- /llms.txt is 404. Unknown paths return 404 with <meta name="robots" content="noindex">.
- Every page links "vs Matomo" / "Umami alternative" in the nav (text, not trackers);
  only /docs/start loads an analytics script (Plausible).
v3 additions (all reachable only through --urls, so the sitemap stays at 19 URLs):
- robots.txt also has "Disallow: /private/", a Bingbot group (without the /private/ rule),
  a "Noindex:" line and a Content-Signal line. /private/hidden is a 200 noindex page (blocked by robots).
- Home: JSON-LD WebSite + Organization, <link rel=icon> (/favicon.png 32x32), og:image (/img/og.png 1200x630),
  an <img> without alt. With a "Mobile" User-Agent the home loses text, links, JSON-LD and gets noindex.
- /blog/post-1: BlogPosting missing author/dateModified-after-published, visible date != datePublished,
  dateModified before datePublished, no timezone, Last-Modified header, og:image 404, meta author.
- /pricing: Product with only a name, AggregateRating without ratingCount.
- /qa/text: hidden text and a hidden link, repeated term, short paragraphs, rel=next, geo meta. Home has an ETag (304 on If-None-Match);
  /pricing has an image entry in the sitemap.
- /qa/*: links (non-crawlable, generic anchors, rel counts), resources (blocked/huge/404 assets, PDFs),
  hreflang-bad, canon-redirect / canon-404 / canon-to-noindex, noindex-canon, jsonld-bad, boiler-1..3, directives.
- /old-url 301 -> /pricing; /moved-temp 302 -> /pricing; /big-page > 2 MB with canonical and JSON-LD after the cut.
- FixtureSite(**cfg): soft404, robots (200|404|500|big), favicon, lang_redirect, alt_status.
- /qa/spa (only via --urls): in-page #fragment links (with matching ids), 5 anchors whose URL lives only in a
  JS binding (:href, x-bind:href, v-bind:href, [href], ng-href) and one plain <a> without href.
- FixtureSite(big_nav=True): every HTML page's <nav> also links 160 /a-nav/NNN paths (404) and every /tools/* page,
  so the nav is longer than the per-page link cap and the nav-link check hits its 30-link cap.
- FixtureSite(build_stamp="2026-12-01T00:00:00Z"): every HTML page gets article:modified_time = the stamp and
  JSON-LD dateModified is rewritten to it (a build-time date shared by all pages).
- FixtureSite(sitemap_alt=True, sitemap_extra=["/old-url"]): extra paths appended to /sitemap-0.xml.
- FixtureSite(slash_link=True): every HTML page's <main> also links "/qa/slash/#top"; /qa/slash/ is 200 and
  /qa/slash (no slash) 308-redirects to it, so a checker that strips the slash sees a false redirect.
- FixtureSite(long_jsonld=True): the home Organization node gets a long description, an absolute url equal to the
  bare origin (no trailing slash) and a sameAs list of long absolute URLs.
- Host "localhost" answers with a redirect to 127.0.0.1 (alt-host probe).
- Sitemap lists 12 /tools/* URLs, then /jobs/* and /legal/terms (low-value), then /blog/post-1, /pricing, /docs/start, /en.
"""
from __future__ import annotations

import json
import re
import struct
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOOLS = [f"/tools/{c}" for c in "abcdefghijkl"]
JOBS = ["/jobs/engineer", "/jobs/support", "/legal/terms"]
OTHER = ["/blog/post-1", "/pricing", "/docs/start", "/en"]

LOREM = (
    "Acme Analytics is a privacy-first web analytics tool used by 12,000 sites since 2019. "
    "It costs 9 dollars per month for 10,000 pageviews and stores data in the EU. "
) * 8


def page(base: str, path: str, *, title: str, h1: str, lang: str = "en", head_extra: str = "",
         body_extra: str = "", canonical: str | None = None, hreflang: bool = False) -> str:
    canon = canonical or f"{base}{path}"
    alt = ""
    if hreflang:
        alt = (f'<link rel="alternate" hreflang="en" href="{base}/en">'
               f'<link rel="alternate" hreflang="pt-BR" href="{base}/">')
    links = "".join(f'<a href="{p}">{p.strip("/")}</a> ' for p in ["/", "/pricing", "/blog/post-1", "/docs/start"])
    links += '<a href="/vs-matomo">vs Matomo</a> <a href="/umami-alternative">Umami alternative</a>'

    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{title}</title><meta name=\"description\" content=\"{title} description for {path}\">"
        f'<link rel="canonical" href="{canon}">{alt}{head_extra}</head>'
        f"<body><header><nav>{links}</nav></header><main><h1>{h1}</h1><h2>Details</h2><p>{LOREM}</p>{body_extra}</main>"
        f"<footer>Acme</footer></body></html>"
    )


_PNG_CACHE: dict = {}


def png(width: int, height: int) -> bytes:
    key = (width, height)
    if key not in _PNG_CACHE:
        def chunk(tag: bytes, data: bytes) -> bytes:
            body = tag + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
        raw = (b"\x00" + b"\x00" * (width * 3)) * height
        _PNG_CACHE[key] = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    return _PNG_CACHE[key]


def ld(*nodes: dict) -> str:
    return "".join(f'<script type="application/ld+json">{json.dumps(n)}</script>' for n in nodes)


QA = ["/qa/links", "/qa/resources", "/qa/hreflang-bad", "/qa/canon-redirect", "/qa/canon-404", "/qa/canon-to-noindex",
      "/qa/noindex-canon", "/qa/jsonld-bad", "/qa/boiler-1", "/qa/boiler-2", "/qa/boiler-3", "/qa/directives",
      "/private/hidden", "/moved-temp", "/big-page", "/qa/text"]


class Handler(BaseHTTPRequestHandler):
    server_version = "fixture/1.0"

    def log_message(self, *args):  # silence
        pass

    def _send(self, status: int, body, ctype: str = "text/html; charset=utf-8", headers: dict | None = None):
        cfg = self.server.cfg
        if isinstance(body, str) and ctype.startswith("text/html"):
            if cfg.get("big_nav"):
                extra = "".join(f'<a href="/a-nav/{i:03d}">n{i}</a>' for i in range(160))
                extra += "".join(f'<a href="{t}">{t}</a>' for t in TOOLS)
                body = body.replace("<nav>", "<nav>" + extra, 1)
            if cfg.get("slash_link"):
                body = body.replace("</main>", '<a href="/qa/slash/#top">Slash link</a></main>', 1)
            if cfg.get("build_stamp"):
                stamp = cfg["build_stamp"]
                body = re.sub(r'"dateModified": "[^"]*"', f'"dateModified": "{stamp}"', body)
                body = body.replace("</head>", f'<meta property="article:modified_time" content="{stamp}"></head>', 1)
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _redirect(self, status: int, location: str):
        self.send_response(status)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        cfg = self.server.cfg
        host_hdr = self.headers.get("Host") or ""
        base = f"http://{host_hdr}"
        ua = self.headers.get("User-Agent", "")
        mobile = "Mobile" in ua
        path = self.path.split("?")[0]
        if host_hdr.startswith("localhost"):
            return self._redirect(cfg.get("alt_status", 301), f"http://127.0.0.1:{self.server.server_address[1]}{self.path}")
        if "Claude-SearchBot" in ua:
            return self._send(403, "<html><body>Forbidden</body></html>")
        if path == "/robots.txt":
            mode = cfg.get("robots", 200)
            if mode == 404:
                return self._send(404, "not found", "text/plain")
            if mode == 500:
                return self._send(500, "boom", "text/plain")
            body = (
                "User-agent: *\nAllow: /\nDisallow: /private/\nContent-Signal: search=yes, ai-train=no\n\n"
                "User-agent: GPTBot\nDisallow: /\n\n"
                "User-agent: PerplexityBot\nCrawl-delay: 5\nDisallow: /\n\n"
                "User-agent: Bingbot\nDisallow: /bing-only/\n\n"
                "Noindex: /old-secret\n"
                + ("" if cfg.get("sitemap_alt") else f"Sitemap: {base}/sitemap.xml\n")
            )
            if mode == "big":
                body += "# " + "x" * 520_000 + "\n"
            return self._send(200, body, "text/plain; charset=utf-8")
        if cfg.get("sitemap_alt") and path == "/sitemap-index.xml":
            return self._send(200, ('<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                    f'<sitemap><loc>{base}/sitemap-0.xml</loc></sitemap></sitemapindex>'), "application/xml")
        if cfg.get("sitemap_alt") and path == "/sitemap-0.xml":
            locs = "".join(f"<url><loc>{base}{p}</loc></url>" for p in ["/", "/pricing", "/blog/post-1", "/docs/start", "/jobs/engineer"]
                           + list(cfg.get("sitemap_extra") or []))
            return self._send(200, ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                    f'{locs}</urlset>'), "application/xml")
        if path == "/sitemap.xml" and not cfg.get("sitemap_alt"):
            locs = "".join(f"<url><loc>{base}{p}</loc><lastmod>2026-12-0{i % 9 + 1}</lastmod>"
                           + (f"<image:image><image:loc>{base}/img/hero.png</image:loc></image:image>" if p == "/pricing" else "")
                           + "</url>" for i, p in enumerate(TOOLS + JOBS + OTHER))
            body = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                    f'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">{locs}</urlset>')
            return self._send(200, body, "application/xml")
        if path == "/favicon.png" and cfg.get("favicon", True):
            return self._send(200, png(32, 32), "image/png")
        if path == "/img/og.png":
            return self._send(200, png(1200, 630), "image/png")
        if path == "/img/hero.png":
            return self._send(200, png(800, 600), "image/png")
        if path == "/static/site.css":
            return self._send(200, "body{margin:0}", "text/css")
        if path in ("/static/app.js", "/private/app.js"):
            return self._send(200, "console.log(1)", "application/javascript")
        if path == "/static/big.js":
            return self._send(200, "a" * 2_200_000, "application/javascript")
        if path == "/files/guide.pdf":
            return self._send(200, b"%PDF-1.4 fake", "application/pdf")
        if path == "/files/bad.pdf":
            return self._send(200, b"%PDF-1.4 fake", "text/html")
        if path == "/old-url":
            return self._redirect(301, f"{base}/pricing")
        if path == "/moved-temp":
            return self._redirect(302, f"{base}/pricing")
        if path == "/" and cfg.get("root_refresh"):
            return self._send(200, '<!doctype html><meta http-equiv="refresh" content="0;url=/docs/start">')
        if path == "/qa/slash":
            return self._redirect(308, f"{base}/qa/slash/")
        if path == "/qa/slash/":
            return self._send(200, page(base, path, title="QA slash", h1="QA slash"))
        if path == "/qa/spa":
            body = ('<a href="#about">About</a> <a href="#work">Work</a> <a href="#">Top</a> '
                    '<a :href="item.url">Vue short</a> <a x-bind:href="link">Alpine</a> <a v-bind:href="p.url">Vue long</a> '
                    '<a [href]="u">Angular</a> <a ng-href="{{u}}">AngularJS</a> <a>plain no href</a>'
                    '<section id="about">About us</section><section id="work">Work</section>')
            return self._send(200, page(base, path, title="QA spa", h1="QA spa", body_extra=body))
        if path == "/qa/anchors":
            body = ('<a href="/a1"><svg viewBox="0 0 1 1"></svg></a> '
                    '<a href="/a2" aria-label="Open menu"><svg viewBox="0 0 1 1"></svg></a> '
                    '<a href="/a3" title="Home page"><svg viewBox="0 0 1 1"></svg></a> '
                    '<a href="/a4"><img src="/img/hero.png" alt="Hero logo"></a> '
                    '<a href="/a5" aria-labelledby="lbl"><svg viewBox="0 0 1 1"></svg></a><span id="lbl">Search docs</span> '
                    '<a href="/a6"></a> <a href="/a7"><img src="/img/hero.png" alt=""></a> '
                    '<a href="/a8">read more</a> <a href="/a9">Clique aqui</a>')
            return self._send(200, page(base, path, title="QA anchors", h1="QA anchors", body_extra=body))
        if path == "/":
            if cfg.get("lang_redirect") and self.headers.get("Accept-Language", "").lower().startswith("en"):
                return self._redirect(302, f"{base}/en")
            if mobile:
                return self._send(200, (
                    '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Acme Analytics mobile</title>'
                    '<meta name="description" content="Short mobile description"><meta name="robots" content="noindex">'
                    f'<link rel="canonical" href="{base}/"></head><body><main><h1>Acme</h1><p>Short mobile text.</p></main></body></html>'))
            head = (
                '<link rel="icon" href="/favicon.png" sizes="32x32" type="image/png">' if cfg.get("favicon", True) else ""
            ) + f'<meta property="og:title" content="Acme Analytics home"><meta property="og:site_name" content="Acme">' \
                f'<meta property="og:image" content="{base}/img/og.png">' + ld(
                {"@context": "https://schema.org", "@type": "WebSite", "name": "Acme", "url": base + "/"},
                {"@context": "https://schema.org", "@type": "Organization", "name": "Acme", "url": base + "/"}
                if not cfg.get("long_jsonld") else
                {"@context": "https://schema.org", "@type": "Organization", "name": "Acme Analytics International Holdings",
                 "url": base, "description": "D" * 900,
                 "sameAs": [f"https://social{i}.example/acme-analytics-official-profile-page-{i}" for i in range(8)]})
            body = '<img src="/img/hero.png" alt="Hero" width="800" height="600"><img src="/img/hero.png">'
            if self.headers.get("If-None-Match") == '"home-v1"':
                return self._send(304, b"", headers={"ETag": '"home-v1"'})
            return self._send(200, page(base, "/", title="Acme Analytics home", h1="Privacy-first analytics",
                                        hreflang=True, head_extra=head, body_extra=body), headers={"ETag": '"home-v1"'})
        if path == "/en":
            return self._send(200, page(base, "/en", title="Acme Analytics English", h1="Analytics in English",
                                        lang="pt-BR", hreflang=True))
        if path == "/blog/post-1":
            head = ('<meta name="robots" content="index, follow, max-snippet:0"><meta name="author" content="Ana">'
                    f'<meta property="og:image" content="{base}/img/missing.png">'
                    + ld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": "How we measure",
                          "datePublished": "2026-11-03T10:00:00", "dateModified": "2026-10-01T10:00:00Z"}))
            body = '<p>Published <time datetime="2026-11-01">1 Nov 2026</time></p>'
            return self._send(200, page(base, path, title="How we measure", h1="How we measure", head_extra=head,
                                        body_extra=body), headers={"Last-Modified": "Mon, 02 Nov 2026 10:00:00 GMT"})
        if path == "/pricing":
            head = ld({"@context": "https://schema.org", "@type": "Product", "name": "Acme"},
                      {"@context": "https://schema.org", "@type": "AggregateRating", "ratingValue": 4.5,
                       "itemReviewed": {"@type": "Thing", "name": "Acme"}})
            return self._send(200, page(base, path, title="Pricing", h1="Pricing", head_extra=head),
                              headers={"X-Robots-Tag": "nosnippet"})
        if path == "/docs/start":
            return self._send(200, page(base, path, title="Getting started", h1="Getting started",
                                        body_extra='<div data-nosnippet>internal note</div>',
                                        head_extra='<script defer src="https://plausible.io/js/script.js"></script>'))
        if path == "/tools/l":
            return self._send(200, '<!doctype html><html lang="en"><head><title>App</title></head><body><div id="root"></div></body></html>')
        if path == "/private/hidden":
            return self._send(200, page(base, path, title="Hidden", h1="Hidden", head_extra='<meta name="robots" content="noindex">'))
        if path == "/qa/links":
            body = ('<a>no href</a> <a href="javascript:void(0)">js link</a> <a href="#">top</a> <a href="#!">bang</a> '
                    '<a href="/pricing" onclick="go()">ok-with-onclick</a> <a href="/docs/start">click here</a> '
                    '<a href="/en">read more</a> <a href="/blog/post-1"></a> <a href="/tools/a"><img src="/img/hero.png"></a> '
                    '<a href="/tools/b"><img src="/img/hero.png" alt="Calc"></a> <a href="/old-url">Old link</a> '
                    '<a href="https://example.org/a">ext plain</a> <a href="https://example.net/b" rel="nofollow">ext nofollow</a> '
                    '<a href="https://example.com/c" rel="sponsored noopener">ext sponsored</a> '
                    '<a href="https://example.com/d" rel="ugc">ext ugc</a> <a href="/privacy">Privacy policy</a>')
            return self._send(200, page(base, path, title="QA links", h1="QA links", body_extra=body))
        if path == "/qa/resources":
            head = ('<script src="/private/app.js"></script><script src="/static/app.js"></script>'
                    '<script src="/static/big.js"></script><link rel="stylesheet" href="/static/site.css">')
            body = ('<img src="/img/hero.png" alt="Hero"><img src="/img/missing.png" alt="Gone"><img srcset="/img/hero.png 1x">'
                    '<div style="background-image:url(/img/hero.png)">bg</div>'
                    '<a href="/files/guide.pdf">Guide</a> <a href="/files/bad.pdf">Bad pdf</a>'
                    '<video src="/v.mp4"></video><iframe src="https://www.youtube.com/embed/x"></iframe>')
            return self._send(200, page(base, path, title="QA resources", h1="QA resources", head_extra=head, body_extra=body))
        if path == "/qa/text":
            head = (f'<link rel="next" href="{base}/qa/text?page=2"><meta name="geo.region" content="BR-PE">'
                    '<meta name="ICBM" content="-8.2, -35.9">')
            body = ('<div style="display:none">cheap pills <a href="https://spam.example/pills">buy pills</a></div>'
                    '<p style="position:absolute;left:-9999px">hidden pills pills</p>'
                    '<p>Pills pills pills. Buy pills.</p><p>Short one.</p><p>Another short.</p>'
                    '<p>pills pills pills pills pills pills pills pills pills pills pills pills</p>')
            return self._send(200, page(base, path, title="QA text", h1="QA text", head_extra=head, body_extra=body))
        if path == "/qa/hreflang-bad":
            head = (f'<link rel="alternate" hreflang="en-UK" href="{base}/en"><link rel="alternate" hreflang="pt_BR" href="{base}/">'
                    f'<link rel="alternate" hreflang="xx" href="{base}/nowhere-hreflang">')
            return self._send(200, page(base, path, title="QA hreflang", h1="QA hreflang", head_extra=head))
        if path == "/qa/canon-redirect":
            return self._send(200, page(base, path, title="QA canon redirect", h1="x", canonical=f"{base}/old-url"))
        if path == "/qa/canon-404":
            return self._send(200, page(base, path, title="QA canon 404", h1="x", canonical=f"{base}/gone-page"))
        if path == "/qa/canon-to-noindex":
            return self._send(200, page(base, path, title="QA canon noindex", h1="x", canonical=f"{base}/private/hidden"))
        if path == "/qa/noindex-canon":
            return self._send(200, page(base, path, title="QA noindex canon", h1="x", canonical=f"{base}/pricing",
                                        head_extra='<meta name="robots" content="noindex">'))
        if path == "/qa/jsonld-bad":
            head = ('<script type="application/ld+json">{"@type": "Product", broken</script>' + ld(
                {"@context": "https://schema.org", "@type": "LocalBusiness", "name": "Corner Shop",
                 "aggregateRating": {"@type": "AggregateRating", "ratingValue": 5, "ratingCount": 3}}))
            return self._send(200, page(base, path, title="QA jsonld", h1="x", head_extra=head))
        if path.startswith("/qa/boiler-"):
            n = path[-1]
            head = ('<meta name="description" content="Acme Analytics is the best privacy-first analytics tool for everyone. '
                    f'Variant {n}.">')
            html = page(base, path, title=f"Topic {n} | Acme Analytics", h1=f"Topic {n}", head_extra=head)
            html = html.replace(f'<meta name="description" content="Topic {n} | Acme Analytics description for {path}">', "")
            return self._send(200, html)
        if path == "/qa/directives":
            head = ('<meta name="robots" content="noimageindex, notranslate, max-snippet:50, unavailable_after: 01 Jan 2020 00:00:00 GMT">'
                    '<meta name="googlebot" content="max-snippet:10"><meta name="bingbot" content="noarchive">')
            return self._send(200, page(base, path, title="QA directives", h1="x", head_extra=head),
                              headers={"X-Robots-Tag": "bingbot: ai-training, noarchive"})
        if path == "/big-page":
            html = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Big page</title><!--'
                    + "x" * 2_100_000 + '--><link rel="canonical" href="' + base + '/big-page"><meta name="robots" content="index">'
                    + ld({"@context": "https://schema.org", "@type": "WebSite", "name": "Big", "url": base}) + '</head><body><h1>Big</h1></body></html>')
            return self._send(200, html)
        if path in JOBS:
            return self._send(200, page(base, path, title=f"Job {path}", h1="We are hiring"))
        if path in TOOLS:
            canonical = f"{base}/tools/a" if path == "/tools/b" else None
            return self._send(200, page(base, path, title="Free calculator", h1=f"Calculator {path[-1]}", canonical=canonical))
        if cfg.get("soft404"):
            return self._send(200, page(base, path, title="Page not found", h1="Page not found"))
        return self._send(404, '<html><head><meta name="robots" content="noindex"></head><body>Not found</body></html>')


class FixtureSite:
    def __init__(self, **cfg):
        self.cfg = cfg

    def __enter__(self):
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.cfg = self.cfg
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()
