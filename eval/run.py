"""Score the generated Cypher on the labelled questions in questions.py.

    docker run --rm -p 7687:7687 -e NEO4J_AUTH=neo4j/corpgraph neo4j:5-community   # a throwaway database
    OLLAMA_MODEL=qwen2.5-coder:7b python -m eval.run --out eval/results/qwen2.5-coder-7b.jsonl
    python -m eval.run --reference     # the hand-written queries must score 100%

Runs the first steps of rag/pipeline.py (plan, Cypher, read-only execution); the written answer
is not scored. An interrupted run continues where it stopped.
"""
from __future__ import annotations

import argparse
import collections
import json
import logging
from pathlib import Path

from graph.neo4j_client import Neo4jClient, ReadOnlyViolation
from rag import cypher_generator, query_understander, traverser
from rag.cypher_generator import UnsafeCypherError

from . import fixture
from .questions import QUESTIONS
from .score import is_correct


def evaluate(client, question, kind, expected, get_cypher) -> dict:
    row = {"question": question, "cypher": "", "outcome": "error"}
    try:
        row["cypher"] = get_cypher(question)
        rows = traverser.traverse(client, row["cypher"])
    except (UnsafeCypherError, ReadOnlyViolation) as e:
        return {**row, "outcome": "refused", "detail": str(e).splitlines()[0]}
    except Exception as e:  # noqa: BLE001 -- a bad query is a result here, whatever the driver raises
        return {**row, "detail": f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"}
    if is_correct(rows, kind, expected):
        return {**row, "outcome": "correct"}
    return {**row, "outcome": "wrong", "detail": f"{len(rows)} rows, first: {str(rows[:1])[:200]}"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reference", action="store_true", help="score the hand-written queries instead of a model")
    parser.add_argument("--out", type=Path, help="write one JSON line per question here")
    args = parser.parse_args()
    logging.getLogger("neo4j").setLevel(logging.ERROR)

    client = Neo4jClient()
    if not client.write("MATCH (c:Company {ticker: 'ALPHA', name: 'Alpha Steel Limited'}) RETURN c"):
        fixture.load(client)

    if args.reference:
        reference = {question: cypher for question, _, _, cypher in QUESTIONS}
        get_cypher = reference.__getitem__
    else:
        from rag.llm import default_llm

        llm = default_llm()

        def get_cypher(question):
            return cypher_generator.generate(query_understander.understand(question, llm), llm)

    results = []
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        if args.out.exists():
            results = [json.loads(line) for line in args.out.read_text().splitlines()]
    done = {r["question"] for r in results}
    for question, kind, expected, _ in QUESTIONS:
        if question in done:
            continue
        row = evaluate(client, question, kind, expected, get_cypher)
        results.append(row)
        print(f"{row['outcome']:8} {question}  {row.get('detail', '')}", flush=True)
        if args.out:
            with args.out.open("a") as f:
                f.write(json.dumps(row) + "\n")

    outcomes = collections.Counter(r["outcome"] for r in results)
    print(f"\n{outcomes['correct']}/{len(results)} correct, {dict(outcomes)}")
    if args.reference and outcomes["correct"] != len(QUESTIONS):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
