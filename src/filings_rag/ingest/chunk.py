"""Split 10-K sections into retrieval chunks.

Text is packed paragraph by paragraph up to a size limit. Each table becomes exactly one
chunk, whatever its size, because half a table loses the row and column labels that give
its numbers meaning. Every chunk carries the metadata needed to filter and cite it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from filings_rag.ingest.edgar import Filing
from filings_rag.ingest.parse_10k import TABLE_END, TABLE_START, Section


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    ticker: str
    company_name: str
    fiscal_year: int
    form: str
    accession_number: str
    source_url: str
    item: str
    item_title: str
    kind: str  # "text" or "table"
    text: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _blocks(section_text: str) -> list[tuple[str, str]]:
    """(kind, text) blocks: each table whole, text split on blank lines."""
    blocks: list[tuple[str, str]] = []
    rest = section_text
    while TABLE_START in rest:
        before, _, after = rest.partition(TABLE_START)
        table, _, rest = after.partition(TABLE_END)
        blocks += [("text", p.strip()) for p in before.split("\n\n") if p.strip()]
        if table.strip():
            blocks.append(("table", table.strip()))
    blocks += [("text", p.strip()) for p in rest.split("\n\n") if p.strip()]
    return blocks


def chunk_section(section: Section, max_chars: int = 3000) -> list[tuple[str, str]]:
    """(kind, text) chunks for one section."""
    chunks: list[tuple[str, str]] = []
    buffer: list[str] = []
    size = 0

    def flush() -> None:
        nonlocal buffer, size
        if buffer:
            chunks.append(("text", "\n\n".join(buffer)))
        buffer, size = [], 0

    for kind, text in _blocks(section.text):
        if kind == "table":
            flush()
            chunks.append(("table", text))
            continue
        if size + len(text) > max_chars:
            flush()
        # A single paragraph longer than the limit is split on sentence ends.
        while len(text) > max_chars:
            cut = text.rfind(". ", 0, max_chars) + 1 or max_chars
            chunks.append(("text", text[:cut].strip()))
            text = text[cut:].strip()
        buffer.append(text)
        size += len(text)
    flush()
    return chunks


def chunk_filing(filing: Filing, sections: list[Section], max_chars: int = 3000) -> list[Chunk]:
    out: list[Chunk] = []
    for section in sections:
        for index, (kind, text) in enumerate(chunk_section(section, max_chars)):
            out.append(
                Chunk(
                    chunk_id=f"{filing.accession_number}:{section.item}:{index:04d}",
                    ticker=filing.company.ticker,
                    company_name=filing.company.name,
                    fiscal_year=filing.fiscal_year,
                    form=filing.form,
                    accession_number=filing.accession_number,
                    source_url=filing.url,
                    item=section.item,
                    item_title=section.title,
                    kind=kind,
                    text=text,
                )
            )
    return out
