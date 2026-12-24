"""Questions with hand-written answers and a reference query for each.

`kind` says how the answer is checked against the returned rows (see score.py):
  set    one returned column holds exactly these values, in any order
  first  the first row holds this value (rankings may list more rows below it)
  number one single row, holding this number
  none   nothing is returned
Companies may be returned by name or by ticker.
"""

A, B, C, D, E, F, G, H, I, J = (
    "Alpha Steel Limited", "Bravo Finance Limited", "Cedar Pharma Limited", "Delta Motors Limited",
    "Ember Power Limited", "Fjord Shipping Limited", "Grove Foods Limited", "Haven Bank Limited",
    "Iris Software Limited", "Jade Metals Limited")

QUESTIONS = [
    # one hop
    ("Who are the directors of Bravo Finance Limited?", "set", ["Bharat Sample", "Chitra Example"],
     "MATCH (d:Director)-[:SERVES_ON]->(:Company {ticker: 'BRAVO'}) RETURN d.name"),
    ("Which companies does Chitra Example serve on the board of?", "set", [B, C, I],
     "MATCH (:Director {name: 'Chitra Example'})-[:SERVES_ON]->(c:Company) RETURN c.name"),
    ("Which firm audits Delta Motors Limited?", "set", ["South LLP"],
     "MATCH (a:Auditor)-[:AUDITS]->(:Company {ticker: 'DELTA'}) RETURN a.firm_name"),
    ("Which companies are audited by East Associates?", "set", [F, G, J],
     "MATCH (:Auditor {firm_name: 'East Associates'})-[:AUDITS]->(c:Company) RETURN c.name"),
    ("Which promoters hold a stake in Ember Power Limited?", "set", ["Coastal Group"],
     "MATCH (p:Promoter)-[:HOLDS]->(:Company {ticker: 'EMBER'}) RETURN p.name"),
    ("What percentage of Jade Metals Limited does Alpha Family Trust hold?", "number", 62.5,
     "MATCH (:Promoter {name: 'Alpha Family Trust'})-[h:HOLDS]->(:Company {ticker: 'JADE'}) RETURN h.stake_pct"),
    ("Which SEBI orders penalized Bravo Finance Limited? Give the order IDs.", "set", ["SO-1", "SO-2", "SO-6"],
     "MATCH (:Company {ticker: 'BRAVO'})-[:PENALIZED_BY]->(o:SEBIOrder) RETURN o.order_id"),
    ("Which SEBI orders name Bharat Sample? Give the order IDs.", "set", ["SO-1", "SO-6"],
     "MATCH (:Director {name: 'Bharat Sample'})-[:NAMED_IN]->(o:SEBIOrder) RETURN o.order_id"),
    ("Which companies are peers of Haven Bank Limited?", "set", [B],
     "MATCH (:Company {ticker: 'HAVEN'})-[:PEER_OF]->(c:Company) RETURN c.name"),
    ("Which mutual funds have invested in IRIS?", "set", ["Evergreen Equity Fund", "Horizon Growth Fund"],
     "MATCH (m:MutualFund)-[:INVESTED_IN]->(:Company {ticker: 'IRIS'}) RETURN m.name"),
    ("What was the penalty amount in SEBI order SO-4?", "number", 7500000,
     "MATCH (o:SEBIOrder {order_id: 'SO-4'}) RETURN o.penalty_amount"),
    ("Which companies are in the Financial Services sector?", "set", [B, H],
     "MATCH (c:Company {sector: 'Financial Services'}) RETURN c.name"),
    # filters on properties and relationships
    ("Which directors are Managing Directors of a company?", "set",
     ["Bharat Sample", "Chitra Example", "Esha Mock", "Farid Fixture"],
     "MATCH (d:Director)-[:SERVES_ON {designation: 'Managing Director'}]->(:Company) RETURN d.name"),
    ("Which companies have a market cap above 800?", "set", [A, H, I],
     "MATCH (c:Company) WHERE c.market_cap > 800 RETURN c.name"),
    ("Which SEBI orders were about insider trading? Give the order IDs.", "set", ["SO-1", "SO-3", "SO-6"],
     "MATCH (o:SEBIOrder {violation_type: 'insider trading'}) RETURN o.order_id"),
    ("Which SEBI orders were issued since 1 January 2022? Give the order IDs.", "set", ["SO-4", "SO-5", "SO-6"],
     "MATCH (o:SEBIOrder) WHERE o.date >= date('2022-01-01') RETURN o.order_id"),
    ("Which companies were penalized by SEBI for a disclosure lapse?", "set", [B, C],
     "MATCH (c:Company)-[:PENALIZED_BY]->(:SEBIOrder {violation_type: 'disclosure lapse'}) RETURN c.name"),
    ("Which companies have a promoter holding more than 50 percent?", "set", [A, E, J],
     "MATCH (:Promoter)-[h:HOLDS]->(c:Company) WHERE h.stake_pct > 50 RETURN c.name"),
    ("Which companies did North & Co audit in 2023?", "set", [I],
     "MATCH (:Auditor {firm_name: 'North & Co'})-[:AUDITS {year: 2023}]->(c:Company) RETURN c.name"),
    ("Which director has left a board, that is, has an end date?", "set", ["Bharat Sample"],
     "MATCH (d:Director)-[s:SERVES_ON]->(:Company) WHERE s.to_date IS NOT NULL RETURN d.name"),
    # several hops
    ("Which directors serve on both Cedar Pharma Limited and Iris Software Limited?", "set", ["Chitra Example"],
     ("MATCH (:Company {ticker: 'CEDAR'})<-[:SERVES_ON]-(d:Director)-[:SERVES_ON]->(:Company {ticker: 'IRIS'})"
      " RETURN d.name")),
    ("Which auditors audit a company that SEBI has penalized?", "set", ["North & Co", "South LLP"],
     "MATCH (a:Auditor)-[:AUDITS]->(:Company)-[:PENALIZED_BY]->(:SEBIOrder) RETURN DISTINCT a.firm_name"),
    ("Which mutual funds have invested in a company that SEBI has penalized?", "set", ["Horizon Growth Fund"],
     "MATCH (m:MutualFund)-[:INVESTED_IN]->(:Company)-[:PENALIZED_BY]->(:SEBIOrder) RETURN DISTINCT m.name"),
    ("Which other companies share a director with Bravo Finance Limited?", "set", [C, H, I],
     "MATCH (:Company {ticker: 'BRAVO'})<-[:SERVES_ON]-(:Director)-[:SERVES_ON]->(c:Company) RETURN DISTINCT c.name"),
    ("Which promoters hold a stake in a company audited by South LLP?", "set", ["Coastal Group"],
     "MATCH (p:Promoter)-[:HOLDS]->(:Company)<-[:AUDITS]-(:Auditor {firm_name: 'South LLP'}) RETURN DISTINCT p.name"),
    ("Which directors serve on a penalized company but are not named in any SEBI order?", "set", ["Chitra Example"],
     ("MATCH (d:Director)-[:SERVES_ON]->(:Company)-[:PENALIZED_BY]->(:SEBIOrder)"
      " WHERE NOT (d)-[:NAMED_IN]->(:SEBIOrder) RETURN DISTINCT d.name")),
    ("Which companies have never been penalized by SEBI?", "set", [E, F, G, H, I, J],
     "MATCH (c:Company) WHERE NOT (c)-[:PENALIZED_BY]->(:SEBIOrder) RETURN c.name"),
    ("Which companies have no promoter in the graph?", "set", [C, D, H, I],
     "MATCH (c:Company) WHERE NOT (:Promoter)-[:HOLDS]->(c) RETURN c.name"),
    # counting and ranking
    ("How many SEBI orders penalized Bravo Finance Limited?", "number", 3,
     "MATCH (:Company {ticker: 'BRAVO'})-[:PENALIZED_BY]->(o:SEBIOrder) RETURN count(o)"),
    ("What is the total penalty amount across all SEBI orders against Bravo Finance Limited?", "number", 7500000,
     "MATCH (:Company {ticker: 'BRAVO'})-[:PENALIZED_BY]->(o:SEBIOrder) RETURN sum(o.penalty_amount)"),
    ("How many companies does North & Co audit?", "number", 4,
     "MATCH (:Auditor {firm_name: 'North & Co'})-[:AUDITS]->(c:Company) RETURN count(DISTINCT c)"),
    ("Which company has the largest market cap?", "first", H,
     "MATCH (c:Company) RETURN c.name ORDER BY c.market_cap DESC LIMIT 1"),
    ("Which company has been penalized by SEBI the most times?", "first", B,
     "MATCH (c:Company)-[:PENALIZED_BY]->(o:SEBIOrder) RETURN c.name, count(o) AS n ORDER BY n DESC LIMIT 1"),
    ("Which SEBI order had the highest penalty? Give the order ID.", "first", "SO-4",
     "MATCH (o:SEBIOrder) RETURN o.order_id ORDER BY o.penalty_amount DESC LIMIT 1"),
    ("Which director serves on the most boards?", "first", "Chitra Example",
     "MATCH (d:Director)-[:SERVES_ON]->(c:Company) RETURN d.name, count(c) AS n ORDER BY n DESC LIMIT 1"),
    ("Which promoter holds stakes in the most companies?", "first", "Coastal Group",
     "MATCH (p:Promoter)-[:HOLDS]->(c:Company) RETURN p.name, count(c) AS n ORDER BY n DESC LIMIT 1"),
    ("In which company does Evergreen Equity Fund have its most valuable investment?", "first", I,
     ("MATCH (:MutualFund {name: 'Evergreen Equity Fund'})-[i:INVESTED_IN]->(c:Company)"
      " RETURN c.name ORDER BY i.value DESC LIMIT 1")),
    # nothing in the graph answers these
    ("Which SEBI orders penalized Iris Software Limited?", "none", None,
     "MATCH (:Company {ticker: 'IRIS'})-[:PENALIZED_BY]->(o:SEBIOrder) RETURN o.order_id"),
    ("Which directors serve on both Alpha Steel Limited and Delta Motors Limited?", "none", None,
     ("MATCH (:Company {ticker: 'ALPHA'})<-[:SERVES_ON]-(d:Director)-[:SERVES_ON]->(:Company {ticker: 'DELTA'})"
      " RETURN d.name")),
    ("Which mutual funds have invested in Fjord Shipping Limited?", "none", None,
     "MATCH (m:MutualFund)-[:INVESTED_IN]->(:Company {ticker: 'FJORD'}) RETURN m.name"),
]
