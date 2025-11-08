"""
page_auditor.py

Deep page auditor for:
- Raw HTML vs Rendered DOM deltas
- JS-only text/links detection
- Indexability checks (meta robots, canonical, robots.txt, status codes)
- Basic HTML / a11y checks (title/meta desc, empty alt, empty anchors, big DOM)
- Performance proxies (script/style bytes, image count, total requests estimate, lazyload)

Usage:
    from page_auditor import PageAuditor
    auditor = PageAuditor(fetch_asset_head=True)  # set fetch_asset_head=False to skip external HEAD requests
    result = auditor.audit("https://example.com")
    print(result.summary())

"""

import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import asyncio
import re
import ssl
import json
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Tuple, Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
import tldextract

import aiohttp

from drivers.drivers import Drivers


def domain_of(url: str) -> str:
    parsed = tldextract.extract(url)
    if not parsed.domain:
        return urlparse(url).netloc
    return f"{parsed.domain}.{parsed.suffix}" if parsed.suffix else parsed.domain


def text_nodes_from_soup(soup: BeautifulSoup) -> List[str]:
    """Return meaningful text nodes (strip whitespace, ignore scripts/styles)"""
    texts = []
    for tag in soup.find_all(string=True):
        if tag.parent.name in ["script", "style", "noscript"]:
            continue
        txt = tag.strip()
        if txt:
            texts.append(txt)
    return texts


def anchor_nodes_from_soup(soup: BeautifulSoup) -> List[Tuple[str, str]]:
    """Return list of (href, anchor_text) for anchors"""
    result = []
    for a in soup.find_all("a"):
        href = a.get("href") or ""
        text = (a.get_text() or "").strip()
        result.append((href, text))
    return result


class PageAuditor:
    user_agent = "Mozilla/5.0 (compatible; PageAuditor/1.0; +https://example.com/bot)"
    render_timeout = 15
    fetch_asset_head = True
    concurrency = 8

    @classmethod
    def fetch_raw(
        cls, url: str, allow_redirects=True, timeout=20
    ) -> Tuple[int, str, requests.Response]:
        resp = Drivers.curl_requests(url)
        return resp.status_code, resp.text, resp

    @classmethod
    def render_with_selenium(cls, url: str) -> Tuple[str, List[Dict]]:
        try:
            driver = Drivers.seleniumbase_uc_driver()
            driver.set_page_load_timeout(cls.render_timeout)
            requests_made = []  # Selenium doesn't easily expose requests unless using CDP - skip
            driver.get(url)
            rendered = driver.page_source
            return rendered, requests_made
        except:
            return "", []
        finally:
            try:
                driver.quit()
            except:
                pass

    @classmethod
    def render(cls, url: str) -> Tuple[str, List[Dict]]:
        return cls.render_with_selenium(url)

    @classmethod
    def compare_raw_render(
        cls, raw_html: str, rendered_html: str, base_url: str
    ) -> Tuple[List[str], List[Tuple[str, str]]]:
        """
        Return:
          - js_only_texts: texts present in rendered but not in raw
          - js_only_links: links (href, text) present only in rendered
        """
        raw_soup = BeautifulSoup(raw_html, "lxml")
        rendered_soup = BeautifulSoup(rendered_html, "lxml")

        raw_texts = set(text_nodes_from_soup(raw_soup))
        rendered_texts = text_nodes_from_soup(rendered_soup)

        js_only_texts = [t for t in rendered_texts if t not in raw_texts]

        raw_links = set(
            (href or "", (text or "").strip())
            for href, text in anchor_nodes_from_soup(raw_soup)
        )
        rendered_links = anchor_nodes_from_soup(rendered_soup)
        js_only_links = [
            (href, text)
            for href, text in rendered_links
            if (href, text) not in raw_links
        ]

        # Normalize link hrefs to absolute for easier analysis
        js_only_links = [
            (urljoin(base_url, href), text) for href, text in js_only_links
        ]

        return js_only_texts, js_only_links

    @classmethod
    def indexability_checks(
        cls, raw_html: str, resp: requests.Response, url: str
    ) -> Dict[str, Any]:
        soup = BeautifulSoup(raw_html, "lxml")
        meta_robots = ""
        tag = soup.find("meta", attrs={"name": re.compile(r"robots", re.I)})
        if tag:
            meta_robots = tag.get("content", "").lower()

        canonical = ""
        link_canon = soup.find("link", rel="canonical")
        if link_canon:
            canonical = link_canon.get("href", "")

        # find robots.txt disallow for path
        robots_allowed = None
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        robots_txt = ""
        try:
            r = Drivers.curl_requests(robots_url)
            if r.status_code == 200:
                robots_txt = r.text
                path = parsed.path or "/"
                # simplistic check: look for "Disallow: /path" lines and pattern match
                disallows = []
                for line in robots_txt.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.lower().startswith("disallow:"):
                        _, pat = line.split(":", 1)
                        disallows.append(pat.strip())
                robots_allowed = not any(
                    path.startswith(p) for p in disallows if p != ""
                )
            else:
                robots_allowed = True
        except Exception:
            robots_allowed = True

        return {
            "meta_robots": meta_robots,
            "canonical": canonical,
            "status_code": resp.status_code if resp is not None else None,
            "robots_txt": robots_txt,
            "robots_allows_path": robots_allowed,
        }

    @classmethod
    def a11y_checks(cls, html: str) -> Dict[str, Any]:
        try:
            soup = BeautifulSoup(html, "lxml")
            issues = {}

            title = (
                soup.title.string.strip() if soup.title and soup.title.string else ""
            )
            if not title:
                issues["missing_title"] = True
            else:
                issues["title"] = title

            meta_desc_tag = soup.find(
                "meta", attrs={"name": re.compile(r"description", re.I)}
            )
            meta_desc = (
                meta_desc_tag.get("content", "").strip() if meta_desc_tag else ""
            )
            if not meta_desc:
                issues["missing_meta_description"] = True
            else:
                issues["meta_description"] = meta_desc

            # Images with missing/empty alt
            imgs = soup.find_all("img")
            empty_alt = []
            for img in imgs:
                if img.has_attr("alt"):
                    if (img.get("alt") or "").strip() == "":
                        empty_alt.append(img.get("src", ""))
                else:
                    empty_alt.append(img.get("src", ""))
            issues["empty_alt_count"] = len(empty_alt)
            issues["empty_alts"] = empty_alt

            # Empty anchor text
            empty_anchors = []
            for a in soup.find_all("a"):
                txt = (a.get_text() or "").strip()
                if not txt and (a.get("aria-label") or a.get("title") is None):
                    empty_anchors.append(a.get("href", ""))
            issues["empty_anchors"] = empty_anchors
            issues["empty_anchor_count"] = len(empty_anchors)

            # DOM size
            node_count = sum(1 for _ in soup.find_all(True))
            issues["dom_node_count"] = node_count
            if node_count > 3000:
                issues["dom_size_flag"] = "extreme"

            # Basic validation errors: attempt to parse with lxml parser errors if any
            # (lxml parser errors are not easy to extract from BeautifulSoup; skip heavy validation)
            return issues
        except:
            return {}

    @classmethod
    def performance_proxies(
        cls,
        raw_html: str,
        rendered_html: str,
        network_requests: List[Dict],
        base_url: str,
    ) -> Dict[str, Any]:
        soup_raw = BeautifulSoup(raw_html, "lxml")
        soup_render = BeautifulSoup(rendered_html, "lxml")

        # scripts = soup_raw.find_all("script")
        # styles = soup_raw.find_all(
        #     "link", rel=re.compile(r"stylesheet", re.I)
        # ) + soup_raw.find_all("style")
        images = soup_render.find_all(
            "img"
        )  # rendered images may include lazyloaded ones added by JS
        lazy_images = [
            img
            for img in images
            if img.get("loading") == "lazy"
            or img.get("data-src")
            or img.get("data-lazy")
        ]
        image_count = len(images)
        lazy_count = len(lazy_images)

        # Inline script/style bytes:
        inline_script_bytes = sum(
            len(s.string or "") for s in soup_raw.find_all("script") if not s.get("src")
        )
        inline_style_bytes = sum(
            len(s.string or "") for s in soup_raw.find_all("style")
        )

        # External asset URLs from raw HTML
        external_assets = []
        for s in soup_raw.find_all("script"):
            src = s.get("src")
            if src:
                external_assets.append(urljoin(base_url, src))
        for l in soup_raw.find_all("link", rel=re.compile(r"stylesheet", re.I)):
            href = l.get("href")
            if href:
                external_assets.append(urljoin(base_url, href))
        for img in soup_raw.find_all("img"):
            src = img.get("src") or img.get("data-src") or img.get("data-lazy")
            if src:
                external_assets.append(urljoin(base_url, src))

        # Unique assets
        external_assets = list(dict.fromkeys(external_assets))

        
        perf = {
            "inline_script_bytes": inline_script_bytes,
            "inline_style_bytes": inline_style_bytes,
            "external_asset_count": len(external_assets),
            # "external_known_bytes": known_asset_bytes,
            "image_count": image_count,
            "lazy_image_count": lazy_count,
            "approx_total_requests": len(network_requests)
            if network_requests
            else len(external_assets) + 1,
        }

        return perf

    @classmethod
    def audit(cls, url: str, logger) -> dict:
        # 1. Get raw HTML
        try:
            logger.info(f"Auditing raw html for {url}")
            status_code, raw_html, resp = cls.fetch_raw(url=url)

            logger.info(f"Auditing rendered html for {url}")
            rendered_html, network_requests = cls.render(url)

            logger.info(f"Comparing raw vs rendered html for {url}")
            js_only_texts, js_only_links = cls.compare_raw_render(
                raw_html, rendered_html, url
            )

            logger.info(f"Auditing indexability checks for {url}")
            indexability = cls.indexability_checks(raw_html, resp, url)

            logger.info(f"Auditing a11y checks for {url}")
            a11y = cls.a11y_checks(
                rendered_html
            )  # use rendered HTML for a11y checks (what user sees)

            # 6. Performance proxies
            logger.info(f"Auditing performance proxies for {url}")
            performance = cls.performance_proxies(
                raw_html, rendered_html, network_requests, url
            )
            
            issues_found = []
            
            try:
                
                if status_code != 200:
                    issues_found.append({'type':'status code not 200', 'description':f'status code was {status_code}'})
                
                if js_only_texts:
                    issues_found.append({'type':'js only text', 'description':f'JS only texts: {js_only_texts}'})

                if js_only_links:
                    issues_found.append({'type':'js only links', 'description':f'JS only links: {js_only_links}'})
                
                if not indexability.get('meta_robots'):
                    issues_found.append({'type':'meta robots', 'description':'no meta robots'})

                if not a11y.get('meta_description'):
                    issues_found.append({'type':'meta description', 'description':'no meta description'})

                if not indexability.get('canonical'):
                    issues_found.append({'type':'canonical', 'description':'no canonical'})

                if not a11y.get('title'):
                    issues_found.append({'type':'title', 'description':'no title'})

                if a11y.get('empty_alt_count'):
                    issues_found.append({'type':'empty alts', 'description':f"{a11y.get('empty_alt_count')} empty alts: {a11y.get('empty_alts')}"})

                if a11y.get('empty_anchors'):
                    issues_found.append({'type':'empty anchors', 'description':f"{len(a11y.get('empty_anchors'))} empty anchors: {a11y.get('empty_anchors')}"})

                if a11y.get('dom_node_count') > 1400:
                    issues_found.append({'type':'Extreme dom size', 'description':f"Dom size: {a11y.get('dom_node_count')}"})

            except:
                pass
            data = {
                "url": url,
                "status_code": status_code,
                # "raw_html": raw_html,
                # "rendered_html": rendered_html,
                "js_only_texts": js_only_texts,
                "js_only_links": js_only_links,
                "indexability": indexability,
                "a11y_issues": a11y,
                "performance": performance,
                'issues_found':issues_found
            }
            
            status = True
            error = "NONE"
            logger.info(f"Extracted audits {url}")
        except Exception as E:
            logger.error(f"Unexpected error in auditing {url}")
            data = []
            status = False
            error = f"audit: {E}"

        return_data = {"status": status, "data": data, "error": error}
        return return_data
