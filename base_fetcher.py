"""
Base fetcher class for all paper sources.

This module provides the abstract base class that all specific
fetchers (arXiv, PubMed, etc.) inherit from.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from models import PaperMetadata


class BaseFetcher(ABC):
    """
    Abstract base class for paper fetchers.

    All source-specific fetchers should inherit from this class
    and implement the required abstract methods.
    """

    def __init__(self, source_name: str):
        """
        Initialize the base fetcher.

        Args:
            source_name: Name of the source (e.g., "arxiv", "pubmed").
        """
        self.source_name = source_name

    @abstractmethod
    def search(
        self,
        query: str,
        max_results: int = 100,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        **kwargs
    ) -> List[PaperMetadata]:
        """
        Search for papers matching the query.

        Args:
            query: Search query string.
            max_results: Maximum number of results to return.
            start_date: Start date for filtering (ISO format: YYYY-MM-DD).
            end_date: End date for filtering (ISO format: YYYY-MM-DD).
            **kwargs: Additional source-specific parameters.

        Returns:
            List of PaperMetadata objects.
        """
        pass

    @abstractmethod
    def fetch_by_id(self, paper_id: str) -> Optional[PaperMetadata]:
        """
        Fetch a specific paper by its identifier.

        Args:
            paper_id: The paper identifier (DOI, arXiv ID, PMID, etc.).

        Returns:
            PaperMetadata object if found, None otherwise.
        """
        pass

    def validate_dates(
        self,
        start_date: Optional[str],
        end_date: Optional[str]
    ) -> bool:
        """
        Validate date format and range.

        Args:
            start_date: Start date string (YYYY-MM-DD).
            end_date: End date string (YYYY-MM-DD).

        Returns:
            True if dates are valid, False otherwise.
        """
        if start_date is None and end_date is None:
            return True

        from datetime import datetime

        date_format = "%Y-%m-%d"

        if start_date:
            datetime.strptime(start_date, date_format)
        if end_date:
            datetime.strptime(end_date, date_format)

        if start_date and end_date:
            start = datetime.strptime(start_date, date_format)
            end = datetime.strptime(end_date, date_format)
            return start <= end

        return True

    def clean_text(self, text: Optional[str]) -> Optional[str]:
        """
        Clean and normalize text fields.

        Args:
            text: Text to clean.

        Returns:
            Cleaned text or None if input is None.
        """
        if text is None:
            return None

        # Remove extra whitespace
        text = ' '.join(text.split())

        # Remove common artifacts
        text = text.replace('\n', ' ').replace('\r', ' ')

        return text.strip()

    def get_source_name(self) -> str:
        """
        Get the name of the source.

        Returns:
            Source name string.
        """
        return self.source_name
