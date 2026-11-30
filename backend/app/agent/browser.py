from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
import gc
import ipaddress
import re
import socket
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urljoin, urlparse, urlunparse

from bs4 import BeautifulSoup
import httpx
from playwright.sync_api import Browser, Playwright, TimeoutError as PlaywrightTimeoutError, sync_playwright


BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "0.0.0.0"}
BLOCKED_INDICATORS = (
    "verify you are human",
    "captcha",
    "cf-turnstile",
    "g-recaptcha",
    "hcaptcha",
    "access denied",
    "enable javascript and cookies to continue",
)


@dataclass
class PageLink:
    text: str
    url: str


@dataclass
class PageContent:
    url: str
    final_url: str
    title: str
    text: str
    links: list[PageLink] = field(default_factory=list)
    success: bool = True
    error: Optional[str] = None
    blocked_reason: Optional[str] = None
    author: Optional[str] = None
    published_date: Optional[str] = None


def normalize_url(url: str) -> str:
    """Normalize a URL by removing fragments and redundant trailing slashes."""
    parsed = urlparse(url.strip())
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, parsed.params, parsed.query, ""))


def _is_disallowed_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_url(url: str, resolve_dns: bool = True) -> tuple[bool, str]:
    """Validate that a URL uses http/https and does not target private or local networks."""
    if not url or not isinstance(url, str):
        return False, "URL is empty."

    cleaned = url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme.lower() not in {"http", "https"}:
        return False, f"Unsupported URL scheme '{parsed.scheme}'. Only http and https are allowed."

    if not parsed.netloc or not parsed.hostname:
        return False, "URL is missing a valid hostname."

    hostname = parsed.hostname.lower()
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        return False, f"Navigation to local/internal host '{hostname}' is blocked."

    # Direct IP literal check
    try:
        ipaddress.ip_address(hostname)
        if _is_disallowed_ip(hostname):
            return False, f"Navigation to non-public IP '{hostname}' is blocked."
        return True, ""
    except ValueError:
        pass

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, None)
            for item in addr_info:
                ip_addr = item[4][0]
                if _is_disallowed_ip(ip_addr):
                    return False, f"Host '{hostname}' resolves to non-public IP '{ip_addr}'."
        except socket.gaierror:
            return False, f"Could not resolve hostname '{hostname}'."

    return True, ""


def extract_page_metadata(html: str) -> tuple[Optional[str], Optional[str]]:
    """Extract author and publication date from standard HTML meta/time tags if present."""
    soup = BeautifulSoup(html, "html.parser")
    author: Optional[str] = None
    published_date: Optional[str] = None

    for key in ("author", "article:author", "og:article:author", "twitter:creator", "dc.creator"):
        tag = soup.find("meta", attrs={"name": key}) or soup.find("meta", attrs={"property": key})
        if tag and tag.get("content"):
            val = re.sub(r"\s+", " ", tag["content"]).strip()
            if val:
                author = val[:120]
                break

    for key in (
        "article:published_time",
        "og:published_time",
        "publish_date",
        "pubdate",
        "date",
        "dc.date",
        "dcterms.created",
    ):
        tag = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
        if tag and tag.get("content"):
            val = re.sub(r"\s+", " ", tag["content"]).strip()
            if val:
                published_date = val[:60]
                break

    if not published_date:
        time_tag = soup.find("time")
        if time_tag:
            val = (time_tag.get("datetime") or time_tag.get_text(" ", strip=True) or "").strip()
            if val:
                published_date = val[:60]

    return author, published_date


def extract_readable_content(html: str, base_url: str, max_chars: int = 25000, max_links: int = 40) -> tuple[str, str, list[PageLink]]:
    """Parse HTML with BeautifulSoup4 to extract page title, readable text, and clean links."""
    soup = BeautifulSoup(html, "html.parser")

    title = ""
    if soup.title and soup.title.string:
        title = re.sub(r"\s+", " ", soup.title.string).strip()

    # Collect links before decomposing navigation/footer elements if needed,
    # while skipping empty/javascript/anchor-only links.
    links: list[PageLink] = []
    seen_urls: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absolute = urljoin(base_url, href)
        parsed = urlparse(absolute)
        if parsed.scheme.lower() not in {"http", "https"}:
            continue
        norm = normalize_url(absolute)
        if norm in seen_urls:
            continue
        link_text = re.sub(r"\s+", " ", anchor.get_text(" ", strip=True)).strip()
        if not link_text:
            continue
        seen_urls.add(norm)
        links.append(PageLink(text=link_text[:120], url=absolute))
        if len(links) >= max_links:
            break

    # Remove non-content elements
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "canvas"]):
        tag.decompose()

    raw_text = soup.get_text(separator="\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw_text.splitlines()]
    clean_lines = [line for line in lines if line]
    readable_text = "\n".join(clean_lines)

    if len(readable_text) > max_chars:
        readable_text = readable_text[:max_chars]

    return title, readable_text, links


def _detect_access_block(title: str, text: str, status_code: Optional[int]) -> Optional[str]:
    """Detect CAPTCHAs, login walls, or anti-bot blocks without attempting to bypass them."""
    combined = f"{title}\n{text[:2000]}".lower()
    if status_code in {401, 403, 429}:
        return f"HTTP {status_code} access restriction encountered."
    for marker in BLOCKED_INDICATORS:
        if marker in combined and len(text) < 2500:
            return f"Page appears gated by '{marker}'."
    return None


class WebBrowser:
    """Async-compatible Playwright Chromium wrapper isolated on a dedicated thread.

    Running sync_playwright on a single-worker executor avoids Windows SelectorEventLoop
    NotImplementedError when FastAPI runs under `uvicorn --reload`.
    """

    def __init__(
        self,
        timeout_ms: int = 20000,
        max_pages: int = 5,
        max_nav_steps: int = 8,
        low_memory_mode: bool = False,
    ):
        self.timeout_ms = timeout_ms
        self.max_pages = max_pages
        self.max_nav_steps = max_nav_steps
        self.low_memory_mode = low_memory_mode
        self._executor: Optional[ThreadPoolExecutor] = None
        self._playwright: Optional[Playwright] = None
        self._browser: Optional[Browser] = None

    async def __aenter__(self) -> "WebBrowser":
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    def _start_sync(self) -> None:
        if self._browser is not None:
            return
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=True,
            args=[
                "--disable-dev-shm-usage",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-gpu",
                "--disable-software-rasterizer",
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-default-apps",
                "--disable-sync",
                "--no-first-run",
                "--mute-audio",
                "--renderer-process-limit=1",
                "--js-flags=--max-old-space-size=128",
            ],
        )

    def _close_sync(self) -> None:
        if self._browser is not None:
            try:
                self._browser.close()
            except Exception:
                pass
            self._browser = None
        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception:
                pass
            self._playwright = None
        gc.collect()

    def _build_page_content(
        self, url: str, final_url: str, html: str, status_code: Optional[int]
    ) -> PageContent:
        final_valid, final_reason = validate_public_url(final_url, resolve_dns=False)
        if not final_valid:
            return PageContent(
                url=url,
                final_url=final_url,
                title="",
                text="",
                success=False,
                error=f"Redirected to disallowed URL: {final_reason}",
            )

        # Bound HTML buffer size before BeautifulSoup parsing on 512 MB containers.
        bounded_html = html[:1_500_000] if len(html) > 1_500_000 else html
        author, published_date = extract_page_metadata(bounded_html)
        title, text, links = extract_readable_content(bounded_html, final_url)

        blocked_reason = _detect_access_block(title, text, status_code)
        if blocked_reason:
            return PageContent(
                url=url,
                final_url=final_url,
                title=title or final_url,
                text=text,
                links=[],
                success=False,
                error=blocked_reason,
                blocked_reason=blocked_reason,
            )

        if status_code is not None and status_code >= 400:
            return PageContent(
                url=url,
                final_url=final_url,
                title=title or final_url,
                text=text,
                links=[],
                success=False,
                error=f"Website returned HTTP {status_code}.",
            )

        if not text.strip():
            return PageContent(
                url=url,
                final_url=final_url,
                title=title or final_url,
                text="",
                links=links,
                success=False,
                error="Page loaded but contained no readable text.",
            )

        return PageContent(
            url=url,
            final_url=final_url,
            title=title or final_url,
            text=text,
            links=links,
            success=True,
            author=author,
            published_date=published_date,
        )

    def _fetch_via_httpx(self, url: str) -> PageContent:
        """Lightweight HTML fallback when headless Chromium cannot allocate enough memory."""
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        }
        try:
            with httpx.Client(timeout=self.timeout_ms / 1000.0, follow_redirects=True, headers=headers) as client:
                resp = client.get(url)
                return self._build_page_content(
                    url=url,
                    final_url=str(resp.url) or url,
                    html=resp.text,
                    status_code=resp.status_code,
                )
        except Exception as exc:
            err_detail = str(exc).strip() or type(exc).__name__
            return PageContent(
                url=url,
                final_url=url,
                title="",
                text="",
                success=False,
                error=f"HTTP fallback failed: {err_detail}",
            )

    def _fetch_page_sync(self, url: str) -> PageContent:
        if self.low_memory_mode:
            httpx_result = self._fetch_via_httpx(url)
            if httpx_result.success and len(httpx_result.text.strip()) >= 400:
                return httpx_result

        context = None
        page = None
        try:
            if self._browser is None:
                self._start_sync()

            context = self._browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 800},
            )
            # Skip images, fonts, and media to drastically reduce Chromium RAM on 512 MB hosts.
            context.route(
                "**/*",
                lambda route: route.abort()
                if route.request.resource_type in {"image", "media", "font"}
                else route.continue_(),
            )
            page = context.new_page()
            page.set_default_timeout(self.timeout_ms)

            response = page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)
            try:
                page.wait_for_load_state("networkidle", timeout=min(4000, self.timeout_ms))
            except PlaywrightTimeoutError:
                pass

            final_url = page.url or url
            status_code = response.status if response else None
            html = page.content()
            return self._build_page_content(url=url, final_url=final_url, html=html, status_code=status_code)

        except PlaywrightTimeoutError:
            return PageContent(
                url=url,
                final_url=url,
                title="",
                text="",
                success=False,
                error=f"Timed out after {self.timeout_ms} ms while loading page.",
            )
        except Exception as exc:
            # If Chromium crashed or closed under low memory, reset browser and retry once via httpx.
            self._close_sync()
            httpx_result = self._fetch_via_httpx(url)
            if httpx_result.success:
                return httpx_result
            err_detail = str(exc).strip() or type(exc).__name__
            return PageContent(
                url=url,
                final_url=url,
                title="",
                text="",
                success=False,
                error=f"Browser navigation failed ({err_detail}); {httpx_result.error}",
            )
        finally:
            if page is not None:
                try:
                    page.close()
                except Exception:
                    pass
            if context is not None:
                try:
                    context.close()
                except Exception:
                    pass
            if self.low_memory_mode:
                self._close_sync()
            else:
                gc.collect()

    async def start(self) -> None:
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="playwright")
        if not self.low_memory_mode:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(self._executor, self._start_sync)

    async def close(self) -> None:
        if self._executor is not None:
            loop = asyncio.get_running_loop()
            try:
                await loop.run_in_executor(self._executor, self._close_sync)
            finally:
                self._executor.shutdown(wait=False)
                self._executor = None

    async def fetch_page(self, url: str) -> PageContent:
        """Open a single public URL in Chromium, wait for JS rendering, and extract text & links."""
        is_valid, reason = validate_public_url(url, resolve_dns=True)
        if not is_valid:
            return PageContent(
                url=url,
                final_url=url,
                title="",
                text="",
                success=False,
                error=reason,
            )

        if self._executor is None:
            await self.start()

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, self._fetch_page_sync, url)
