from eval.fixture import COMPANIES
from eval.questions import QUESTIONS
from eval.score import is_correct

BRAVO, HAVEN = "Bravo Finance Limited", "Haven Bank Limited"


def test_set_accepts_any_order_extra_columns_and_tickers():
    assert is_correct([{"n": HAVEN, "cap": 1}, {"n": BRAVO, "cap": 2}], "set", [BRAVO, HAVEN])
    assert is_correct([{"t": "BRAVO"}, {"t": "HAVEN"}], "set", [BRAVO, HAVEN])
    assert is_correct([{"names": [BRAVO, HAVEN]}], "set", [BRAVO, HAVEN])
    assert is_correct([{"c": {"name": BRAVO, "ticker": "BRAVO"}}], "set", [BRAVO])


def test_set_rejects_missing_and_extra_values():
    assert not is_correct([{"n": BRAVO}], "set", [BRAVO, HAVEN])
    assert not is_correct([{"n": BRAVO}, {"n": HAVEN}, {"n": "Iris Software Limited"}], "set", [BRAVO, HAVEN])
    assert not is_correct([], "set", [BRAVO])


def test_first_number_and_none():
    ranking = [{"n": BRAVO, "k": 3}, {"n": HAVEN, "k": 1}]
    assert is_correct(ranking, "first", BRAVO) and not is_correct(ranking, "first", HAVEN)
    assert is_correct([{"total": 7500000}], "number", 7500000)
    assert not is_correct([{"p": 1}, {"p": 7500000}], "number", 7500000)
    assert is_correct([], "none", None) and is_correct([{"n": None}], "none", None)
    assert not is_correct([{"n": BRAVO}], "none", None)


def test_expected_answers_use_names_from_the_graph():
    companies = {name for _, name, *_ in COMPANIES}
    for question, kind, expected, _ in QUESTIONS:
        if kind == "set":
            assert not [v for v in expected if v.endswith("Limited") and v not in companies], question
    assert len({q for q, *_ in QUESTIONS}) == len(QUESTIONS)
