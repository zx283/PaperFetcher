"""
arXiv fetcher implementation.

This module provides functionality to fetch papers from arXiv.org
using their official API.
"""

from typing import List, Optional
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

from base_fetcher import BaseFetcher
from models import PaperMetadata


class ArxivFetcher(BaseFetcher):
    """
    Fetcher for arXiv papers.

    Uses the arXiv API v1 to search and retrieve paper metadata.
    API documentation: https://arxiv.org/help/api/
    """

    BASE_URL = "http://export.arxiv.org/api/query"
    NAMESPACE = {'atom': 'http://www.w3.org/2005/Atom',
                 'arxiv': 'http://arxiv.org/schemas/atom'}

    def __init__(self):
        """Initialize the arXiv fetcher."""
        super().__init__("arxiv")

    def search(
        self,
        query: str,
        max_results: int = 100,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        **kwargs
    ) -> List[PaperMetadata]:
        """
        Search arXiv for papers matching the query.

        Args:
            query: Search query (supports arXiv query syntax).
            max_results: Maximum number of results to return.
            start_date: Start date for filtering (YYYY-MM-DD).
            end_date: End date for filtering (YYYY-MM-DD).
            **kwargs: Additional parameters like 'sort_by' and 'sort_order'.

        Returns:
            List of PaperMetadata objects.
        """
        self.validate_dates(start_date, end_date)

        # Build query parameters
        params = {
            'search_query': query,
            'start': kwargs.get('start', 0),
            'max_results': max_results,
            'sortBy': kwargs.get('sort_by', 'submittedDate'),
            'sortOrder': kwargs.get('sort_order', 'descending')
        }

        # Construct URL
        url = f"{self.BASE_URL}?{urllib.parse.urlencode(params)}"

        # Fetch data from arXiv API
        response = urllib.request.urlopen(url)
        xml_data = response.read().decode('utf-8')

        # Parse XML response
        papers = self._parse_arxiv_response(xml_data)

        # Filter by date if specified
        if start_date or end_date:
            papers = self._filter_by_date(papers, start_date, end_date)

        return papers

    def fetch_by_id(self, paper_id: str) -> Optional[PaperMetadata]:
        """
        Fetch a specific paper by its arXiv ID.

        Args:
            paper_id: arXiv ID (e.g., "2101.12345" or "arXiv:2101.12345").

        Returns:
            PaperMetadata object if found, None otherwise.
        """
        # Clean the ID (remove "arXiv:" prefix if present)
        clean_id = paper_id.replace('arXiv:', '').strip()

        # Search by ID
        query = f"id:{clean_id}"
        results = self.search(query, max_results=1)

        return results[0] if results else None

    def _parse_arxiv_response(self, xml_data: str) -> List[PaperMetadata]:
        """
        Parse XML response from arXiv API.

        Args:
            xml_data: XML string from arXiv API.

        Returns:
            List of PaperMetadata objects.
        """
        root = ET.fromstring(xml_data)
        papers = []

        # Iterate through all entry elements
        for entry in root.findall('atom:entry', self.NAMESPACE):
            paper = self._extract_paper_metadata(entry)
            if paper:
                papers.append(paper)

        return papers

    def _extract_paper_metadata(self, entry: ET.Element) -> Optional[PaperMetadata]:
        """
        Extract metadata from a single arXiv entry.

        Args:
            entry: XML entry element.

        Returns:
            PaperMetadata object or None if extraction fails.
        """
        # Extract basic information
        title_elem = entry.find('atom:title', self.NAMESPACE)
        title = self.clean_text(title_elem.text) if title_elem is not None else None

        if not title:
            return None

        # Extract arXiv ID
        id_elem = entry.find('atom:id', self.NAMESPACE)
        arxiv_url = id_elem.text if id_elem is not None else None
        arxiv_id = arxiv_url.split('/')[-1] if arxiv_url else None

        # Extract authors
        authors = []
        for author in entry.findall('atom:author', self.NAMESPACE):
            name_elem = author.find('atom:name', self.NAMESPACE)
            if name_elem is not None:
                authors.append(name_elem.text)

        # Extract abstract
        summary_elem = entry.find('atom:summary', self.NAMESPACE)
        abstract = self.clean_text(summary_elem.text) if summary_elem is not None else None

        # Extract publication date
        published_elem = entry.find('atom:published', self.NAMESPACE)
        publication_date = published_elem.text if published_elem is not None else None

        # Extract categories
        categories = []
        for category in entry.findall('atom:category', self.NAMESPACE):
            term = category.get('term')
            if term:
                categories.append(term)

        # Extract DOI if available
        doi = None
        doi_elem = entry.find('arxiv:doi', self.NAMESPACE)
        if doi_elem is not None:
            doi = doi_elem.text

        # Extract URLs
        pdf_url = None
        html_url = arxiv_url
        for link in entry.findall('atom:link', self.NAMESPACE):
            if link.get('title') == 'pdf':
                pdf_url = link.get('href')

        # Create and return PaperMetadata object
        return PaperMetadata(
            title=title,
            source=self.source_name,
            doi=doi,
            arxiv_id=arxiv_id,
            authors=authors if authors else None,
            abstract=abstract,
            publication_date=publication_date,
            url=html_url,
            pdf_url=pdf_url,
            categories=categories if categories else None
        )

    def _filter_by_date(
        self,
        papers: List[PaperMetadata],
        start_date: Optional[str],
        end_date: Optional[str]
    ) -> List[PaperMetadata]:
        """
        Filter papers by publication date.

        Args:
            papers: List of papers to filter.
            start_date: Start date (YYYY-MM-DD).
            end_date: End date (YYYY-MM-DD).

        Returns:
            Filtered list of papers.
        """
        filtered = []

        for paper in papers:
            if paper.publication_date:
                # Parse the publication date (arXiv format: YYYY-MM-DDTHH:MM:SSZ)
                pub_date = datetime.fromisoformat(
                    paper.publication_date.replace('Z', '+00:00')
                ).date()

                # Check against start_date
                if start_date:
                    start = datetime.strptime(start_date, "%Y-%m-%d").date()
                    if pub_date < start:
                        continue

                # Check against end_date
                if end_date:
                    end = datetime.strptime(end_date, "%Y-%m-%d").date()
                    if pub_date > end:
                        continue

                filtered.append(paper)
            else:
                # Include papers without dates if no filtering is required
                filtered.append(paper)

        return filtered
