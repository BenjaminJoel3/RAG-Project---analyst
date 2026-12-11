from pathlib import Path

from filings_rag.ingest.parse_10k import TABLE_START, html_to_text, parse_10k

HTML = (Path(__file__).parent / "fixtures" / "sample_10k.html").read_text()


def test_hidden_xbrl_header_is_removed():
    assert "HIDDEN-XBRL" not in html_to_text(HTML)


def test_items_are_found_in_order_and_toc_is_skipped():
    sections = parse_10k(HTML)
    assert [s.item for s in sections] == ["1", "1A", "7", "7A", "8", "10"]
    business = next(s for s in sections if s.item == "1")
    assert "designs and sells widgets" in business.text
    assert business.title == "Business"


def test_item_10_is_not_read_as_item_1():
    sections = {s.item: s for s in parse_10k(HTML)}
    assert "proxy statement" in sections["10"].text
    assert "proxy statement" not in sections["1"].text


def test_financial_table_becomes_markdown_with_split_cells_merged():
    mdna = next(s for s in parse_10k(HTML) if s.item == "7")
    assert TABLE_START in mdna.text
    assert "| Net sales | 1,250 | 1,157 |" in mdna.text
    assert "| Cost of sales | (700) | (660) |" in mdna.text
