from __future__ import annotations

import json
import os
import re
import socket
import sys
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional
from urllib.parse import urljoin, urlparse, urlunparse

if os.path.isdir("/opt/pydeps") and "/opt/pydeps" not in sys.path:
    sys.path.insert(0, "/opt/pydeps")

import httpx
from bs4 import BeautifulSoup


SOCKET_PATH = os.environ.get("MC4_SOCKET_PATH", "/tmp/mc4.sock")
MODEL_PATH = os.environ.get("MC4_MODEL_PATH", "/models/qwen")
FALLBACK_MODEL_ID = "Qwen/Qwen2.5-3B-Instruct"

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "what", "which", "who",
    "when", "where", "how", "are", "was", "were", "have", "has", "does", "did",
    "about", "into", "your", "their", "site", "website", "page", "find", "give",
    "tell", "please", "specific", "information", "listed", "value", "exact",
}
HIGH_SIGNAL_PATH_WORDS = {
    "pricing", "plan", "plans", "about", "contact", "spec", "specs", "datasheet",
    "doc", "docs", "faq", "release", "releases", "version", "changelog", "product",
    "products", "team", "policy", "terms", "support", "help", "features", "api",
}
REFUSAL_PHRASES = (
    "not found",
    "could not find",
    "cannot find",
    "unable to find",
    "not mentioned",
    "not provided",
    "no information",
    "not available",
    "unknown",
    "n/a",
    "none",
)


@dataclass
class CrawledPage:
    url: str
    title: str
    text: str
    links: list[tuple[str, str]]


def _normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), path, parsed.params, parsed.query, ""))


def _tokenize(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(tok) >= 2 and tok not in STOPWORDS
    }


def parse_html_page(final_url: str, html: str) -> CrawledPage:
    soup = BeautifulSoup(html[:1_000_000], "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else final_url

    links: list[tuple[str, str]] = []
    seen_links: set[str] = set()
    base_host = (urlparse(final_url).hostname or "").lower()

    for anchor in soup.find_all("a", href=True):
        href = anchor.get("href", "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        abs_url = urljoin(final_url, href)
        parsed = urlparse(abs_url)
        if parsed.scheme.lower() not in {"http", "https"}:
            continue
        if base_host and (parsed.hostname or "").lower() != base_host:
            continue
        norm = _normalize_url(abs_url)
        if norm in seen_links:
            continue
        seen_links.add(norm)
        label = anchor.get_text(" ", strip=True)
        links.append((abs_url, label))

    for tag in soup(["script", "style", "noscript", "svg", "iframe"]):
        tag.decompose()

    lines = [ln.strip() for ln in soup.get_text("\n", strip=True).splitlines() if ln.strip()]
    clean_text = "\n".join(lines)[:40_000]
    return CrawledPage(url=final_url, title=title, text=clean_text, links=links)


def _fetch_http(url: str, timeout_s: float = 4.5) -> Optional[CrawledPage]:
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    try:
        with httpx.Client(timeout=timeout_s, follow_redirects=True, headers=headers) as client:
            resp = client.get(url)
            if resp.status_code >= 400:
                return None
            return parse_html_page(str(resp.url) or url, resp.text)
    except Exception:
        return None


def _score_link(url: str, label: str, query_tokens: set[str]) -> float:
    parsed = urlparse(url)
    path_tokens = _tokenize(parsed.path + " " + parsed.query)
    label_tokens = _tokenize(label)
    overlap = len((path_tokens | label_tokens) & query_tokens)
    signal_bonus = 0.5 if (path_tokens & HIGH_SIGNAL_PATH_WORDS) else 0.0
    depth_penalty = max(0, parsed.path.count("/") - 2) * 0.15
    return overlap * 2.0 + signal_bonus - depth_penalty


def crawl_website(
    start_url: str,
    description: str,
    max_pages: int = 5,
    crawl_budget_s: float = 12.0,
    fetch_fn: Callable[[str], Optional[CrawledPage]] = _fetch_http,
) -> list[CrawledPage]:
    deadline = time.monotonic() + crawl_budget_s
    query_tokens = _tokenize(description)
    visited_norms: set[str] = set()
    candidates: list[tuple[float, str]] = [(100.0, start_url)]
    pages: list[CrawledPage] = []

    while candidates and len(pages) < max_pages and time.monotonic() < deadline:
        candidates.sort(key=lambda item: item[0], reverse=True)
        _, current_url = candidates.pop(0)
        norm = _normalize_url(current_url)
        if norm in visited_norms:
            continue
        visited_norms.add(norm)

        page = fetch_fn(current_url)
        if page is None or not page.text.strip():
            continue

        visited_norms.add(_normalize_url(page.url))
        pages.append(page)

        for link_url, label in page.links:
            link_norm = _normalize_url(link_url)
            if link_norm in visited_norms:
                continue
            score = _score_link(link_url, label, query_tokens)
            if score > 0 or len(pages) == 1:
                candidates.append((score, link_url))

    return pages


def select_relevant_chunks(
    pages: list[CrawledPage],
    description: str,
    max_chunks: int = 8,
    max_total_chars: int = 4500,
) -> list[tuple[str, str]]:
    query_tokens = _tokenize(description)
    scored_chunks: list[tuple[float, str, str]] = []

    for page_idx, page in enumerate(pages):
        text = page.text
        if not text:
            continue
        step = 420
        size = 650
        for start in range(0, len(text), step):
            chunk = text[start : start + size].strip()
            if not chunk:
                continue
            c_tokens = _tokenize(chunk)
            overlap = len(c_tokens & query_tokens)
            number_bonus = 0.25 if re.search(r"[\d$€£%]", chunk) else 0.0
            start_bonus = 0.2 if page_idx == 0 else 0.0
            scored_chunks.append((overlap * 2.0 + number_bonus + start_bonus, page.url, chunk))
            if start + size >= len(text):
                break

    scored_chunks.sort(key=lambda item: item[0], reverse=True)
    selected: list[tuple[str, str]] = []
    used_chars = 0
    seen_snippets: set[str] = set()

    for _, url, chunk in scored_chunks:
        sig = f"{url}:{chunk[:80]}"
        if sig in seen_snippets:
            continue
        seen_snippets.add(sig)
        if used_chars + len(chunk) > max_total_chars and selected:
            break
        selected.append((url, chunk))
        used_chars += len(chunk)
        if len(selected) >= max_chunks:
            break

    return selected


def _clean_model_json(raw_text: str, valid_urls: list[str], fallback_url: Optional[str]) -> dict:
    text = (raw_text or "").strip()
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    candidate = match.group(0) if match else text
    answer = ""
    urls: list[str] = []

    try:
        data = json.loads(candidate)
        if isinstance(data, dict):
            answer = str(data.get("answer", "") or "").strip()
            raw_urls = data.get("source_urls", [])
            if isinstance(raw_urls, list):
                urls = [str(u).strip() for u in raw_urls if str(u).strip()]
    except Exception:
        ans_match = re.search(r'"answer"\s*:\s*"([^"]*)"', candidate)
        if ans_match:
            answer = ans_match.group(1).strip()

    lowered = answer.lower().strip(" .")
    refusal_regex = re.compile(
        r"\b(not found|could not find|cannot find|unable to find|not mentioned|"
        r"not provided|no information|not available|i don't know|do not know|does not contain)\b"
    )
    if (
        not answer
        or lowered in {"none", "n/a", "unknown", "na"}
        or refusal_regex.search(lowered)
    ):
        return {"answer": "", "source_urls": []}

    valid_set = set(valid_urls)
    norm_map = {_normalize_url(u): u for u in valid_urls}
    filtered_urls: list[str] = []
    for u in urls:
        resolved = u if u in valid_set else norm_map.get(_normalize_url(u))
        if resolved and resolved not in filtered_urls:
            filtered_urls.append(resolved)

    if not filtered_urls and fallback_url:
        filtered_urls = [fallback_url]

    return {"answer": answer, "source_urls": filtered_urls}


def process_query(
    description: str,
    url: str,
    llm_fn: Callable[[str, str], str],
    fetch_fn: Callable[[str], Optional[CrawledPage]] = _fetch_http,
) -> dict:
    pages = crawl_website(start_url=url, description=description, fetch_fn=fetch_fn)
    if not pages:
        return {"answer": "", "source_urls": []}

    chunks = select_relevant_chunks(pages, description)
    if not chunks:
        return {"answer": "", "source_urls": []}

    context_block = "\n\n".join(
        f"[URL: {chunk_url}]\n{chunk_text}" for chunk_url, chunk_text in chunks
    )
    system_prompt = (
        "You are an exact web information retrieval extractor. "
        "Answer ONLY from the provided webpage excerpts. "
        "Return strict JSON with exactly two keys: "
        '{"answer": "...", "source_urls": ["..."]}. '
        "Rules: "
        "1. Put ONLY the exact concise value requested in 'answer' (a number, price, version, date, name, code, or short phrase). No full sentences or explanations. "
        "2. Put ONLY the exact [URL: ...] strings from the excerpts that contain the answer in 'source_urls'. "
        '3. If the excerpts do NOT explicitly contain the answer, return {"answer": "", "source_urls": []}. Never guess.'
    )
    user_prompt = f"Question:\n{description}\n\nWebpage Excerpts:\n{context_block}\n\nJSON:"
    raw_reply = llm_fn(system_prompt, user_prompt)
    visited_urls = [p.url for p in pages]
    top_url = chunks[0][0] if chunks else visited_urls[0]
    return _clean_model_json(raw_reply, visited_urls, top_url)


class LocalQwenEngine:
    """Resident ROCm GPU Qwen inference engine kept warm across CLI invocations."""

    def __init__(self, model_path: str = MODEL_PATH):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        source = model_path if os.path.isdir(model_path) else FALLBACK_MODEL_ID
        local_only = os.path.isdir(model_path)
        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        dtype = torch.bfloat16 if self.device == "cuda" else torch.float32

        self.tokenizer = AutoTokenizer.from_pretrained(source, local_files_only=local_only)
        self.model = AutoModelForCausalLM.from_pretrained(
            source,
            torch_dtype=dtype,
            local_files_only=local_only,
        ).to(self.device)
        self.model.eval()
        self._lock = threading.Lock()

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        prompt_text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        with self._lock:
            inputs = self.tokenizer(prompt_text, return_tensors="pt").to(self.device)
            with self.torch.no_grad():
                output_ids = self.model.generate(
                    **inputs,
                    max_new_tokens=160,
                    do_sample=False,
                    pad_token_id=self.tokenizer.eos_token_id,
                )
            generated = output_ids[0][inputs["input_ids"].shape[1] :]
            return self.tokenizer.decode(generated, skip_special_tokens=True).strip()


def serve_forever() -> None:
    engine = LocalQwenEngine()
    if os.path.exists(SOCKET_PATH):
        os.unlink(SOCKET_PATH)

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(SOCKET_PATH)
    server.listen(16)

    while True:
        conn, _ = server.accept()
        with conn:
            try:
                raw = b""
                while True:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    raw += chunk
                    if b"\n" in chunk:
                        break
                req = json.loads(raw.decode("utf-8", errors="replace").strip())
                result = process_query(
                    description=str(req.get("description", "")),
                    url=str(req.get("url", "")),
                    llm_fn=engine.generate,
                )
            except Exception:
                result = {"answer": "", "source_urls": []}
            conn.sendall((json.dumps(result, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    serve_forever()
