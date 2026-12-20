"""A Go report only verifies the literal, unambiguous selection it ran."""
import pytest

from birds import standalone as cli

ALL = "go test -count=1 -v ./..."
ONE = "go test -count=1 -v ./alpha"


@pytest.mark.parametrize("request_text,command", [
    ("go test ./alpha and ./beta", ONE), ("go test ./alpha, ./beta", ONE),
    ("go test ./alpha et ./beta", ONE), ("go test ./alpha then beta", ONE),
    ("go test ./alpha ./beta", ONE), ("go test ./alpha and go test ./beta", ONE),
    ("`go test ./alpha` and `./beta`", ONE), ("go test ./alpha\n./beta", ONE),
    ("go test ./alpha and npm test", ONE), ("pytest then go test ./alpha", ONE),
    ("`go test ./...` from ./inner", ALL), ("`go test ./...` dans ./inner", ALL),
    ("in inner, run go test ./...", ALL), ("in the nested module, run go test ./...", ALL),
    ("from inner, run go test ./...", ALL), ("npm test", ALL),
    ("in ./inner, run go test ./...", ALL), ("the tests in ./inner", ALL),
    ("the tests and ./other", ALL), ("GOFLAGS=-run=TestOne go test ./...", ALL),
])
def test_additional_scope_is_not_covered_by_a_prefix(request_text, command):
    task = f"Fix demo on a new branch from main, run {request_text} and commit your changes."
    assert not cli.Project._go_summary_scope(task, {"command": command})


@pytest.mark.parametrize("task,command", [
    ("Run go test ./alpha and commit.", ONE),
    ("Run `go test ./alpha`.", ONE),
    ("Run go test ./alpha ./beta.", ONE + " ./beta"),
    ("Run go test ./... and commit your changes.", ALL),
    ("Run the tests and commit.", ALL),
    ("Run go test ./...\n", ALL),
])
def test_unambiguous_selections_still_match(task, command):
    assert cli.Project._go_summary_scope(task, {"command": command})
