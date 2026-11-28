"""Web Image Search Provider — Finds crisp, specific real-world images for news, tech, and pop culture.

Uses Wikimedia Commons & Wikipedia PageImages APIs (zero-key, reliable, high-res)
so niche or brand-new subjects always have relevant high-resolution static images
alongside stock video B-roll.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

from autopilot.core.asset_cache import safe_download_media
from autopilot.core.contracts import (
    AssetCandidate,
    AssetDimensions,
    AssetLicense,
    AssetProvenance,
)
from autopilot.providers.asset_contracts import AssetProvider
from autopilot.providers.contracts import (
    CapabilityMetadata,
    CostUsageMetadata,
    ProviderErrorType,
    ProviderHealth,
)

logger = logging.getLogger(__name__)
_UA = "ProjectAutopilot/1.0 (+https://github.com/SakshamJ01/PROJECT-AUTOPILOT)"


class WebImageAssetProvider(AssetProvider):
    provider_name = "web_image"
    capability = CapabilityMetadata(
        max_resolution="1080p",
        supports_9_16=True,
        local_only=False,
        license_note="Wikimedia Commons & Wikipedia PageImages high-res editorial media",
    )
    error_type = ProviderErrorType.UNCONFIGURED
    cost_meta = CostUsageMetadata(estimated_usd=0.0, provider_type="cloud_free")

    def __init__(self, timeout: float = 8.0) -> None:
        self.timeout = timeout

    def health_check(self) -> ProviderHealth:
        return ProviderHealth(
            healthy=True,
            provider_name=self.provider_name,
            details={"mode": "wikimedia_and_wikipedia_images"},
        )

    def _search_wikipedia_pageimages(self, q_str: str, max_results: int) -> List[AssetCandidate]:
        url = (
            "https://en.wikipedia.org/w/api.php?"
            f"action=query&generator=search&gsrsearch={urllib.parse.quote_plus(q_str)}"
            f"&gsrlimit={max(4, max_results)}&prop=pageimages&piprop=original|thumbnail&pithumbsize=1080&format=json"
        )
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        candidates: List[AssetCandidate] = []
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            pages = (data.get("query") or {}).get("pages") or {}
            for page in pages.values():
                orig = page.get("original") or page.get("thumbnail") or {}
                img_url = (orig.get("source") or "").strip()
                if not img_url or not img_url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    continue
                w = int(orig.get("width") or 0)
                h = int(orig.get("height") or 0)
                if w < 500 or h < 400:
                    continue
                title = (page.get("title") or q_str).strip()
                cid = f"wikiimg-{hashlib.sha1(img_url.encode('utf-8')).hexdigest()[:10]}"
                candidates.append(
                    AssetCandidate(
                        candidate_id=cid,
                        title=title[:120],
                        asset_type="image",
                        source_url=img_url,
                        download_url=img_url,
                        thumbnail_url=(page.get("thumbnail") or {}).get("source") or img_url,
                        dimensions=AssetDimensions(width=w, height=h),
                        license=AssetLicense(
                            license_name="Wikimedia / CC-BY-SA",
                            license_url="https://creativecommons.org/licenses/by-sa/4.0/",
                            rights_status="ALLOWED",
                            commercial_allowed=True,
                            attribution_required=False,
                        ),
                        provenance=AssetProvenance(
                            provider="web_image",
                            provider_asset_ref=cid,
                            source_page_url=f"https://en.wikipedia.org/?curid={page.get('pageid', '')}",
                        ),
                        tags=[t for t in re.findall(r"\b\w+\b", q_str.lower()) if len(t) > 2],
                        score=0.82,
                    )
                )
        except Exception as exc:
            logger.debug("Wikipedia pageimages search failed for %r: %s", q_str, exc)
        return candidates[:max_results]

    def _search_commons(self, q_str: str, max_results: int) -> List[AssetCandidate]:
        url = (
            "https://commons.wikimedia.org/w/api.php?"
            f"action=query&generator=search&gsrnamespace=6&gsrsearch={urllib.parse.quote_plus(q_str)}"
            f"&gsrlimit={max(6, max_results * 2)}&prop=imageinfo&iiprop=url|size|mime&iiurlwidth=1080&format=json"
        )
        req = urllib.request.Request(url, headers={"User-Agent": _UA})
        candidates: List[AssetCandidate] = []
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            pages = (data.get("query") or {}).get("pages") or {}
            for page in pages.values():
                infos = page.get("imageinfo") or []
                if not infos:
                    continue
                info = infos[0]
                mime = (info.get("mime") or "").lower()
                if mime not in ("image/jpeg", "image/png", "image/webp"):
                    continue
                img_url = (info.get("thumburl") or info.get("url") or "").strip()
                if not img_url:
                    continue
                w = int(info.get("thumbwidth") or info.get("width") or 0)
                h = int(info.get("thumbheight") or info.get("height") or 0)
                if w < 500 or h < 400:
                    continue
                title = (page.get("title") or q_str).replace("File:", "").strip()
                cid = f"commons-{hashlib.sha1(img_url.encode('utf-8')).hexdigest()[:10]}"
                candidates.append(
                    AssetCandidate(
                        candidate_id=cid,
                        title=title[:120],
                        asset_type="image",
                        source_url=img_url,
                        download_url=img_url,
                        thumbnail_url=img_url,
                        dimensions=AssetDimensions(width=w, height=h),
                        license=AssetLicense(
                            license_name="Wikimedia Commons",
                            license_url=info.get("descriptionurl") or img_url,
                            rights_status="ALLOWED",
                            commercial_allowed=True,
                            attribution_required=False,
                        ),
                        provenance=AssetProvenance(
                            provider="web_image",
                            provider_asset_ref=cid,
                            source_page_url=info.get("descriptionurl") or img_url,
                        ),
                        tags=[t for t in re.findall(r"\b\w+\b", q_str.lower()) if len(t) > 2],
                        score=0.79,
                    )
                )
        except Exception as exc:
            logger.debug("Commons image search failed for %r: %s", q_str, exc)
        return candidates[:max_results]

    def search(
        self, query: Dict[str, Any] | str, max_results: int = 8
    ) -> List[AssetCandidate]:
        q_str = query.get("query", "") if isinstance(query, dict) else str(query)
        q_str = (q_str or "").strip()
        if not q_str:
            return []

        results = self._search_wikipedia_pageimages(q_str, max_results=max_results)
        if len(results) < max_results:
            results.extend(self._search_commons(q_str, max_results=max_results - len(results)))
        return results[:max_results]

    def download(self, candidate: AssetCandidate, dest_path: str) -> str:
        url = str(candidate.download_url or candidate.source_url)
        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        res = safe_download_media(url, dest, timeout=15.0)
        return str(res)
