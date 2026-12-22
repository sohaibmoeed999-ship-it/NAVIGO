"""HTML text cleaning and overlapping document chunker for RAG indexing."""

from __future__ import annotations

import re
from bs4 import BeautifulSoup


NOISE_TAGS = ("script", "style", "noscript", "svg", "nav", "footer", "header")


def html_to_clean_text(html: str) -> tuple[str, str]:
    """Extract page title and normalized readable text from raw HTML."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    for tag_name in NOISE_TAGS:
        for el in soup.find_all(tag_name):
            el.decompose()

    main = soup.find("main") or soup.find("article") or soup.body or soup
    raw_text = main.get_text("\n", strip=True)
    lines = [re.sub(r"\s+", " ", line).strip() for line in raw_text.splitlines()]
    clean_lines = [line for line in lines if len(line) > 2]
    return title, "\n".join(clean_lines)


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
    """Split text into overlapping character chunks respecting word boundaries."""
    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            split_at = cleaned.rfind(" ", start + step // 2, end)
            if split_at > start:
                end = split_at
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(cleaned):
            break
        start = max(start + 1, end - overlap)
    return chunks
