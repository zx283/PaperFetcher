#!/usr/bin/env python3
"""
Paper fetcher - Fetch papers from a platform by date.

Usage:
    python main.py <platform> <date>

Arguments:
    platform: arxiv, pubmed, biorxiv, or medrxiv
    date: YYYY-MM-DD format

Output:
    Saves all papers to: output/<platform>_<date>.jsonl
"""

import sys
from datetime import datetime
from pathlib import Path

from arxiv_fetcher import ArxivFetcher
from pubmed_fetcher import PubmedFetcher
from biorxiv_fetcher import BiorxivFetcher
from utils import save_to_jsonl


def validate_date(date_str):
    """Validate date format YYYY-MM-DD."""
    datetime.strptime(date_str, "%Y-%m-%d")
    return date_str


def main():
    if len(sys.argv) != 3:
        print("Usage: python main.py <platform> <date>")
        print("Platform: arxiv, pubmed, biorxiv, medrxiv")
        print("Date: YYYY-MM-DD")
        print("\nExample: python main.py arxiv 2024-01-15")
        sys.exit(1)

    platform = sys.argv[1].lower()
    date = sys.argv[2]

    # Validate inputs
    valid_platforms = ["arxiv", "pubmed", "biorxiv", "medrxiv"]
    if platform not in valid_platforms:
        print(f"Error: Invalid platform '{platform}'")
        print(f"Valid platforms: {', '.join(valid_platforms)}")
        sys.exit(1)

    validate_date(date)

    # Initialize fetcher
    print(f"\nFetching papers from {platform} for {date}")
    print("-" * 60)

    if platform == "arxiv":
        fetcher = ArxivFetcher()
        # For arXiv, use a broad search that matches many papers
        # Searching for common terms to capture papers from the specified date
        papers = fetcher.search(
            query="all:learning OR all:network OR all:model OR all:method",
            max_results=2000,
            start_date=date,
            end_date=date
        )
    elif platform == "pubmed":
        fetcher = PubmedFetcher()
        # For PubMed, use a broad search term
        papers = fetcher.search(
            query="*",
            max_results=10000,
            start_date=date,
            end_date=date
        )
    elif platform == "biorxiv":
        fetcher = BiorxivFetcher(server="biorxiv")
        papers = fetcher._fetch_by_date_range(date, date)
    elif platform == "medrxiv":
        fetcher = BiorxivFetcher(server="medrxiv")
        papers = fetcher._fetch_by_date_range(date, date)

    print(f"Retrieved {len(papers)} papers")

    # Save to JSONL
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / f"{platform}_{date}.jsonl"

    count = save_to_jsonl(papers, str(output_file))
    print(f"Saved {count} papers to {output_file}")
    print("-" * 60)


if __name__ == "__main__":
    main()
