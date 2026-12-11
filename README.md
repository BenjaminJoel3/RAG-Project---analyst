# Financial filings analyst

A retrieval-augmented generation (RAG) assistant that answers analyst questions about large US
public companies from their SEC 10-K filings, with exact figures, citations to the filing
section, and refusals when the filings don't say.

> "How did Microsoft's cloud revenue growth change between FY2023 and FY2024, and what reasons
> does management give?"

The assistant answers from the filings only: figures come from SEC XBRL data or a deterministic
calculator, text comes from retrieved filing sections, and an output guard rejects any number
that is not grounded in a source. It never gives investment advice.

## Why this project

Analysts spend hours paging through 100 to 300 page annual reports to find one figure, compare
it across years or peers, or summarise a risk disclosure. This project shows how to build that
assistant to a professional standard:

- **A testable spec** with measurable success criteria ([docs/spec.md](docs/spec.md)).
- **RAG over long documents with tables**, split by 10-K Item and filtered by company and year.
- **Agentic tool use**: Claude plans multi-step questions and calls search, facts and calculator tools.
- **Evaluation** against a golden dataset, with numeric gold answers from SEC XBRL data and CI gates.
- **Security, governance and cost controls**: injection defences, no-advice guard, audit log,
  per-question cost tracking.

## Status

| Stage | What | Status |
| --- | --- | --- |
| 1 | EDGAR ingestion: filing lists, 10-K download, section parsing, chunking, XBRL facts | In progress |
| 2 | Baseline RAG and eval harness | Planned |
| 3 | Better retrieval: hybrid search, reranker | Planned |
| 4 | Agentic tools and numeric grounding guard | Planned |
| 5 | Security, governance and cost controls | Planned |
| 6 | API, UI, CI eval gates, deployed demo | Planned |

## Architecture

```text
SEC EDGAR ──> parse by 10-K Item ──> chunk (tables kept whole) ──> embed ──> Postgres (pgvector + full-text + XBRL facts)

question ──> input guard ──> Claude (plans, calls tools) ──> output guard ──> answer with citations
                                  │
                 search_filings · get_facts · calculate
```

## Getting started

Requires Python 3.11+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env        # then set SEC_USER_AGENT to "<project name> <your email>"
pytest                      # unit tests, no network needed
python scripts/ingest.py --tickers AAPL MSFT --years 2023 2024
```

Ingestion writes to `data/` (git-ignored): `data/chunks/<TICKER>_FY<year>.jsonl` with one
retrieval chunk per line, and `data/facts/<TICKER>.jsonl` with every XBRL value reported in 10-Ks.

### Data source and fair access

All data comes from [SEC EDGAR](https://www.sec.gov/edgar), which is free to use. The client
follows the SEC [fair access policy](https://www.sec.gov/os/accessing-edgar-data): it sends a
declared User-Agent with a contact email, stays below 10 requests per second, and caches every
response so each file is downloaded once.

## Repository layout

```text
docs/              spec, decisions, model card and data sheet (later stages)
src/filings_rag/
  ingest/          EDGAR client, 10-K parser, chunker
scripts/           command-line entry points
evals/             golden dataset and harness (stage 2)
tests/             unit tests and HTML fixtures
```

## Disclaimer

Answers are based on SEC filings and are not investment advice.
