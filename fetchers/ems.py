"""Copernicus EMS fetcher — enrichment-only.

Copernicus EMS does not expose a collection metadata API suitable for
automated ingestion (only an RSS feed of activations and a geoportal).
All metadata is curated in enrichment/ems.json and loaded directly.

This fetcher follows the same interface as live fetchers so it fits
transparently into the refresh pipeline.
"""

import json
import logging
import os
from typing import Any

from fetchers.base import BaseFetcher, FetchResult

log = logging.getLogger(__name__)

ENRICHMENT_PATH = os.path.join(os.path.dirname(__file__), "..", "enrichment", "ems.json")


class EmsFetcher(BaseFetcher):
    provider_id = "copernicus-ems-node"

    def fetch(self) -> FetchResult:
        try:
            enrichment = self._load_enrichment()
            resources: list[dict[str, Any]] = enrichment.get("static_resources", [])
            return FetchResult(
                provider_id=self.provider_id,
                resources=resources,
                success=True,
                message="Loaded from enrichment (no live API available for Copernicus EMS).",
                source="enrichment",
            )
        except Exception as exc:
            log.error("EMS enrichment load failed: %s", exc)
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
