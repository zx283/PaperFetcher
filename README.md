# Paper Fetching Pipeline

Fetch academic papers from open-source platforms by date.

## Supported Platforms

- **arxiv** - Preprint repository
- **pubmed** - Biomedical literature database
- **biorxiv** - Biology preprint server
- **medrxiv** - Health sciences preprint server

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py <platform> <date>
```

**Arguments:**
- `platform`: arxiv, pubmed, biorxiv, or medrxiv
- `date`: YYYY-MM-DD format

**Example:**
```bash
python main.py arxiv 2024-01-15
```

**Output:**
- Creates `output/` directory
- Saves papers to `output/<platform>_<date>.jsonl`

## Output Format

Each line in the JSONL file is a JSON object with paper metadata:

```json
{
  "title": "Paper Title",
  "source": "arxiv",
  "doi": "10.1234/example",
  "arxiv_id": "2101.12345",
  "pmid": null,
  "pmcid": null,
  "authors": ["Author One", "Author Two"],
  "abstract": "Paper abstract...",
  "publication_date": "2024-01-15",
  "url": "https://arxiv.org/abs/2101.12345",
  "pdf_url": "https://arxiv.org/pdf/2101.12345.pdf",
  "categories": ["cs.LG", "cs.AI"],
  "keywords": ["machine learning"],
  "mesh_terms": null,
  "published_in": null,
  "volume": null,
  "issue": null,
  "pages": null,
  "fetch_timestamp": "2024-01-20T10:30:00"
}
```

## Reference

Inspired by [paperscraper](https://github.com/jannisborn/paperscraper)
