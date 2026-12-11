# 0001: Chunk by 10-K Item and keep tables whole

**Status:** accepted

**Context.** 10-K filings are long and follow a fixed outline. Most analyst questions target one
section (risk factors, MD&A, financial statements), and most figures live in tables.

**Decision.** Split each filing by Item, using the longest span after each Item heading so the
table of contents is ignored. Convert data tables to Markdown and store each as a single chunk,
whatever its size. Pack prose into chunks of up to 3,000 characters on paragraph boundaries.

**Consequences.** Retrieval can filter by company, year and section, and answers can cite them.
Large tables produce large chunks, which costs tokens; stage 3 measures this and may add table
summaries for retrieval while still sending the whole table to the model.
