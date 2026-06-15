"""CDSE fetcher — calls the public Copernicus Data Space STAC catalog.

Live endpoint:  GET https://catalogue.dataspace.copernicus.eu/stac/collections
Enrichment:     enrichment/cdse.json  (domain fields not present in STAC)

Flow:
  1. Load enrichment/cdse.json (always required — provides domain metadata).
  2. Try to fetch the STAC collections endpoint.
  3. For each collection in the whitelist, merge live STAC data over the
     enrichment overlay (live data wins for description + temporal_coverage).
  4. Always append static_resources from enrichment (e.g. the platform entry).
  5. On any network/parse error, fall back to enrichment-only data.
"""

import json
import logging
import os
from typing import Any

import httpx

from fetchers.base import BaseFetcher, FetchResult

log = logging.getLogger(__name__)

STAC_URL = "https://catalogue.dataspace.copernicus.eu/stac/collections"
ENRICHMENT_PATH = os.path.join(os.path.dirname(__file__), "..", "enrichment", "cdse.json")

# Only pull collections relevant to flood monitoring.
COLLECTIONS_OF_INTEREST = {"SENTINEL-1", "SENTINEL-2", "SENTINEL-3"}


class CdseFetcher(BaseFetcher):
    provider_id = "copernicus-dataspace"

    def fetch(self) -> FetchResult:
        enrichment = self._load_enrichment()
        overlays: dict[str, dict] = enrichment.get("collections", {})
        static_resources: list[dict] = enrichment.get("static_resources", [])

        try:
            stac_collections = self._fetch_stac()
            resources = self._merge(stac_collections, overlays)
            resources.extend(static_resources)
            return FetchResult(
                provider_id=self.provider_id,
                resources=resources,
                success=True,
                message=f"Fetched {len(stac_collections)} STAC collections from CDSE; merged with enrichment overlay.",
                source="live",
            )
        except Exception as exc:
            log.warning("CDSE live fetch failed (%s) — using enrichment fallback.", exc)
            resources = self._enrichment_only(overlays, static_resources)
            return FetchResult(
                provider_id=self.provider_id,
                resources=resources,
                success=False,
                message=f"Live fetch failed: {exc}. Using enrichment fallback.",
                source="enrichment",
            )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _load_enrichment(self) -> dict[str, Any]:
        with open(ENRICHMENT_PATH, encoding="utf-8") as f:
            return json.load(f)

    def _fetch_stac(self) -> dict[str, dict]:
        """Return {stac_id: collection_dict} for collections in our whitelist."""
        resp = httpx.get(STAC_URL, timeout=15, follow_redirects=True)
        resp.raise_for_status()
        data = resp.json()
        return {
            c["id"]: c
            for c in data.get("collections", [])
            if c.get("id") in COLLECTIONS_OF_INTEREST
        }

    def _merge(self, stac: dict[str, dict], overlays: dict[str, dict]) -> list[dict]:
        resources: list[dict] = []
        for stac_id in COLLECTIONS_OF_INTEREST:
            if stac_id not in overlays:
                continue
            overlay = overlays[stac_id]
            live = stac.get(stac_id, {})
            resources.append(self._normalise(stac_id, live, overlay))
        return resources

    def _normalise(self, stac_id: str, live: dict, overlay: dict) -> dict:
        # description: prefer the live STAC text (richer, authoritative)
        description = live.get("description") or overlay.get("description", "")

        # name: prefer STAC title
        name = live.get("title") or overlay.get("name", stac_id)

        # temporal_coverage_start: extract date part from STAC extent
        temporal = overlay.get("temporal_coverage_start")
        try:
            interval = live["extent"]["temporal"]["interval"][0]
            if interval[0]:
                temporal = interval[0][:10]  # "2014-04-03T00:00:00Z" → "2014-04-03"
        except (KeyError, IndexError, TypeError):
            pass

        return {
            "id": overlay["id"],
            "name": name,
            "provider": overlay.get("provider", "ESA / Copernicus"),
            "federation_node": overlay["federation_node"],
            "sensor_type": overlay["sensor_type"],
            "products": overlay["products"],
            "spatial_resolution_m": overlay.get("spatial_resolution_m"),
            "revisit_days": overlay.get("revisit_days"),
            "temporal_coverage_start": temporal,
            "access_url": overlay.get("access_url", "https://dataspace.copernicus.eu"),
            "access_type": overlay.get("access_type", "open"),
            "license": overlay.get("license", "Copernicus open access"),
            "operational_requirements": overlay["operational_requirements"],
            "strengths": overlay["strengths"],
            "limitations": overlay["limitations"],
            "description": description,
        }

    def _enrichment_only(
        self, overlays: dict[str, dict], static_resources: list[dict]
    ) -> list[dict]:
        """Build resources purely from enrichment (no live data)."""
        resources = []
        for stac_id in COLLECTIONS_OF_INTEREST:
            if stac_id not in overlays:
                continue
            overlay = overlays[stac_id]
            resources.append(self._normalise(stac_id, {}, overlay))
        resources.extend(static_resources)
        return resources
