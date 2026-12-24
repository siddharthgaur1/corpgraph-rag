"""Does a query result answer the question? Needs no database, so it is unit-tested."""
from __future__ import annotations

from .fixture import COMPANIES

_NAME_OF = {ticker: name for ticker, name, *_ in COMPANIES}


def values(cell) -> set:
    """The plain values in one cell: a list gives its items, a node its name or id."""
    if cell is None:
        return set()
    if isinstance(cell, (list, tuple)):
        return set().union(*map(values, cell))
    if hasattr(cell, "nodes"):  # a path
        return values(list(cell.nodes))
    if hasattr(cell, "items"):  # a node or a map
        props = dict(cell.items())
        for key in ("name", "firm_name", "order_id"):
            if key in props:
                return values(props[key])
        return set().union(*map(values, props.values())) if props else set()
    if isinstance(cell, str):
        return {_NAME_OF.get(cell, cell)}
    return {cell}


def is_correct(rows: list[dict], kind: str, expected) -> bool:
    if kind == "none":
        return not any(values(cell) for row in rows for cell in row.values())
    if not rows:
        return False
    if kind == "first":
        return any(values(cell) == {expected} for cell in rows[0].values())
    if kind == "number":
        return len(rows) == 1 and any(values(cell) == {expected} for cell in rows[0].values())
    return any(set().union(*(values(row[column]) for row in rows)) == set(expected) for column in rows[0])
