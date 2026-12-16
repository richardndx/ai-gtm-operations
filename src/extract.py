"""Bounded public HTML extraction. Never follows document or form links."""

import ipaddress
import re
import socket
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel


class Page(BaseModel):
    url: str
    title: str
    text: str
    links: list[dict[str, str]]
    filtered: str


SIGNAL = re.compile(
    r"\b(forms?|intake|apply|application|register|registration|prequalif\w*|documents?|print|submit|fax|mail|download|portal|upload|sign|signature|pdf|eligibility|request|referral)\b",
    re.IGNORECASE,
)


def clean(s):
    return " ".join(s.split())


def extract(html: str, url: str) -> Page:
    soup = BeautifulSoup(html, "html.parser")
    title = clean(soup.title.get_text(" ", strip=True)) if soup.title else ""
    for tag in soup.select(
        "script,style,noscript,svg,iframe,template,nav,footer,aside,[hidden],[aria-hidden=true]"
    ):
        tag.decompose()
    root = soup.select_one("main,[role=main]") or soup.body or soup
    if len(root.get_text(strip=True)) < 160:
        root = soup.body or soup
    links = {}
    for tag in root.select("a[href],form[action]"):
        raw = (tag.get("href") or tag.get("action") or "").strip()
        if not raw or raw.startswith("#"):
            continue
        try:
            p = urlsplit(urljoin(url, raw))
            if p.scheme not in ("http", "https") or not p.hostname or p.username:
                continue
        except ValueError:
            continue
        address = urlunsplit((p.scheme, p.netloc, p.path, p.query, ""))
        label = clean(tag.get_text(" ", strip=True) or tag.get("aria-label", ""))[:130]
        pdf = p.path.lower().endswith(".pdf")
        if pdf or tag.name == "form" or SIGNAL.search(p.path + " " + label):
            links[address] = {
                "kind": "pdf" if pdf else "form" if tag.name == "form" else "candidate",
                "url": address,
                "label": label,
            }
    lines = list(dict.fromkeys(clean(x) for x in root.stripped_strings if clean(x)))
    text = "\n".join(lines)
    if len(text) < 160 or re.search(
        "just a moment|attention required|access denied|page not found|404 error|request rejected",
        title,
        re.IGNORECASE,
    ):
        raise ValueError("No usable public text")
    short = "\n".join(x for x in lines if SIGNAL.search(x))
    return Page(
        title=title,
        url=url,
        text=text,
        links=list(links.values()),
        filtered=short[:6000],
    )


def check_url(url, trusted_proxy=False):
    p = urlsplit(url)
    if p.scheme != "https" or p.port not in (None, 443) or p.username or not p.hostname:
        raise ValueError("HTTPS only")
    if trusted_proxy:
        return  # Only for curated URLs when a managed proxy resolves hostnames
    if any(
        not ipaddress.ip_address(x[4][0]).is_global
        for x in socket.getaddrinfo(p.hostname, 443)
    ):
        raise ValueError("Public hosts only")


def fetch(url, trusted_proxy=False):
    # Only curated URLs from the local CSV enter this function.
    with httpx.Client(timeout=15, follow_redirects=False) as client:
        for _ in range(5):
            check_url(url, trusted_proxy)
            with client.stream("GET", url) as r:
                if r.is_redirect:
                    target = urljoin(url, r.headers["location"])
                    if urlsplit(target).hostname != urlsplit(url).hostname:
                        raise ValueError("Review cross-host redirect")
                    url = target
                    continue
                r.raise_for_status()
                if "html" not in r.headers.get("content-type", ""):
                    raise ValueError("HTML required")
                data = bytearray()
                for b in r.iter_bytes():
                    data.extend(b)
                    if len(data) > 4000000:
                        raise ValueError("Oversize page")
                return extract(
                    data.decode(r.encoding or "utf-8", errors="replace"), str(r.url)
                )
    raise ValueError("Too many redirects")
