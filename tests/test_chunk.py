from datetime import date
from pathlib import Path

from filings_rag.ingest.chunk import chunk_filing, chunk_section
from filings_rag.ingest.edgar import Company, Filing
from filings_rag.ingest.parse_10k import Section, parse_10k

HTML = (Path(__file__).parent / "fixtures" / "sample_10k.html").read_text()
FILING = Filing(
    company=Company(cik=123, ticker="EXM", name="Example Corp"),
    form="10-K",
    accession_number="0000000123-24-000010",
    filing_date=date(2024, 11, 1),
    report_date=date(2024, 9, 28),
    primary_document="exm-20240928.htm",
)


def test_tables_are_their_own_chunk_and_never_split():
    chunks = chunk_filing(FILING, parse_10k(HTML), max_chars=40)
    tables = [c for c in chunks if c.kind == "table"]
    assert len(tables) == 1
    assert "Net sales" in tables[0].text and "Cost of sales" in tables[0].text


def test_chunks_carry_citation_metadata():
    chunk = chunk_filing(FILING, parse_10k(HTML))[0]
    assert chunk.ticker == "EXM"
    assert chunk.fiscal_year == 2024
    assert chunk.source_url.endswith("/123/000000012324000010/exm-20240928.htm")
    assert chunk.chunk_id.startswith("0000000123-24-000010:1:")


def test_long_paragraph_is_split_on_sentence_ends():
    text = " ".join(f"Sentence number {i} is here." for i in range(50))
    chunks = chunk_section(Section("1A", "Risk Factors", text), max_chars=200)
    assert all(len(t) <= 200 for _, t in chunks)
    assert all(t.endswith(".") for _, t in chunks)
    assert " ".join(t for _, t in chunks).count("Sentence number") == 50
