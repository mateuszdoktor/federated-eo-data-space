"""Copernicus Land Monitoring Service fetcher — enrichment-only.

CLMS does not expose a standardised, machine-readable collection metadata
API that maps cleanly to our Resource schema (their portal is Plone-based).
All metadata is curated in enrichment/clms.json and loaded directly.
"""

import json
import logging
import os
from typing import Any

from fetchers.base import BaseFetcher, FetchResult

log = logging.getLogger(__name__)

ENRICHMENT_PATH = os.path.join(os.path.dirname(__file__), "..", "enrichment", "clms.json")


class ClmsFetcher(BaseFetcher):
    provider_id = "clms-node"

    def fetch(self) -> FetchResult:
        try:
            enrichment = self._load_enrichment()
            resources: list[dict[str, Any]] = enrichment.get("static_resources", [])
            return FetchResult(
                provider_id=self.provider_id,
                resources=resources,
                success=True,
                message="Loaded from enrichment (no live API available for CLMS).",
                source="enrichment",
            )
        except Exception as exc:
            log.error("CLMS enrichment load failed: %s", exc)
            return FetchResult(
                provider_id=self.provider_id,
                resources=[],
                success=False,
                message=f"Enrichment load failed: {exc}",
                source="enrichment",
            )

    def _load_enrichment(self) -> dict[str, Any]:
        with open(ENRICHMENT_PATH, encoding="utf-8") as f:
            return json.load(f)
