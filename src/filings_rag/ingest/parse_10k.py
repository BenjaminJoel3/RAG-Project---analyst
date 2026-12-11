"""Turn a 10-K HTML document into sections (one per Item) with tables kept as Markdown.

10-K filings follow a fixed outline (Item 1 Business, Item 1A Risk Factors, Item 7 MD&A,
Item 8 Financial Statements...). Splitting on it lets retrieval filter by section and lets
answers cite "Apple 10-K FY2024, Item 7".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag

ITEM_TITLES: dict[str, str] = {
    "1": "Business",
    "1A": "Risk Factors",
    "1B": "Unresolved Staff Comments",
    "1C": "Cybersecurity",
    "2": "Properties",
    "3": "Legal Proceedings",
    "4": "Mine Safety Disclosures",
    "5": "Market for Registrant's Common Equity",
    "6": "Reserved",
    "7": "Management's Discussion and Analysis",
    "7A": "Quantitative and Qualitative Disclosures About Market Risk",
    "8": "Financial Statements and Supplementary Data",
    "9": "Changes in and Disagreements with Accountants",
    "9A": "Controls and Procedures",
    "9B": "Other Information",
    "9C": "Disclosure Regarding Foreign Jurisdictions that Prevent Inspections",
    "10": "Directors, Executive Officers and Corporate Governance",
    "11": "Executive Compensation",
    "12": "Security Ownership",
    "13": "Certain Relationships and Related Transactions",
    "14": "Principal Accountant Fees and Services",
    "15": "Exhibits and Financial Statement Schedules",
    "16": "Form 10-K Summary",
}
ITEM_ORDER = list(ITEM_TITLES)

TABLE_START = "<<TABLE>>"
TABLE_END = "<</TABLE>>"

# "Item 1A." / "ITEM 7A:" / "Item 9 -" at the start of a line, or in the first cell of a
# table row (some filers lay headings out as tables). Longer labels come first so "1A" and
# "10" are not read as "1".
_ITEM_HEADING = re.compile(
    r"^[ \t]*(?:\|[ \t]*)?item[ \t\xa0]+(1a|1b|1c|7a|9a|9b|9c|1[0-6]|[1-9])\b[ \t]*[.:\-–—]?",
    re.IGNORECASE | re.MULTILINE,
)


@dataclass(frozen=True)
class Section:
    item: str
    title: str
    text: str


def _cell_text(cell: Tag) -> str:
    return " ".join(cell.get_text(" ", strip=True).split()).replace("|", "\\|")


def table_to_markdown(table: Tag) -> str | None:
    """Markdown for a data table, or None for a layout table with no real grid.

    Filings split one number across cells ("$", "391,035", ")"), so empty cells are
    dropped and the remaining cells of each row are kept in order.
    """
    rows: list[list[str]] = []
    for tr in table.find_all("tr"):
        cells = [_cell_text(td) for td in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c and c != "$"]
        if cells:
            rows.append(cells)
    if sum(1 for r in rows if len(r) >= 2) < 2:
        return None
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + " --- |" * width]
    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(lines)


def html_to_text(html: str) -> str:
    """Visible text of a filing, one block per line, tables as fenced Markdown."""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "head"]):
        tag.decompose()
    # Inline XBRL documents carry a hidden header block of machine-readable data.
    for tag in soup.find_all(style=re.compile(r"display:\s*none", re.IGNORECASE)):
        tag.decompose()
    for tag in soup.find_all(re.compile(r"^ix:header$")):
        tag.decompose()

    for table in soup.find_all("table"):
        markdown = table_to_markdown(table)
        if markdown is None:
            table.replace_with("\n" + table.get_text(" ", strip=True) + "\n")
        else:
            table.replace_with(f"\n{TABLE_START}\n{markdown}\n{TABLE_END}\n")

    text = soup.get_text("\n")
    lines = [" ".join(line.replace("\xa0", " ").split()) for line in text.splitlines()]
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def split_items(text: str) -> list[Section]:
    """Split filing text into Items.

    Each Item heading appears at least twice: once in the table of contents and once
    at the start of the real section. For each Item we keep the longest span between
    its heading and the next heading, which is the real section.
    """
    matches = list(_ITEM_HEADING.finditer(text))
    best: dict[str, str] = {}
    for current, following in zip(matches, matches[1:] + [None], strict=True):
        item = current.group(1).upper()
        end = following.start() if following else len(text)
        body = text[current.end() : end].strip()
        if len(body) > len(best.get(item, "")):
            best[item] = body
    return [
        Section(item=item, title=ITEM_TITLES[item], text=best[item])
        for item in ITEM_ORDER
        if item in best
    ]


def parse_10k(html: str) -> list[Section]:
    return split_items(html_to_text(html))
