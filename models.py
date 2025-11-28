"""
Data models for paper metadata.

This module defines the structure for storing paper metadata
collected from various academic sources.
"""

from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class PaperMetadata:
    """
    Comprehensive metadata structure for academic papers.

    This dataclass stores all available metadata fields that can be
    collected from various sources like arXiv, PubMed, bioRxiv, etc.
    """

    # Essential identifiers
    title: str
    source: str  # e.g., "arxiv", "pubmed", "biorxiv"

    # Optional identifiers
    doi: Optional[str] = None
    arxiv_id: Optional[str] = None
    pmid: Optional[str] = None  # PubMed ID
    pmcid: Optional[str] = None  # PubMed Central ID

    # Authors and affiliations
    authors: Optional[List[str]] = None
    author_affiliations: Optional[Dict[str, List[str]]] = None

    # Publication details
    abstract: Optional[str] = None
    publication_date: Optional[str] = None
    published_in: Optional[str] = None  # Journal/venue name
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None

    # URLs and access
    url: Optional[str] = None
    pdf_url: Optional[str] = None
    html_url: Optional[str] = None

    # Categories and keywords
    categories: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    mesh_terms: Optional[List[str]] = None  # Medical Subject Headings for PubMed

    # Metrics and impact
    citation_count: Optional[int] = None
    journal_impact_factor: Optional[float] = None

    # Additional metadata
    language: Optional[str] = None
    license: Optional[str] = None
    funding_info: Optional[List[str]] = None

    # System metadata
    fetch_timestamp: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the metadata to a dictionary.

        Returns:
            Dictionary representation of the metadata.
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PaperMetadata':
        """
        Create a PaperMetadata instance from a dictionary.

        Args:
            data: Dictionary containing paper metadata.

        Returns:
            PaperMetadata instance.
        """
        return cls(**data)

    def __post_init__(self):
        """Set fetch timestamp if not provided."""
        if self.fetch_timestamp is None:
            self.fetch_timestamp = datetime.utcnow().isoformat()
