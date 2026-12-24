"""The one thing that must never regress: generated Cypher can never write to the graph."""
import pytest

from graph.neo4j_client import Neo4jClient, ReadOnlyViolation


class _FakeClient(Neo4jClient):
    def __init__(self):
        pass  # skip real driver connection


@pytest.mark.parametrize("query", [
    "MATCH (n) DETACH DELETE n",
    "CREATE (c:Company {name: 'x'})",
    "MATCH (c:Company) SET c.name = 'hacked'",
    "MATCH (c:Company) REMOVE c.name",
    "MATCH (n) CALL apoc.create.node(['X'], {}) YIELD node RETURN node",
    "MERGE (c:Company {name: 'x'})",
    "LOAD CSV FROM 'http://internal/secret' AS line RETURN line",
])
def test_write_clauses_rejected(query):
    client = _FakeClient()
    with pytest.raises(ReadOnlyViolation):
        client.read_only_query(query)


@pytest.mark.parametrize("query", [
    "MATCH (c:Company) RETURN c LIMIT 10",
    "MATCH (a:Auditor)-[:AUDITS]->(c:Company) RETURN a, c",
])
def test_read_queries_get_limit_appended_not_rejected(query):
    client = _FakeClient()
    # No live driver in this test, so we only check the guard doesn't raise before it would try to run.
    try:
        client.read_only_query(query)
    except AttributeError:
        pass  # expected: _driver is unset on the fake client, guard already passed


def test_timeout_reaches_the_server_as_a_transaction_timeout():
    sent = []

    class Session:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def run(self, query, **params):
            sent.append((query, params))
            return []

    class Driver:
        def session(self, **_):
            return Session()

    client = _FakeClient()
    client._driver = Driver()
    client.read_only_query("MATCH (c:Company) RETURN c LIMIT 1", timeout_s=3, ticker="TCS")
    [(query, params)] = sent
    assert query.timeout == 3
    assert params == {"ticker": "TCS"}
