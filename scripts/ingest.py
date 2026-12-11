"""Download, parse and chunk 10-K filings and XBRL facts into JSONL files under DATA_DIR.

Usage:
    python scripts/ingest.py                    # default ~20 companies, FY2021-2025
    python scripts/ingest.py --tickers AAPL MSFT --years 2023 2024
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict

from filings_rag.config import DEFAULT_FISCAL_YEARS, DEFAULT_TICKERS, Settings
from filings_rag.ingest.chunk import chunk_filing
from filings_rag.ingest.edgar import EdgarClient, EdgarError
from filings_rag.ingest.parse_10k import parse_10k

log = logging.getLogger("ingest")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickers", nargs="+", default=list(DEFAULT_TICKERS))
    parser.add_argument("--years", nargs="+", type=int, default=list(DEFAULT_FISCAL_YEARS))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    settings = Settings()
    client = EdgarClient(
        settings.sec_user_agent, settings.cache_dir, settings.sec_max_requests_per_second
    )
    chunks_dir = settings.data_dir / "chunks"
    facts_dir = settings.data_dir / "facts"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    facts_dir.mkdir(parents=True, exist_ok=True)

    for ticker in args.tickers:
        try:
            company = client.company(ticker)
            filings = client.list_filings(company, set(args.years))
        except EdgarError as exc:
            log.error("%s: %s", ticker, exc)
            continue
        missing = set(args.years) - {f.fiscal_year for f in filings}
        if missing:
            log.warning("%s: no 10-K found for fiscal years %s", ticker, sorted(missing))

        for filing in filings:
            sections = parse_10k(client.download_filing(filing))
            mdna = next((s for s in sections if s.item == "7"), None)
            if mdna is None or len(mdna.text) < 5000:
                # Some filers (for example JPMorgan) publish the annual report with a
                # cross-reference index instead of the standard Item layout.
                log.warning(
                    "%s FY%s: Item 7 missing or very short; non-standard layout?",
                    ticker,
                    filing.fiscal_year,
                )
            chunks = chunk_filing(filing, sections)
            out = chunks_dir / f"{ticker}_FY{filing.fiscal_year}.jsonl"
            with out.open("w") as fh:
                for chunk in chunks:
                    fh.write(json.dumps(chunk.to_dict()) + "\n")
            log.info(
                "%s FY%s: %d sections, %d chunks",
                ticker,
                filing.fiscal_year,
                len(sections),
                len(chunks),
            )

        facts = client.company_facts(company)
        with (facts_dir / f"{ticker}.jsonl").open("w") as fh:
            for fact in facts:
                fh.write(json.dumps(asdict(fact), default=str) + "\n")
        log.info("%s: %d XBRL facts", ticker, len(facts))


if __name__ == "__main__":
    main()
