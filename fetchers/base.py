from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FetchResult:
    provider_id: str
    resources: list[dict[str, Any]]
    success: bool
    message: str = ""
    source: str = "live"  # "live" | "enrichment" | "fallback"

    @property
    def record_count(self) -> int:
        return len(self.resources)


class BaseFetcher(ABC):
    provider_id: str

    @abstractmethod
    def fetch(self) -> FetchResult:
        """Fetch resource metadata for this provider.

        Must always return a FetchResult — never raise.  On failure, set
        success=False, return whatever partial data is available, and describe
        the problem in `message`.
        """
