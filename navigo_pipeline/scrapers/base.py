"""Abstract base class shared by all Navigo domain scraper bots."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from navigo_pipeline.models import BotOutput, RagDocument
from navigo_pipeline.utils.hashing import compute_content_hash
from navigo_pipeline.utils.http_client import PoliteHttpClient


class BaseScraper(ABC):
    """Base contract for every specialized scraper bot in the pipeline."""

    bot_name: str = "base_bot"

    def __init__(self, http_client: PoliteHttpClient, config: dict[str, Any] | None = None) -> None:
        self.http = http_client
        self.config = config or {}

    @abstractmethod
    def run(self) -> BotOutput:
        """Execute scrape, parse structured rows, and emit RAG documents."""

    @staticmethod
    def build_rag_doc(
        doc_id: str,
        bot_name: str,
        domain: str,
        title: str,
        content: str,
        source_url: str,
        metadata: dict[str, Any] | None = None,
    ) -> RagDocument:
        """Create a RagDocument with a deterministic SHA-256 content hash."""
        meta = metadata or {}
        return RagDocument(
            doc_id=doc_id,
            bot_name=bot_name,
            domain=domain,
            title=title,
            content=content,
            source_url=source_url,
            metadata=meta,
            content_hash=compute_content_hash(content, meta),
        )
