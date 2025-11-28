"""
PubMed fetcher implementation.

This module provides functionality to fetch papers from PubMed
using the NCBI E-utilities API.
"""

from typing import List, Optional, Dict
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
import time

from base_fetcher import BaseFetcher
from models import PaperMetadata


class PubmedFetcher(BaseFetcher):
    """
    Fetcher for PubMed papers.

    Uses the NCBI E-utilities API (ESearch and EFetch) to search and
    retrieve paper metadata.
    API documentation: https://www.ncbi.nlm.nih.gov/books/NBK25501/
    """

    ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

    def __init__(self, email: Optional[str] = None, api_key: Optional[str] = None):
        """
        Initialize the PubMed fetcher.

        Args:
            email: Email address for NCBI API (recommended).
            api_key: NCBI API key for higher rate limits (optional).
        """
        super().__init__("pubmed")
        self.email = email
        self.api_key = api_key

    def search(
        self,
        query: str,
        max_results: int = 100,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        **kwargs
    ) -> List[PaperMetadata]:
        """
        Search PubMed for papers matching the query.

        Args:
            query: Search query (supports PubMed query syntax).
            max_results: Maximum number of results to return.
            start_date: Start date for filtering (YYYY-MM-DD).
            end_date: End date for filtering (YYYY-MM-DD).
            **kwargs: Additional parameters.

        Returns:
            List of PaperMetadata objects.
        """
        self.validate_dates(start_date, end_date)

        # Add date range to query if specified
        if start_date or end_date:
            date_query = self._build_date_query(start_date, end_date)
            query = f"({query}) AND {date_query}"

        # Step 1: Search for PMIDs
        pmids = self._search_pubmed(query, max_results)

        if not pmids:
            return []

        # Step 2: Fetch details for each PMID
        papers = self._fetch_details(pmids)

        return papers

    def fetch_by_id(self, paper_id: str) -> Optional[PaperMetadata]:
        """
        Fetch a specific paper by its PMID.

        Args:
            paper_id: PubMed ID (PMID).

        Returns:
            PaperMetadata object if found, None otherwise.
        """
        papers = self._fetch_details([paper_id])
        return papers[0] if papers else None

    def _search_pubmed(self, query: str, max_results: int) -> List[str]:
        """
        Search PubMed and retrieve PMIDs.

        Args:
            query: Search query string.
            max_results: Maximum number of results.

        Returns:
            List of PMIDs.
        """
        params = {
            'db': 'pubmed',
            'term': query,
            'retmax': max_results,
            'retmode': 'xml'
        }

        if self.email:
            params['email'] = self.email
        if self.api_key:
            params['api_key'] = self.api_key

        url = f"{self.ESEARCH_URL}?{urllib.parse.urlencode(params)}"

        response = urllib.request.urlopen(url)
        xml_data = response.read().decode('utf-8')

        # Parse XML to extract PMIDs
        root = ET.fromstring(xml_data)
        pmids = [id_elem.text for id_elem in root.findall('.//Id')]

        return pmids

    def _fetch_details(self, pmids: List[str]) -> List[PaperMetadata]:
        """
        Fetch detailed metadata for a list of PMIDs.

        Args:
            pmids: List of PubMed IDs.

        Returns:
            List of PaperMetadata objects.
        """
        papers = []

        # Fetch in batches to avoid overwhelming the API
        batch_size = 100
        for i in range(0, len(pmids), batch_size):
            batch = pmids[i:i + batch_size]

            params = {
                'db': 'pubmed',
                'id': ','.join(batch),
                'retmode': 'xml'
            }

            if self.email:
                params['email'] = self.email
            if self.api_key:
                params['api_key'] = self.api_key

            url = f"{self.EFETCH_URL}?{urllib.parse.urlencode(params)}"

            response = urllib.request.urlopen(url)
            xml_data = response.read().decode('utf-8')

            # Parse the batch
            batch_papers = self._parse_pubmed_response(xml_data)
            papers.extend(batch_papers)

            # Rate limiting (be nice to NCBI servers)
            if i + batch_size < len(pmids):
                time.sleep(0.34)  # ~3 requests per second without API key

        return papers

    def _parse_pubmed_response(self, xml_data: str) -> List[PaperMetadata]:
        """
        Parse XML response from PubMed EFetch.

        Args:
            xml_data: XML string from PubMed API.

        Returns:
            List of PaperMetadata objects.
        """
        root = ET.fromstring(xml_data)
        papers = []

        for article in root.findall('.//PubmedArticle'):
            paper = self._extract_paper_metadata(article)
            if paper:
                papers.append(paper)

        return papers

    def _extract_paper_metadata(self, article: ET.Element) -> Optional[PaperMetadata]:
        """
        Extract metadata from a single PubMed article.

        Args:
            article: XML article element.

        Returns:
            PaperMetadata object or None if extraction fails.
        """
        medline = article.find('.//MedlineCitation')
        if medline is None:
            return None

        # Extract PMID
        pmid_elem = medline.find('.//PMID')
        pmid = pmid_elem.text if pmid_elem is not None else None

        # Extract article data
        article_elem = medline.find('.//Article')
        if article_elem is None:
            return None

        # Extract title
        title_elem = article_elem.find('.//ArticleTitle')
        title = self.clean_text(title_elem.text) if title_elem is not None else None

        if not title:
            return None

        # Extract abstract
        abstract_elem = article_elem.find('.//Abstract/AbstractText')
        abstract = self.clean_text(abstract_elem.text) if abstract_elem is not None else None

        # Extract authors
        authors = []
        author_list = article_elem.find('.//AuthorList')
        if author_list is not None:
            for author in author_list.findall('.//Author'):
                last_name = author.find('.//LastName')
                fore_name = author.find('.//ForeName')
                if last_name is not None:
                    name = last_name.text
                    if fore_name is not None:
                        name = f"{fore_name.text} {name}"
                    authors.append(name)

        # Extract journal information
        journal_elem = article_elem.find('.//Journal')
        journal_name = None
        volume = None
        issue = None
        if journal_elem is not None:
            title_elem = journal_elem.find('.//Title')
            journal_name = title_elem.text if title_elem is not None else None

            issue_elem = journal_elem.find('.//JournalIssue')
            if issue_elem is not None:
                vol_elem = issue_elem.find('.//Volume')
                volume = vol_elem.text if vol_elem is not None else None

                iss_elem = issue_elem.find('.//Issue')
                issue = iss_elem.text if iss_elem is not None else None

        # Extract publication date
        pub_date_elem = article_elem.find('.//Journal/JournalIssue/PubDate')
        publication_date = self._parse_pubmed_date(pub_date_elem)

        # Extract pagination
        pages_elem = article_elem.find('.//Pagination/MedlinePgn')
        pages = pages_elem.text if pages_elem is not None else None

        # Extract DOI
        doi = None
        for article_id in article.findall('.//ArticleId'):
            if article_id.get('IdType') == 'doi':
                doi = article_id.text
                break

        # Extract PMC ID
        pmcid = None
        for article_id in article.findall('.//ArticleId'):
            if article_id.get('IdType') == 'pmc':
                pmcid = article_id.text
                break

        # Extract MeSH terms
        mesh_terms = []
        mesh_list = medline.find('.//MeshHeadingList')
        if mesh_list is not None:
            for mesh in mesh_list.findall('.//MeshHeading'):
                descriptor = mesh.find('.//DescriptorName')
                if descriptor is not None:
                    mesh_terms.append(descriptor.text)

        # Extract keywords
        keywords = []
        keyword_list = medline.find('.//KeywordList')
        if keyword_list is not None:
            for keyword in keyword_list.findall('.//Keyword'):
                if keyword.text:
                    keywords.append(keyword.text)

        # Construct URLs
        url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None
        pdf_url = None
        if pmcid:
            pdf_url = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmcid}/pdf/"

        return PaperMetadata(
            title=title,
            source=self.source_name,
            doi=doi,
            pmid=pmid,
            pmcid=pmcid,
            authors=authors if authors else None,
            abstract=abstract,
            publication_date=publication_date,
            published_in=journal_name,
            volume=volume,
            issue=issue,
            pages=pages,
            url=url,
            pdf_url=pdf_url,
            mesh_terms=mesh_terms if mesh_terms else None,
            keywords=keywords if keywords else None
        )

    def _parse_pubmed_date(self, date_elem: Optional[ET.Element]) -> Optional[str]:
        """
        Parse PubMed date element to ISO format.

        Args:
            date_elem: PubMed date XML element.

        Returns:
            Date string in ISO format (YYYY-MM-DD) or None.
        """
        if date_elem is None:
            return None

        year_elem = date_elem.find('.//Year')
        month_elem = date_elem.find('.//Month')
        day_elem = date_elem.find('.//Day')

        if year_elem is None:
            return None

        year = year_elem.text
        month = month_elem.text if month_elem is not None else "01"
        day = day_elem.text if day_elem is not None else "01"

        # Convert month name to number if necessary
        month_map = {
            'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
            'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
            'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
        }
        if month in month_map:
            month = month_map[month]
        elif len(month) == 1:
            month = f"0{month}"

        return f"{year}-{month}-{day}"

    def _build_date_query(
        self,
        start_date: Optional[str],
        end_date: Optional[str]
    ) -> str:
        """
        Build PubMed date query string.

        Args:
            start_date: Start date (YYYY-MM-DD).
            end_date: End date (YYYY-MM-DD).

        Returns:
            PubMed date query string.
        """
        start = start_date.replace('-', '/') if start_date else ""
        end = end_date.replace('-', '/') if end_date else ""

        if start and end:
            return f"{start}:{end}[PDAT]"
        elif start:
            return f"{start}:3000/12/31[PDAT]"
        elif end:
            return f"1900/01/01:{end}[PDAT]"

        return ""
