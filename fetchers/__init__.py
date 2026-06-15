"""Run all provider fetchers and persist results to DuckDB."""

import logging

from fetchers.base import FetchResult
from fetchers.cdse import CdseFetcher
from fetchers.clms import ClmsFetcher
from fetchers.ems import EmsFetcher
from fetchers.eumetsat import EumetSatFetcher

log = logging.getLogger(__name__)

_FETCHERS = [
    CdseFetcher(),
    EumetSatFetcher(),
    EmsFetcher(),
    ClmsFetcher(),
]


def run_all_fetchers() -> list[FetchResult]:
    """Execute every fetcher and write results to the database.

    Each fetcher is independent — a failure in one does not abort the others.
    On success the fetched data is upserted so the catalogue always reflects
    the latest available metadata.
    """
    from database import upsert_resources

    results: list[FetchResult] = []

    for fetcher in _FETCHERS:
        log.info("Running fetcher: %s", fetcher.provider_id)
        try:
            result = fetcher.fetch()
        except Exception as exc:
            log.exception("Fetcher %s raised unexpectedly: %s", fetcher.provider_id, exc)
            result = FetchResult(
                provider_id=fetcher.provider_id,
                resources=[],
                success=False,
                message=f"Unhandled exception: {exc}",
                source="error",
            )

        if result.resources:
            upsert_resources(result.resources)

        status = "OK" if result.success else "WARN"
        log.info(
            "[%s] %s — %d resource(s) — source=%s",
            status,
            result.provider_id,
            result.record_count,
            result.source,
        )
        results.append(result)

    return results
