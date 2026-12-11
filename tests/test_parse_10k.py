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


# Patterns seen in real filings: Microsoft repeats a bare "Item 7" page header on every page,
# and Walmart's cross-references ('see "Item 8. Financial Statements..."') start a new line.
REAL_WORLD_HTML = """
<p>Item 7. Management's Discussion and Analysis</p>
<p>Item 7</p><p>Overview of results for the year.</p>
<p>Item 7</p><p>Segment results improved.</p>
<p>As described in "</p><p>Item 8. Financial Statements and Supplementary Data</p>
<p>," revenue is recognised when control transfers.</p>
<p>Item 7</p><p>Liquidity remained strong.</p>
<p>Item 8. Financial Statements and Supplementary Data</p>
<p>Consolidated statements of operations.</p>
"""


def test_running_page_headers_and_cross_references_do_not_split_sections():
    sections = {s.item: s for s in parse_10k(REAL_WORLD_HTML)}
    mdna = sections["7"].text
    assert "Overview of results" in mdna
    assert "revenue is recognised" in mdna
    assert "Liquidity remained strong" in mdna
    assert sections["8"].text.startswith("Financial Statements")
    assert "Consolidated statements of operations" in sections["8"].text
