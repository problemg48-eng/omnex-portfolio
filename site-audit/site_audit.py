#!/usr/bin/env python3
"""Site Audit — dependency-free SEO / performance / accessibility check for one URL.

Fetches a page with urllib (bounded redirects + timeout), parses HTML with the
standard library, measures real response time and payload size, then emits a
scored Markdown report and JSON. Useful as a lead-magnet audit for a small
business before quoting a fix.

Usage:
  python3 site_audit.py https://example.com --out report.md --json report.json
  python3 site_audit.py https://example.com --timeout 20 --max-bytes 2000000
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass, field, asdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

USER_AGENT = "SiteAudit/1.0 (+small-business seo check; no crawl)"


# ---------- HTML parsing ----------

@dataclass
class PageInfo:
    title: str = ""
    meta_description: str = ""
    viewport: str = ""
    lang: str = ""
    canonical: str = ""
    h1: list[str] = field(default_factory=list)
    h2_count: int = 0
    images_total: int = 0
    images_missing_alt: int = 0
    links_internal: int = 0
    links_external: int = 0
    links_empty_text: int = 0
    forms: int = 0
    inputs_total: int = 0
    inputs_without_label: int = 0
    jsonld_count: int = 0
    og_title: bool = False
    og_image: bool = False
    scripts: int = 0
    inline_styles: int = 0
    iframes: int = 0
    has_noscript_fallback: bool = False


class PageParser(HTMLParser):
    def __init__(self, base_netloc: str = ""):
        super().__init__(convert_charrefs=True)
        self.base_netloc = base_netloc
        self.info = PageInfo()
        self._in_title = False
        self._title_parts: list[str] = []
        self._in_h1 = False
        self._h1_parts: list[str] = []
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []
        self._in_inline_script = False
        self._script_parts: list[str] = []
        self._a_href: str | None = None
        self._a_text: list[str] = []
        self._a_aria = False
        self._label_depth = 0
        self._labels_for: set[str] = set()
        self._input_ids: list[tuple[str, bool]] = []  # (id-or-name, already_labelled_by_wrapping)

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t == "html":
            self.info.lang = a.get("lang", "")
        elif t == "title":
            self._in_title = True
        elif t == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            content = a.get("content", "")
            if name == "description" and not self.info.meta_description:
                self.info.meta_description = content.strip()
            elif name == "viewport":
                self.info.viewport = content.strip()
            elif name == "og:title":
                self.info.og_title = True
            elif name == "og:image":
                self.info.og_image = True
        elif t == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel and not self.info.canonical:
                self.info.canonical = a.get("href", "")
        elif t == "h1":
            self._in_h1 = True
            self._h1_parts = []
        elif t == "h2":
            self.info.h2_count += 1
        elif t == "img":
            self.info.images_total += 1
            alt = a.get("alt")
            if alt is None or alt.strip() == "":
                self.info.images_missing_alt += 1
        elif t == "a":
            self._a_href = a.get("href", "").strip()
            self._a_text = []
            self._a_aria = bool(a.get("aria-label") or (a.get("title") or "").strip())
        elif t == "form":
            self.info.forms += 1
        elif t == "label":
            self._label_depth += 1
            if a.get("for"):
                self._labels_for.add(a["for"])
        elif t in ("input", "select", "textarea"):
            if t == "input" and a.get("type", "").lower() in ("hidden", "submit", "button", "reset", "image"):
                return
            self.info.inputs_total += 1
            has_label = self._label_depth > 0 or bool(a.get("aria-label") or a.get("title") or a.get("placeholder"))
            self._input_ids.append((a.get("id") or "", has_label))
        elif t == "script":
            self.info.scripts += 1
            if a.get("type", "").lower() == "application/ld+json":
                self._in_jsonld = True
                self._jsonld_buf = []
            elif not a.get("src"):
                self._in_inline_script = True
                self._script_parts = []
        elif t == "style":
            self.info.inline_styles += 1
        elif t == "iframe":
            self.info.iframes += 1
        elif t == "noscript":
            self.info.has_noscript_fallback = True

    def handle_endtag(self, tag):
        t = tag.lower()
        if t == "title":
            self._in_title = False
            self.info.title = " ".join("".join(self._title_parts).split())
        elif t == "h1":
            self._in_h1 = False
            txt = " ".join("".join(self._h1_parts).split())
            if txt:
                self.info.h1.append(txt)
        elif t == "a":
            if self._a_href is not None:
                href = self._a_href
                text = "".join(self._a_text).strip()
                if href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                    if href.startswith(("http://", "https://")):
                        if urlparse(href).netloc != self.base_netloc:
                            self.info.links_external += 1
                        else:
                            self.info.links_internal += 1
                    else:
                        self.info.links_internal += 1
                    if not text and not self._a_aria:
                        self.info.links_empty_text += 1
            self._a_href = None
            self._a_text = []
        elif t == "label":
            self._label_depth = max(0, self._label_depth - 1)
        elif t == "script":
            if self._in_jsonld:
                self._in_jsonld = False
                block = "".join(self._jsonld_buf).strip()
                if block:
                    try:
                        json.loads(block)
                        self.info.jsonld_count += 1
                    except ValueError:
                        pass
            elif self._in_inline_script:
                self._in_inline_script = False
                cleaned = "".join(self._script_parts)
                self.info.inline_styles += len(re.findall(r'\.style\.\w+\s*=', cleaned))
                self.info.inline_styles += len(re.findall(r'style\s*=', cleaned))

    def handle_data(self, data):
        if self._in_title:
            self._title_parts.append(data)
        if self._in_h1:
            self._h1_parts.append(data)
        if self._a_href is not None:
            self._a_text.append(data)
        if self._in_jsonld:
            self._jsonld_buf.append(data)
        if self._in_inline_script and len(self._script_parts) < 200:
            self._script_parts.append(data)

    def finish(self) -> PageInfo:
        # Count inputs without any label / aria / placeholder association
        for ident, labelled in self._input_ids:
            if labelled:
                continue
            if ident and ident in self._labels_for:
                continue
            self.info.inputs_without_label += 1
        return self.info


# ---------- fetch ----------

@dataclass
class FetchResult:
    url: str = ""
    final_url: str = ""
    status: int = 0
    ok: bool = False
    error: str = ""
    elapsed_ms: int = 0
    bytes_raw: int = 0
    bytes_decoded: int = 0
    content_type: str = ""
    redirects: int = 0


class _BoundedRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, max_redirects: int = 5):
        super().__init__()
        self.max_redirects = max_redirects
        self.count = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.count += 1
        if self.count > self.max_redirects:
            raise urllib.error.HTTPError(newurl, 599, "too many redirects", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url: str, timeout: float = 15.0, max_bytes: int = 2_000_000) -> tuple[FetchResult, bytes]:
    res = FetchResult(url=url)
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
        res.url = url
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        res.error = "invalid URL"
        return res, b""
    opener = urllib.request.build_opener(_BoundedRedirect())
    req = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5",
        "Accept-Language": "en",
        "Accept-Encoding": "gzip, deflate",
    })
    t0 = time.monotonic()
    body = b""
    try:
        with opener.open(req, timeout=timeout) as r:
            res.status = r.status
            res.final_url = r.geturl()
            res.content_type = r.headers.get("Content-Type", "")
            raw = r.read(max_bytes + 1)[:max_bytes]
            enc = (r.headers.get("Content-Encoding") or "").lower()
            if enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except OSError:
                    pass
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except zlib.error:
                    pass
            res.bytes_decoded = len(raw)
            res.ok = 200 <= res.status < 300
            body = raw
    except urllib.error.HTTPError as e:
        res.status = e.code
        res.error = f"HTTP {e.code} {e.reason}"
        res.final_url = url
    except Exception as e:  # noqa: BLE001
        res.error = f"{type(e).__name__}: {e}"
        res.final_url = url
    res.elapsed_ms = int((time.monotonic() - t0) * 1000)
    res.bytes_raw = len(body)
    res.redirects = opener.handlers and 0 or 0
    return res, body


# ---------- checks ----------

@dataclass
class Issue:
    severity: str
    area: str
    code: str
    message: str
    fix: str
    points_lost: int = 0


def audit(res: FetchResult, info: PageInfo) -> tuple[list[Issue], int]:
    issues: list[Issue] = []
    score = 100

    def add(sev, area, code, msg, fix, pts):
        nonlocal score
        issues.append(Issue(sev, area, code, msg, fix, pts))
        score = max(0, score - pts)

    if not res.ok:
        add("high", "SEO", "fetch_failed", f"Page did not return 2xx — {res.error or res.status}.",
            "Verify the URL loads in a browser; fix DNS, TLS, or server response.", 100)
        return issues, 0

    if (res.url.lower().startswith("http://") or res.final_url.lower().startswith("http://")) \
            and urlparse(res.final_url).hostname not in ("127.0.0.1", "localhost", "::1"):
        add("high", "Security/Trust", "no_https", "Page is served over plain HTTP.",
            "Redirect all HTTP to HTTPS with a valid certificate.", 15)

    if not info.title:
        add("high", "SEO", "missing_title", "No <title> tag found.",
            "Add a 15–60 char title with service + location.", 12)
    elif len(info.title) < 15:
        add("medium", "SEO", "short_title", f"Title is only {len(info.title)} chars: “{info.title}”.",
            "Expand to 15–60 chars with brand + service + location.", 5)
    elif len(info.title) > 65:
        add("medium", "SEO", "long_title", f"Title is {len(info.title)} chars (truncates in search).",
            "Trim to ≤ 60 chars; service first, brand last.", 5)

    if not info.meta_description:
        add("high", "SEO", "missing_meta_description", "No meta description.",
            "Add a 120–155 char description with service, area and a call to action.", 10)
    elif len(info.meta_description) < 50:
        add("medium", "SEO", "short_meta_description", f"Meta description is {len(info.meta_description)} chars.",
            "Expand to 120–155 chars.", 4)
    elif len(info.meta_description) > 165:
        add("low", "SEO", "long_meta_description", f"Meta description is {len(info.meta_description)} chars.",
            "Trim to ≤ 160 chars.", 2)

    if not info.viewport:
        add("high", "Conversion", "no_viewport", "No viewport meta — desktop layout scales down on phones.",
            "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> and test at 390px.", 10)
    elif "width=device-width" not in info.viewport:
        add("medium", "Conversion", "fixed_viewport", f"Viewport meta is “{info.viewport}”.",
            "Use width=device-width, initial-scale=1.", 4)

    if not info.lang:
        add("low", "Accessibility", "no_lang", "<html> has no lang attribute.",
            "Set <html lang=\"en\"> (or the real language).", 2)

    if len(info.h1) == 0:
        add("medium", "SEO", "missing_h1", "No H1 heading.",
            "Add one H1 stating what the business does + where.", 6)
    elif len(info.h1) > 1:
        add("low", "SEO", "multiple_h1", f"{len(info.h1)} H1 tags found.",
            "Keep one H1 per page; demote the rest to H2.", 3)

    if not info.canonical:
        add("low", "SEO", "no_canonical", "No canonical link.",
            "Add <link rel=\"canonical\" href=\"https://…\"> with the preferred URL.", 2)
    elif not info.canonical.startswith("http"):
        add("low", "SEO", "relative_canonical", f"Canonical is “{info.canonical}”.",
            "Use an absolute canonical URL.", 2)

    if info.images_total and info.images_missing_alt:
        ratio = info.images_missing_alt / info.images_total
        if ratio > 0.5:
            add("medium", "Accessibility", "images_missing_alt",
                f"{info.images_missing_alt} of {info.images_total} images have no/empty alt text.",
                "Write concise alt text for meaningful images; alt=\"\" for decoration.", 4)
        else:
            add("low", "Accessibility", "images_missing_alt",
                f"{info.images_missing_alt} of {info.images_total} images have no/empty alt text.",
                "Write concise alt text for meaningful images; alt=\"\" for decoration.", 2)

    if info.links_empty_text:
        add("low", "Accessibility", "empty_link_text",
            f"{info.links_empty_text} links have no visible text and no aria-label.",
            "Add aria-label on icon-only links.", 2)

    if info.inputs_without_label:
        add("medium", "Accessibility", "unlabelled_inputs",
            f"{info.inputs_without_label} of {info.inputs_total} form fields have no label/aria/placeholder.",
            "Add a <label for> or aria-label to every form field.", 4)

    if not (info.og_title and info.og_image):
        add("low", "Conversion", "incomplete_social_preview",
            "Open Graph title/image incomplete — shared links may look bare in WhatsApp/Facebook.",
            "Add og:title, og:description and og:image (1200×630).", 3)

    if not info.jsonld_count:
        add("low", "SEO", "no_structured_data", "No valid JSON-LD structured data.",
            "Add LocalBusiness/Service schema (name, phone, area, hours).", 2)

    if res.status >= 300:
        add("medium", "SEO", "redirected", f"Page redirected ({res.status}).",
            "Link the final URL directly where possible.", 2)

    ms = res.elapsed_ms
    if ms > 4000:
        add("high", "Performance", "slow_response", f"HTML response took {ms} ms.",
            "Check hosting/TTL; add caching or a CDN; compress HTML.", 10)
    elif ms > 2000:
        add("medium", "Performance", "slow_response", f"HTML response took {ms} ms.",
            "Enable server caching/CDN; target < 1000 ms.", 5)

    kb = res.bytes_decoded / 1024
    if kb > 1500:
        add("medium", "Performance", "heavy_html", f"HTML payload is {kb:.0f} KB.",
            "Move inline assets out, trim page builders, enable gzip/brotli.", 5)
    elif kb > 500:
        add("low", "Performance", "heavy_html", f"HTML payload is {kb:.0f} KB.",
            "Enable gzip/brotli and reduce inline blocks.", 2)

    if info.scripts > 25:
        add("medium", "Performance", "many_scripts", f"{info.scripts} <script> tags found.",
            "Remove unused widgets/plugins; defer the rest.", 4)
    elif info.scripts > 12:
        add("low", "Performance", "many_scripts", f"{info.scripts} <script> tags found.",
            "Audit third-party scripts.", 2)

    if info.inline_styles > 30:
        add("low", "Performance", "inline_styles", f"{info.inline_styles} inline style attributes/blocks.",
            "Move repeated styles to a stylesheet.", 2)

    if info.iframes > 2:
        add("low", "Performance", "iframes", f"{info.iframes} iframes.",
            "Lazy-load embeds/maps; keep only essential ones.", 1)

    order = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda i: (order.get(i.severity, 9), -i.points_lost))
    return issues, score


# ---------- reporting ----------

def grade(score: int) -> str:
    return "A" if score >= 90 else "B" if score >= 80 else "C" if score >= 70 else "D" if score >= 55 else "F"


def render_markdown(res: FetchResult, info: PageInfo, issues: list[Issue], score: int) -> str:
    lines = [
        f"# Site audit — {res.final_url}",
        "",
        f"**Score: {score}/100 ({grade(score)})** · fetched in {res.elapsed_ms} ms · HTML {res.bytes_decoded / 1024:.1f} KB · status {res.status}",
        "",
        "## Page snapshot",
        "",
        f"- Title: {('“' + info.title + '”') if info.title else '—'} ({len(info.title)} chars)",
        f"- Meta description: {('“' + info.meta_description + '”') if info.meta_description else '—'} ({len(info.meta_description)} chars)",
        f"- H1: {info.h1 if info.h1 else '—'} · H2 count: {info.h2_count}",
        f"- Images: {info.images_total} ({info.images_missing_alt} missing alt) · links internal/external: {info.links_internal}/{info.links_external}",
        f"- Scripts: {info.scripts} · inline style count: {info.inline_styles} · forms: {info.forms} · inputs without label: {info.inputs_without_label}/{info.inputs_total} · iframes: {info.iframes}",
        f"- Viewport: {info.viewport or '—'} · lang: {info.lang or '—'} · canonical: {info.canonical or '—'}",
        f"- JSON-LD blocks: {info.jsonld_count} · Open Graph title/image: {info.og_title}/{info.og_image}",
        "",
        "## Issues found (highest impact first)",
        "",
    ]
    if not issues:
        lines.append("No issues detected by the built-in checklist.")
    else:
        lines.append("| # | Severity | Area | Finding | Fix | Points |")
        lines.append("|---|---|---|---|---|---|")
        for i, it in enumerate(issues, 1):
            msg = it.message.replace("|", "\\|")
            fix = it.fix.replace("|", "\\|")
            lines.append(f"| {i} | {it.severity} | {it.area} | {msg} | {fix} | −{it.points_lost} |")
    lines += [
        "",
        "## Method & limits",
        "",
        "Single-page fetch with the SiteAudit user agent (no crawl, no forms submitted). Response timing is one sample from this machine; Core Web Vitals (LCP/CLS/INP) need field data from Search Console or CrUX. JavaScript-injected content is not executed — server HTML only.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Audit one URL for SEO / performance / accessibility basics (no crawl).")
    ap.add_argument("url", help="http(s) URL, or bare domain (https assumed)")
    ap.add_argument("--out", type=Path, help="Markdown report path (default: stdout)")
    ap.add_argument("--json", type=Path, dest="json_out", help="JSON report path")
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--max-bytes", type=int, default=2_000_000)
    args = ap.parse_args(argv)

    res, body = fetch(args.url, timeout=args.timeout, max_bytes=args.max_bytes)
    info = PageInfo()
    if body:
        html = body.decode("utf-8", errors="replace")
        parser = PageParser(base_netloc=urlparse(res.final_url).netloc)
        try:
            parser.feed(html)
            parser.close()
            info = parser.finish()
        except Exception as e:  # noqa: BLE001
            res.error = res.error or f"HTML parse error: {e}"
    issues, score = audit(res, info)
    md = render_markdown(res, info, issues, score)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
    else:
        print(md)
    if args.json_out:
        payload = {
            "url": res.url, "final_url": res.final_url, "status": res.status, "ok": res.ok,
            "error": res.error, "elapsed_ms": res.elapsed_ms, "bytes_decoded": res.bytes_decoded,
            "score": score, "grade": grade(score), "page": asdict(info),
            "issues": [asdict(i) for i in issues],
        }
        args.json_out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"score={score}/100 grade={grade(score)} issues={len(issues)} elapsed_ms={res.elapsed_ms} final={res.final_url}")
    return 0 if res.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
