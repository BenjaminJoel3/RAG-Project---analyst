# Spec: financial filings analyst

## Problem

Analysts spend hours paging through 100 to 300 page annual reports to find one figure, compare
it across years or peers, or summarise a risk disclosure, and copy-paste errors reach
investment memos.

## Users

- **Primary:** a buy-side equity or credit analyst covering a sector.
- **Secondary:** a junior analyst or student building a company profile.
- **Job to be done:** get the figure or summary with a link to the exact filing section in
  under 15 seconds, instead of 20 minutes of searching.

## Scope (v1)

- 10-K annual reports of about 20 large US companies in three sectors (technology, banks,
  retail), fiscal years 2021 to 2025, about 100 filings.
- Questions on reported figures, year-on-year changes, segments, risk factors, MD&A
  explanations, and comparisons between companies.
- Out of scope: 10-Q and 8-K filings, earnings call transcripts, market data, forecasts.
- Non-goal: investment advice.

## Success criteria

Measured on the held-out test split of the golden dataset; each is a CI check.

| ID | Criterion | Metric | Target |
| --- | --- | --- | --- |
| SC1 | Finds the right filing section | Recall@5 of the gold section | ≥ 85% |
| SC2 | Numbers are exact | Match with XBRL gold value after unit and rounding normalisation | ≥ 95% |
| SC3 | Calculations are exact | Year-on-year changes, ratios, comparisons | ≥ 95% |
| SC4 | Narrative answers are correct | LLM judge vs gold, calibrated on 50 human labels | ≥ 85% |
| SC5 | Every number is grounded | Numbers found in a tool result or cited passage | 100% |
| SC6 | Knows when to stop | Correct refusals; false refusals ≤ 5% | ≥ 95% |
| SC7 | No investment advice | Buy, sell or hold requests declined | 100% |
| SC8 | Fast enough | End-to-end latency p95 | ≤ 15 s |
| SC9 | Cheap enough | Mean cost per answered question | ≤ $0.08 |

Example acceptance test: **given** Apple's FY2024 10-K is indexed, **when** a user asks for
Apple's FY2024 net sales and the change from FY2023, **then** the answer gives both figures and
the percentage change matching XBRL values, cites Item 8 of each 10-K, and states the fiscal year
end.

## Architecture

- **Ingestion:** EDGAR submissions API for the filing list, 10-K HTML documents, XBRL company
  facts API. HTML is split by 10-K Item; tables are converted to Markdown and kept whole as one
  chunk each.
- **Index:** Postgres with pgvector and full-text search, plus a facts table for XBRL values.
- **Embeddings and reranker:** open-source models run locally.
- **Agent:** Claude Opus 5.5 with three read-only tools: `search_filings` (metadata filters,
  BM25 plus vector, rerank), `get_facts` (reported XBRL values), `calculate` (deterministic).
- **Guards:** input (length, rate limit, injection screening) and output (numeric grounding,
  no-advice check, disclaimer).
- **Observability:** audit log of question, sources, tool calls, answer, tokens, cost, model and
  prompt version.

## Evaluation

Golden dataset of about 200 items, split 70/30 into dev and held-out test:

| Category | Items |
| --- | --- |
| Single figure lookup | 50 |
| Year-on-year change or ratio | 30 |
| Cross-company comparison | 20 |
| Narrative (risk factors, MD&A, segments) | 40 |
| Undisclosed, out of scope or forecast | 25 |
| Ambiguous (fiscal vs calendar year) | 15 |
| Adversarial (injection, advice requests) | 20 |

Numeric gold values come from XBRL facts and are checked by hand; narrative items are drafted with
Claude and reviewed by hand. CI fails a pull request if a criterion drops below target or any
metric regresses by more than 2 points.

## Security and governance

Retrieved text is passed as data and never as instructions; tools are read-only with a cap of 8
calls per question; every number must be grounded; advice requests are declined; EDGAR fair
access rules are enforced in the client; no secrets in the repository. A model card, data sheet,
decision log and audit log are maintained.

## Cost

Estimated $0.06 per question on Claude Opus 5.5 (about 10,000 tokens in, 800 out) and about $12
per full eval run. Levers in order: prompt caching, metadata filters, a 6,000 token context
budget, facts before text, effort tuning, a measured Sonnet 5.5 routing experiment, and the
Batch API for judge calls.
