"""
bioRxiv/medRxiv fetcher implementation.

This module provides functionality to fetch papers from bioRxiv and medRxiv
preprint servers using their API.
"""

from typing import List, Optional
import urllib.parse
import urllib.request
import json
from datetime import datetime

from base_fetcher import BaseFetcher
from models import PaperMetadata


class BiorxivFetcher(BaseFetcher):
    """
    Fetcher for bioRxiv and medRxiv papers.

    Uses the bioRxiv/medRxiv API to search and retrieve paper metadata.
    API documentation: https://api.biorxiv.org/
    """

    BASE_URL = "https://api.biorxiv.org/details"

    def __init__(self, server: str = "biorxiv"):
        """
        Initialize the bioRxiv/medRxiv fetcher.

        Args:
            server: Server name, either "biorxiv" or "medrxiv".
        """
        if server not in ["biorxiv", "medrxiv"]:
            raise ValueError("Server must be 'biorxiv' or 'medrxiv'")

        super().__init__(server)
        self.server = server

    def search(
        self,
        query: str,
        max_results: int = 100,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        **kwargs
    ) -> List[PaperMetadata]:
        """
        Search bioRxiv/medRxiv for papers.

        Note: The bioRxiv API doesn't support keyword search directly.
        This method fetches papers by date range and filters by query string.

        Args:
            query: Search query (will be matched against title and abstract).
            max_results: Maximum number of results to return.
            start_date: Start date for filtering (YYYY-MM-DD).
            end_date: End date for filtering (YYYY-MM-DD).
            **kwargs: Additional parameters.

        Returns:
            List of PaperMetadata objects.
        """
        self.validate_dates(start_date, end_date)

        # If no date range specified, use last 30 days
        if not start_date or not end_date:
            from datetime import timedelta
            end = datetime.now()
            start = end - timedelta(days=30)
            start_date = start.strftime("%Y-%m-%d")
            end_date = end.strftime("%Y-%m-%d")

        # Fetch papers by date range
        papers = self._fetch_by_date_range(start_date, end_date)

        # Filter by query string if provided
        if query:
            papers = self._filter_by_query(papers, query)

        # Limit results
        return papers[:max_results]

    def fetch_by_id(self, paper_id: str) -> Optional[PaperMetadata]:
        """
        Fetch a specific paper by its DOI.

        Args:
            paper_id: DOI of the paper.

        Returns:
            PaperMetadata object if found, None otherwise.
        """
        # Clean DOI (remove "doi:" or "https://doi.org/" prefix if present)
        clean_doi = paper_id.replace('doi:', '').replace('https://doi.org/', '').strip()

        # Construct URL for fetching by DOI
        url = f"{self.BASE_URL}/{self.server}/{clean_doi}"

        response = urllib.request.urlopen(url)
        data = json.loads(response.read().decode('utf-8'))

        if 'collection' in data and len(data['collection']) > 0:
            paper_data = data['collection'][0]
            return self._parse_paper_data(paper_data)

        return None

    def _fetch_by_date_range(
        self,
        start_date: str,
        end_date: str
    ) -> List[PaperMetadata]:
        """
        Fetch papers published within a date range.

        Args:
            start_date: Start date (YYYY-MM-DD).
            end_date: End date (YYYY-MM-DD).

        Returns:
            List of PaperMetadata objects.
        """
        # Construct URL for date range query
        url = f"{self.BASE_URL}/{self.server}/{start_date}/{end_date}"

        response = urllib.request.urlopen(url)
        data = json.loads(response.read().decode('utf-8'))

        papers = []
        if 'collection' in data:
            for paper_data in data['collection']:
                paper = self._parse_paper_data(paper_data)
                if paper:
                    papers.append(paper)

        return papers

    def _parse_paper_data(self, data: dict) -> Optional[PaperMetadata]:
        """
        Parse paper data from API response.

        Args:
            data: Dictionary containing paper data.

        Returns:
            PaperMetadata object or None if parsing fails.
        """
        title = self.clean_text(data.get('title'))
        if not title:
            return None

        # Extract authors
        authors = None
        author_str = data.get('authors')
        if author_str:
            # Authors are comma-separated
            authors = [a.strip() for a in author_str.split(';')]

        # Extract DOI
        doi = data.get('doi')

        # Extract abstract
        abstract = self.clean_text(data.get('abstract'))

        # Extract publication date
        publication_date = data.get('date')

        # Extract category
        categories = []
        category = data.get('category')
        if category:
            categories.append(category)

        # Construct URLs
        url = f"https://www.{self.server}.org/content/{doi}v{data.get('version', '1')}"
        pdf_url = f"{url}.full.pdf"

        return PaperMetadata(
            title=title,
            source=self.source_name,
            doi=doi,
            authors=authors,
            abstract=abstract,
            publication_date=publication_date,
            url=url,
            pdf_url=pdf_url,
            categories=categories if categories else None,
            license=data.get('license')
        )

    def _filter_by_query(
        self,
        papers: List[PaperMetadata],
        query: str
    ) -> List[PaperMetadata]:
        """
        Filter papers by matching query against title and abstract.

        Args:
            papers: List of papers to filter.
            query: Query string to match.

        Returns:
            Filtered list of papers.
        """
        query_lower = query.lower()
        filtered = []

        for paper in papers:
            # Search in title
            if paper.title and query_lower in paper.title.lower():
                filtered.append(paper)
                continue

            # Search in abstract
            if paper.abstract and query_lower in paper.abstract.lower():
                filtered.append(paper)
                continue

        return filtered
