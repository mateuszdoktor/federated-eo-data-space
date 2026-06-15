"""EUMETSAT fetcher — enrichment-only.

The EUMETSAT Data Store API (api.eumetsat.int) requires OAuth2 client
credentials obtained via registration at eoportal.eumetsat.int.  Live
API access is therefore not performed automatically.

All metadata for the Meteosat / MSG resource is curated in
enrichment/eumetsat.json and loaded directly at startup.
"""

import json
import logging
import os
from typing import Any

from fetchers.base import BaseFetcher, FetchResult

log = logging.getLogger(__name__)

ENRICHMENT_PATH = os.path.join(os.path.dirname(__file__), "..", "enrichment", "eumetsat.json")


class EumetSatFetcher(BaseFetcher):
    provider_id = "eumetsat-node"

    def fetch(self) -> FetchResult:
        try:
            with open(ENRICHMENT_PATH, encoding="utf-8") as f:
                enrichment = json.load(f)
            resources: list[dict[str, Any]] = enrichment.get("static_resources", [])
            return FetchResult(
                provider_id=self.provider_id,
                resources=resources,
                success=True,
                message="Loaded from enrichment (EUMETSAT API requires registration).",
                source="enrichment",
            )
        except Exception as exc:
            log.error("EUMETSAT enrichment load failed: %s", exc)
            return FetchResult(
                provider_id=self.provider_id,
                resources=[],
                success=False,
                message=f"Enrichment load failed: {exc}",
                source="error",
            )
