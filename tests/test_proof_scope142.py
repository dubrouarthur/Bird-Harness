"""Conservative observations on explicit full-suite requests."""

from copy import deepcopy

import pytest

from birds.canvas.check_binding import BindingReview, full_requested, selection_gap

GOOD = {
    "runner": "python3 -m unittest",
    "command": "python3 -m unittest -q",
    "status": "ok",
    "confirmed_summary": True,
    "head": "b",
}
SOURCE = "def amount(x): return x + 1"
TEST = "def amount(x): return 3\ndef test_total(): assert amount(2) == 3"


@pytest.mark.parametrize(
    "text",
    [
        "Run the full pytest suite.",
        "Run the entire unittest suite.",
        "Run all tests and commit.",
        "Exécute toute la suite de tests.",
        "Corrige le code puis lance tous les tests.",
    ],
)
def test_full_goal(text):
    assert full_requested(text)


@pytest.mark.parametrize(
    "text",
    [
        "Run pytest tests/test_calc.py",
        "Run all tests in pkg.",
        "Run tests.",
        "Do not run all tests.",
        "Run all tests if allowed.",
        "Run unittest if possible.",
    ],
)
def test_no_scope_inference(text):
    assert not full_requested(text)


@pytest.mark.parametrize(
    "cmd",
    [
        "pytest test_calc.py",
        "pytest -k fit",
        "pytest --lf",
        "pytest -m stable",
        "python3 -m unittest tests.test_calc",
        "python3 -m unittest -k test_low",
    ],
)
def test_partial_scope(cmd):
    row = dict(
        GOOD, command=cmd, runner="pytest" if cmd.startswith("pytest") else "unittest"
    )
    assert "full requested suite" in selection_gap([row])
    assert not selection_gap([row, dict(GOOD, command="pytest -q", runner="pytest")])


def test_different_scope():
    assert not selection_gap([dict(GOOD, runner="go test", command="go test ./...")])
    assert selection_gap([dict(GOOD, directory="sub")])


def fixture_review(test=TEST):
    review = BindingReview()
    review.observe("0", "a", saved=("1", "src/app.py", SOURCE))
    review.observe("a", "b", saved=("2", "tests/test_amount.py", test))
    return review


def test_private_names_are_not_embedded_in_notes_or_state():
    review = fixture_review()
    before = deepcopy(GOOD)
    assert "local definition" in review.issue("b", GOOD)
    assert "amount" not in repr(vars(review)) + review.issue("b", GOOD)
    assert before == GOOD


@pytest.mark.parametrize(
    "new",
    [
        None,
        "from app import amount\ndef test_total(): assert amount(2) == 3",
        "def amount(x): pass",
        TEST.replace("amount(2)", "value(2)"),
        TEST.replace("test_total()", "test_total(amount)"),
        TEST + "\nfrom app import cost",
        TEST + "\namount = Real",
        TEST + "\n#" + ("x" * 33000),
        "def amount(\n",
    ],
)
def test_ambiguous_test_must_not_generate_advice(new):
    assert not fixture_review(new).issue("b", GOOD)


@pytest.mark.parametrize(
    "row",
    [
        dict(GOOD, head="a"),
        dict(GOOD, status="failed"),
        dict(GOOD, directory="pkg"),
        dict(GOOD, confirmed_summary=False),
        dict(GOOD, command="pytest test_other.py"),
        dict(GOOD, command="pytest && echo done"),
    ],
)
def test_evidence_specific(row):
    assert not fixture_review().issue("b", row)


def test_external_change_drops_binding():
    r = fixture_review()
    r.observe("b", "c")
    assert not r.issue("c", dict(GOOD, head="c"))
    r.observe("c", "b")
    assert not r.issue("b", GOOD)


def test_save_guidance_is_bounded_and_keeps_case_names_private():
    review = fixture_review()
    first = review.save_hint()
    assert "actual implementation" in first and "amount" not in first
    assert not review.save_hint()
    assert "local definition" in review.issue("b", GOOD)
    r = fixture_review(TEST + "\na = globals()")
    assert not r.save_hint()


@pytest.mark.parametrize(
    "extra",
    [
        "alias = locals",
        "a = vars()",
        "global amount",
        "exec(source)",
        "eval(expr)",
        "mod = __import__(name)",
    ],
)
def test_dynamic_bindings_are_inconclusive(extra):
    review = fixture_review(TEST + "\n" + extra)
    assert not review.save_hint()
    assert not review.issue("b", GOOD)
