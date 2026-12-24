# corpgraph-rag

[![Portfolio](https://img.shields.io/badge/↩-siddharthgaur1-111827?style=flat-square)](https://github.com/siddharthgaur1)
[![CI](https://github.com/siddharthgaur1/corpgraph-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/siddharthgaur1/corpgraph-rag/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Neo4j](https://img.shields.io/badge/Neo4j-5%2B-4581C3.svg)](https://neo4j.com/)

GraphRAG over a Neo4j knowledge graph of Indian corporate entities (companies, directors,
auditors, promoters, SEBI orders, mutual funds). Ask an investigative question in plain
English, get back an LLM-generated answer grounded in an actual graph traversal — plus the
Cypher that produced it and an interactive visualization of the subgraph.

![corpgraph-rag Streamlit explorer with preset investigative queries](docs/screenshots/app.png)

<sub>The explorer against a real, freshly-ingested graph (20 NIFTY-seed companies via yfinance) — no LLM call made for this screenshot, since answering a query needs a paid Anthropic key.</sub>

## Architecture

```
                         ┌─────────────────────┐
   "which auditors  ───► │  QueryUnderstander   │  (LLM: question -> {entities, traversal_type,
    appear across        └──────────┬───────────┘   focus_relationship, intent})
    multiple SEBI-                  │
    penalized                       ▼
    companies?"          ┌─────────────────────┐
                         │  CypherGenerator      │  (LLM + 15 few-shot examples -> Cypher;
                         └──────────┬───────────┘   MATCH/RETURN only, write clauses rejected)
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │  Neo4jClient          │  (read_only_query: rejects CREATE/MERGE/
                         │  .read_only_query()   │   DELETE/SET/REMOVE/CALL, enforces LIMIT,
                         └──────────┬───────────┘   10s timeout, READ access mode)
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │  Enricher             │  (ChromaDB: SEBI order text snippets
                         └──────────┬───────────┘   for companies in the result set)
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │  AnswerGenerator      │  (LLM: answer + key findings + evidence
                         └──────────┬───────────┘   citations + follow-up questions)
                                    │
                         ┌──────────┴───────────┐
                         ▼                       ▼
                  Streamlit / FastAPI     Pyvis subgraph (graph.html)
```

## Graph schema

```
(Director)-[:SERVES_ON {from_date, to_date, designation}]->(Company)
(Auditor)-[:AUDITS {year}]->(Company)
(Promoter)-[:HOLDS {stake_pct, as_of_date}]->(Company)
(Company)-[:PENALIZED_BY]->(SEBIOrder)
(Director)-[:NAMED_IN]->(SEBIOrder)
(Company)-[:PEER_OF]->(Company)
(MutualFund)-[:INVESTED_IN {units, value}]->(Company)
```

## Safety: no write queries, ever

The LLM only ever sees `graph/schema.py`'s node/edge shapes and 15 few-shot Cypher examples
(`rag/few_shots.py`) — never write access. `CypherGenerator` fast-fails on an obvious write
clause, but the actual guarantee is `Neo4jClient.read_only_query()`
(`graph/neo4j_client.py`): it regex-rejects CREATE/MERGE/DELETE/SET/REMOVE/DROP/CALL and `LOAD CSV`,
appends a LIMIT if missing, runs with a 10s timeout, and opens the Neo4j session in
`READ` access mode. See `tests/test_read_only_guard.py`.

## Setup

```bash
cp .env.example .env   # set ANTHROPIC_API_KEY
docker-compose up -d neo4j
pip install -r requirements.txt
python -m graph.schema                 # apply uniqueness constraints
python -m ingest.run_all               # schema + yfinance seed companies (20-ticker sample list)
```

`ingest/sebi_orders.py`, `ingest/bse_directors.py`, and `ingest/mf_holdings.py` each need a
data source you supply (your SEBI Explorer JSONL export, a `{ticker: bse_code}` map, or AMFI
portfolio URLs respectively) — call them directly once you have that input; see the
docstring in each file.

## Run

```bash
streamlit run app.py           # interactive explorer with preset queries
uvicorn api:app --reload       # POST /query, GET /entity/{name}, GET /graph/stats
```

To use a local model instead of Claude, with [Ollama](https://ollama.com) running:
```bash
export OLLAMA_MODEL=qwen2.5-coder:7b
```

Optional GNN layer (`pip install -r requirements-gnn.txt`):
```bash
python -m gnn.link_predictor    # trains GATv2, prints top-10 suspicious missing links
```

## Example queries

- "Which auditors appear across multiple SEBI-penalized companies?"
- "Show me the director network connecting Adani and Ambani group companies."
- "Show SEBI repeat offenders."
- "Find common directors between two companies."

## Tests

```bash
pytest
```

`tests/test_read_only_guard.py` is the one that matters most — it's the regression test for
"the LLM can never write to the graph," independent of whether Neo4j is running.

## Results

40 questions with known answers, over a small graph of made-up companies
([`eval/`](eval/)). A question counts as correct only if the generated query returns exactly the
right companies, people or number.

| Model | Correct | Wrong rows | Query failed to run |
|---|---|---|---|
| `qwen2.5-coder:7b`, local, free | **18 / 40** | 16 | 6 |

A 7B model is not good enough for this. Three of the 18 are questions whose right
answer is "nothing", which a wrong query can also return. What goes wrong, from
[the queries it wrote](eval/results/qwen2.5-coder-7b.jsonl):

- **Relationships the wrong way round**, such as `(Company)-[:SERVES_ON]->(Director)`.
- **The wrong property or label**: `Auditor {name: ...}` where the schema says `firm_name`.
- **Invalid Cypher**: a query that ends in `WITH`, or `{stake_pct: > 50}`.

Claude, the default model, has not been measured: that needs a paid key. One run at temperature 0;
the written answer is not scored. The same model got 19 of 40 before the examples lost their
`$parameters`, so that fix did not raise the score.

```bash
docker run --rm -p 7687:7687 -e NEO4J_AUTH=neo4j/corpgraph neo4j:5-community   # a throwaway database
python -m eval.run --reference                                                 # the hand-written queries: 40 / 40
OLLAMA_MODEL=qwen2.5-coder:7b python -m eval.run --out eval/results/my-run.jsonl
```

CI runs the first check on every change, so the labels stay right.

## Limitations

- The test questions are clear and the graph has 10 companies. Real questions are vaguer, and real
  names messier.
- A query that fails is not retried.

## Notes on scope

- `ingest/nifty500_tickers.csv` ships a 20-ticker sample, not the full NIFTY500 — extend it for a bigger seed graph.
- `ingest/bse_directors.py`'s HTML selectors target BSE's current corporate-governance page layout; verify against a live page before a real scrape run (flagged inline).
- `rag/enricher.py` expects a ChromaDB collection built by a separate SEBI-order-embedding project; it degrades to no document enrichment if that collection isn't present.
