"""
Utility functions for the paper fetching pipeline.

This module provides helper functions for saving data to JSONL files,
logging, and other common operations.
"""

import json
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime

from models import PaperMetadata


def save_to_jsonl(
    papers: List[PaperMetadata],
    output_file: str,
    append: bool = False
) -> int:
    """
    Save papers to a JSONL file.

    Each paper is saved as a JSON object on a separate line.

    Args:
        papers: List of PaperMetadata objects to save.
        output_file: Path to output JSONL file.
        append: If True, append to existing file; otherwise overwrite.

    Returns:
        Number of papers saved.
    """
    mode = 'a' if append else 'w'

    # Ensure output directory exists
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(output_file, mode, encoding='utf-8') as f:
        for paper in papers:
            json_line = json.dumps(paper.to_dict(), ensure_ascii=False)
            f.write(json_line + '\n')
            count += 1

    return count


def load_from_jsonl(input_file: str) -> List[PaperMetadata]:
    """
    Load papers from a JSONL file.

    Args:
        input_file: Path to input JSONL file.

    Returns:
        List of PaperMetadata objects.
    """
    papers = []

    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                data = json.loads(line)
                paper = PaperMetadata.from_dict(data)
                papers.append(paper)

    return papers


def deduplicate_papers(
    papers: List[PaperMetadata],
    key: str = 'title'
) -> List[PaperMetadata]:
    """
    Remove duplicate papers based on a specified key.

    Args:
        papers: List of papers to deduplicate.
        key: Attribute to use for deduplication (e.g., 'title', 'doi').

    Returns:
        List of unique papers.
    """
    seen = set()
    unique_papers = []

    for paper in papers:
        value = getattr(paper, key, None)

        if value and value not in seen:
            seen.add(value)
            unique_papers.append(paper)
        elif not value:
            # Keep papers without the key attribute
            unique_papers.append(paper)

    return unique_papers


def merge_jsonl_files(
    input_files: List[str],
    output_file: str,
    deduplicate: bool = True
) -> int:
    """
    Merge multiple JSONL files into one.

    Args:
        input_files: List of input JSONL file paths.
        output_file: Path to output merged JSONL file.
        deduplicate: If True, remove duplicate papers by title.

    Returns:
        Number of papers in merged file.
    """
    all_papers = []

    # Load all papers from input files
    for input_file in input_files:
        if Path(input_file).exists():
            papers = load_from_jsonl(input_file)
            all_papers.extend(papers)

    # Deduplicate if requested
    if deduplicate:
        all_papers = deduplicate_papers(all_papers)

    # Save merged papers
    count = save_to_jsonl(all_papers, output_file, append=False)

    return count


def create_summary_report(papers: List[PaperMetadata]) -> Dict[str, Any]:
    """
    Create a summary report of fetched papers.

    Args:
        papers: List of papers to summarize.

    Returns:
        Dictionary containing summary statistics.
    """
    if not papers:
        return {
            'total_papers': 0,
            'sources': {},
            'date_range': None,
            'papers_with_doi': 0,
            'papers_with_abstract': 0
        }

    # Count papers by source
    sources = {}
    for paper in papers:
        source = paper.source
        sources[source] = sources.get(source, 0) + 1

    # Find date range
    dates = [p.publication_date for p in papers if p.publication_date]
    date_range = None
    if dates:
        sorted_dates = sorted(dates)
        date_range = {
            'earliest': sorted_dates[0],
            'latest': sorted_dates[-1]
        }

    # Count papers with DOI and abstract
    papers_with_doi = sum(1 for p in papers if p.doi)
    papers_with_abstract = sum(1 for p in papers if p.abstract)

    return {
        'total_papers': len(papers),
        'sources': sources,
        'date_range': date_range,
        'papers_with_doi': papers_with_doi,
        'papers_with_abstract': papers_with_abstract,
        'coverage': {
            'doi_coverage': f"{papers_with_doi / len(papers) * 100:.1f}%",
            'abstract_coverage': f"{papers_with_abstract / len(papers) * 100:.1f}%"
        }
    }


def print_summary_report(report: Dict[str, Any]) -> None:
    """
    Print a formatted summary report.

    Args:
        report: Summary report dictionary from create_summary_report.
    """
    print("\n" + "=" * 60)
    print("PAPER FETCHING SUMMARY")
    print("=" * 60)

    print(f"\nTotal Papers: {report['total_papers']}")

    if report['sources']:
        print("\nPapers by Source:")
        for source, count in report['sources'].items():
            print(f"  - {source}: {count}")

    if report['date_range']:
        print("\nDate Range:")
        print(f"  - Earliest: {report['date_range']['earliest']}")
        print(f"  - Latest: {report['date_range']['latest']}")

    if report.get('coverage'):
        print("\nMetadata Coverage:")
        print(f"  - DOI: {report['coverage']['doi_coverage']}")
        print(f"  - Abstract: {report['coverage']['abstract_coverage']}")

    print("\n" + "=" * 60 + "\n")


def generate_output_filename(
    query: str,
    source: str = "all",
    timestamp: bool = True
) -> str:
    """
    Generate a standardized output filename.

    Args:
        query: Search query string.
        source: Source name (e.g., "arxiv", "pubmed", "all").
        timestamp: If True, include timestamp in filename.

    Returns:
        Generated filename string.
    """
    # Clean query for filename (remove special characters)
    clean_query = "".join(c if c.isalnum() else "_" for c in query)
    clean_query = clean_query[:50]  # Limit length

    # Build filename
    parts = [source, clean_query]

    if timestamp:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        parts.append(ts)

    filename = "_".join(parts) + ".jsonl"

    return filename
