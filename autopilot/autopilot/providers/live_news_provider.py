"""Live News & Recent Discoveries Research Provider.

Fetches up-to-date news, recent breakthroughs, and current-year developments
via Google News RSS and DuckDuckGo Instant Answer API using stdlib HTTP/XML
so research never relies solely on static encyclopedia articles.
"""
from __future__ import annotations

import hashlib
import html
import json
import logging
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import List, Optional

from autopilot.core.contracts import ResearchEvidenceRecord

logger = logging.getLogger(__name__)

_USER_AGENT = "ProjectAutopilot/1.0 (+https://github.com/SakshamJ01/PROJECT-AUTOPILOT)"
_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(raw: str) -> str:
    text = html.unescape(raw or "")
    text = _TAG_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


class LiveNewsProvider:
    """Fetches recent news articles and current web facts for a topic."""

    provider_name = "live_news"

    def __init__(self, timeout: float = 6.0) -> None:
        self.timeout = timeout

    def search(self, topic: str, max_results: int = 5) -> List[ResearchEvidenceRecord]:
        """Query Google News RSS (and DuckDuckGo Instant Answer fallback)."""
        records: List[ResearchEvidenceRecord] = []
        clean_topic = (topic or "").strip()
        if not clean_topic:
            return records

        records.extend(self._search_google_news_rss(clean_topic, max_results=max_results))
        if len(records) < max_results:
            records.extend(
                self._search_duckduckgo_instant(
                    clean_topic, max_results=max_results - len(records)
                )
            )
        return records[:max_results]

    def _search_google_news_rss(
        self, topic: str, max_results: int = 5
    ) -> List[ResearchEvidenceRecord]:
        encoded_q = urllib.parse.quote_plus(topic)
        url = (
            f"https://news.google.com/rss/search?"
            f"q={encoded_q}&hl=en-US&gl=US&ceid=US:en"
        )
        req = urllib.request.Request(
            url,
            headers={"User-Agent": _USER_AGENT, "Accept": "application/rss+xml, application/xml"},
        )
        records: List[ResearchEvidenceRecord] = []
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
            for item in root.findall("./channel/item"):
                if len(records) >= max_results:
                    break
                title = _strip_html(item.findtext("title") or "")
                link = (item.findtext("link") or "").strip()
                pub_date = (item.findtext("pubDate") or "").strip()
                desc = _strip_html(item.findtext("description") or "")
                source_el = item.find("source")
                publisher = (
                    source_el.text.strip()
                    if source_el is not None and source_el.text
                    else "Google News"
                )
                if not title or not link:
                    continue

                excerpt_parts = []
                if pub_date:
                    excerpt_parts.append(f"[{pub_date}]")
                excerpt_parts.append(title)
                if desc and desc.lower() != title.lower():
                    excerpt_parts.append(f"— {desc}")
                excerpt = " ".join(excerpt_parts)[:500]

                digest = hashlib.sha1(link.encode("utf-8", errors="ignore")).hexdigest()[:10]
                src_id = f"news-{digest}"
                records.append(
                    ResearchEvidenceRecord(
                        evidence_id=f"ev-{src_id}",
                        source_id=src_id,
                        title=title,
                        url=link,
                        publisher=publisher,
                        retrieved_at=datetime.now(timezone.utc).isoformat(),
                        excerpt=excerpt,
                        relevant_passage=excerpt,
                        provider="live_news",
                        confidence_score=0.9,
                        provenance_metadata={
                            "published_at": pub_date,
                            "search_rank": len(records) + 1,
                            "recency": "latest_news",
                        },
                    )
                )
        except Exception as exc:
            logger.debug("Google News RSS search failed for %r: %s", topic, exc)
        return records

    def _search_duckduckgo_instant(
        self, topic: str, max_results: int = 2
    ) -> List[ResearchEvidenceRecord]:
        encoded_q = urllib.parse.quote_plus(topic)
        url = f"https://api.duckduckgo.com/?q={encoded_q}&format=json&no_html=1&skip_disambig=1"
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        records: List[ResearchEvidenceRecord] = []
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            abstract = _strip_html(data.get("AbstractText") or "")
            abs_url = (data.get("AbstractURL") or "").strip()
            heading = _strip_html(data.get("Heading") or topic)
            source = (data.get("AbstractSource") or "Web").strip()
            if abstract and abs_url:
                digest = hashlib.sha1(abs_url.encode("utf-8", errors="ignore")).hexdigest()[:10]
                src_id = f"ddg-{digest}"
                records.append(
                    ResearchEvidenceRecord(
                        evidence_id=f"ev-{src_id}",
                        source_id=src_id,
                        title=heading,
                        url=abs_url,
                        publisher=source,
                        retrieved_at=datetime.now(timezone.utc).isoformat(),
                        excerpt=abstract[:500],
                        relevant_passage=abstract[:500],
                        provider="live_news",
                        confidence_score=0.85,
                        provenance_metadata={"search_rank": 1, "recency": "web_instant"},
                    )
                )
        except Exception as exc:
            logger.debug("DuckDuckGo instant search failed for %r: %s", topic, exc)
        return records[:max_results]
