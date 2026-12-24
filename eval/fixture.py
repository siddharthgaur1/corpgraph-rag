"""A small graph of made-up companies and people, so that every expected answer can be checked
by reading this file. Dates and values are stored as the ingest scripts store them."""

COMPANIES = [  # ticker, name, sector, market_cap
    ("ALPHA", "Alpha Steel Limited", "Metals", 900),
    ("BRAVO", "Bravo Finance Limited", "Financial Services", 700),
    ("CEDAR", "Cedar Pharma Limited", "Healthcare", 650),
    ("DELTA", "Delta Motors Limited", "Automobile", 500),
    ("EMBER", "Ember Power Limited", "Energy", 450),
    ("FJORD", "Fjord Shipping Limited", "Logistics", 300),
    ("GROVE", "Grove Foods Limited", "Consumer Goods", 250),
    ("HAVEN", "Haven Bank Limited", "Financial Services", 1200),
    ("IRIS", "Iris Software Limited", "Technology", 1000),
    ("JADE", "Jade Metals Limited", "Metals", 150),
]
DIRECTORS = [("D1", "Asha Test"), ("D2", "Bharat Sample"), ("D3", "Chitra Example"), ("D4", "Dev Placeholder"),
             ("D5", "Esha Mock"), ("D6", "Farid Fixture")]
SERVES_ON = [  # din, ticker, from_date, to_date, designation
    ("D1", "ALPHA", "2015-04-01", None, "Chairperson"),
    ("D1", "JADE", "2018-07-01", None, "Independent Director"),
    ("D2", "BRAVO", "2012-01-15", None, "Managing Director"),
    ("D2", "HAVEN", "2010-06-01", "2016-05-31", "Independent Director"),
    ("D3", "CEDAR", "2019-09-01", None, "Managing Director"),
    ("D3", "BRAVO", "2020-02-01", None, "Independent Director"),
    ("D3", "IRIS", "2021-03-01", None, "Independent Director"),
    ("D4", "DELTA", "2008-10-01", None, "Chairperson"),
    ("D5", "EMBER", "2017-11-01", None, "Managing Director"),
    ("D5", "FJORD", "2022-01-01", None, "Independent Director"),
    ("D6", "GROVE", "2016-08-01", None, "Managing Director"),
]
AUDITORS = [("A1", "North & Co"), ("A2", "South LLP"), ("A3", "East Associates")]
AUDITS = [("A1", "ALPHA", 2024), ("A1", "BRAVO", 2024), ("A1", "CEDAR", 2024), ("A1", "IRIS", 2023),
          ("A2", "DELTA", 2024), ("A2", "EMBER", 2024), ("A2", "HAVEN", 2024),
          ("A3", "FJORD", 2024), ("A3", "GROVE", 2023), ("A3", "JADE", 2024)]
PROMOTERS = [("Alpha Family Trust", "individual"), ("Bravo Holdings", "institution"), ("Coastal Group", "institution")]
HOLDS = [("Alpha Family Trust", "ALPHA", 55.0), ("Alpha Family Trust", "JADE", 62.5), ("Bravo Holdings", "BRAVO", 48.0),
         ("Coastal Group", "FJORD", 35.0), ("Coastal Group", "EMBER", 51.0), ("Coastal Group", "GROVE", 20.0)]
ORDERS = [  # order_id, date, penalty_amount, violation_type
    ("SO-1", "2019-05-10", 1000000, "insider trading"),
    ("SO-2", "2020-08-21", 2500000, "disclosure lapse"),
    ("SO-3", "2021-02-11", 500000, "insider trading"),
    ("SO-4", "2022-12-05", 7500000, "price manipulation"),
    ("SO-5", "2023-06-30", 300000, "disclosure lapse"),
    ("SO-6", "2024-01-18", 4000000, "insider trading"),
]
PENALIZED_BY = [("BRAVO", "SO-1"), ("BRAVO", "SO-2"), ("ALPHA", "SO-3"), ("DELTA", "SO-4"), ("CEDAR", "SO-5"),
                ("BRAVO", "SO-6")]
NAMED_IN = [("D2", "SO-1"), ("D2", "SO-6"), ("D1", "SO-3"), ("D4", "SO-4")]
PEER_OF = [("ALPHA", "JADE"), ("JADE", "ALPHA"), ("BRAVO", "HAVEN"), ("HAVEN", "BRAVO")]
FUNDS = [("Evergreen Equity Fund", "Evergreen AMC", "Large Cap"), ("Horizon Growth Fund", "Horizon AMC", "Flexi Cap")]
INVESTED_IN = [("Evergreen Equity Fund", "HAVEN", 1000, 90), ("Evergreen Equity Fund", "IRIS", 800, 120),
               ("Horizon Growth Fund", "IRIS", 300, 45), ("Horizon Growth Fund", "BRAVO", 500, 30)]


def load(client) -> None:
    """Fill an EMPTY database. Refuses to touch one that has data."""
    if client.write("MATCH (n) RETURN count(n) AS n")[0]["n"]:
        raise SystemExit("this Neo4j database is not empty: use a throwaway one for the evaluation")

    def add(query, columns, rows):
        client.write(f"UNWIND $rows AS row {query}", rows=[dict(zip(columns.split(), r, strict=True)) for r in rows])

    add("CREATE (:Company {ticker: row.t, name: row.n, sector: row.s, market_cap: row.m})", "t n s m", COMPANIES)
    add("CREATE (:Director {din: row.d, name: row.n})", "d n", DIRECTORS)
    add("CREATE (:Auditor {registration_no: row.r, firm_name: row.n})", "r n", AUDITORS)
    add("CREATE (:Promoter {name: row.n, type: row.t})", "n t", PROMOTERS)
    add("CREATE (:MutualFund {name: row.n, amc: row.a, category: row.c})", "n a c", FUNDS)
    add("CREATE (:SEBIOrder {order_id: row.i, date: date(row.d), penalty_amount: row.p, violation_type: row.v,"
        " summary: 'Order on ' + row.v})", "i d p v", ORDERS)
    add("MATCH (d:Director {din: row.d}), (c:Company {ticker: row.t}) CREATE (d)-[:SERVES_ON"
        " {from_date: row.f, to_date: row.o, designation: row.g}]->(c)", "d t f o g", SERVES_ON)
    add("MATCH (a:Auditor {registration_no: row.a}), (c:Company {ticker: row.t})"
        " CREATE (a)-[:AUDITS {year: row.y}]->(c)", "a t y", AUDITS)
    add("MATCH (p:Promoter {name: row.p}), (c:Company {ticker: row.t}) CREATE (p)-[:HOLDS"
        " {stake_pct: row.s, as_of_date: date('2024-03-31')}]->(c)", "p t s", HOLDS)
    add("MATCH (c:Company {ticker: row.t}), (o:SEBIOrder {order_id: row.o}) CREATE (c)-[:PENALIZED_BY]->(o)",
        "t o", PENALIZED_BY)
    add("MATCH (d:Director {din: row.d}), (o:SEBIOrder {order_id: row.o}) CREATE (d)-[:NAMED_IN]->(o)", "d o", NAMED_IN)
    add("MATCH (a:Company {ticker: row.a}), (b:Company {ticker: row.b}) CREATE (a)-[:PEER_OF]->(b)", "a b", PEER_OF)
    add("MATCH (m:MutualFund {name: row.m}), (c:Company {ticker: row.t}) CREATE (m)-[:INVESTED_IN"
        " {units: row.u, value: row.v}]->(c)", "m t u v", INVESTED_IN)
