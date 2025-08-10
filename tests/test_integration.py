
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from cc_tdd_guard.cli import main as cli_main

RESULTS_FILE = Path(".tdd-guard-results.json")


def write_test_results(data: dict):
    """Helper function to create a dummy test results file."""
    RESULTS_FILE.write_text(json.dumps(data))


@pytest.fixture(autouse=True)
def cleanup_results_file():
    """Ensures the results file is removed before and after each test."""
    if RESULTS_FILE.exists():
        RESULTS_FILE.unlink()
    yield
    if RESULTS_FILE.exists():
        RESULTS_FILE.unlink()


def test_guard_fails_when_tests_fail(capsys):
    """
    Given a test run with failures,
    When the guard is run,
    It should exit with 1 and print an error message to stderr.
    """
    write_test_results({"summary": {"failed": 1, "passed": 1, "skipped": 0}})

    with pytest.raises(SystemExit) as e:
        cli_main()
    
    assert e.value.code == 1
    captured = capsys.readouterr()
    assert "Aborting due to 1 failed test(s)" in captured.err
    assert captured.out == ""


def test_guard_passes_when_all_tests_pass(capsys):
    """
    Given a test run with no failures,
    When the guard is run,
    It should exit with 0 and print a success message to stdout.
    """
    write_test_results({"summary": {"failed": 0, "passed": 2, "skipped": 0}})

    with pytest.raises(SystemExit) as e:
        cli_main()

    assert e.value.code == 0
    captured = capsys.readouterr()
    assert "All tests passed" in captured.out
    assert captured.err == ""


def test_guard_passes_when_no_results_file_exists(capsys):
    """
    Given no test results file exists,
    When the guard is run,
    It should exit with 0 and print a message to stdout.
    """
    with pytest.raises(SystemExit) as e:
        cli_main()

    assert e.value.code == 0
    captured = capsys.readouterr()
    assert "No test results found" in captured.out
    assert captured.err == ""


def test_guard_fails_on_invalid_json(capsys):
    """
    Given a results file with invalid JSON,
    When the guard is run,
    It should exit with 1 and print an error to stderr.
    """
    RESULTS_FILE.write_text('{"summary": }')

    with pytest.raises(SystemExit) as e:
        cli_main()

    assert e.value.code == 1
    captured = capsys.readouterr()
    assert "Invalid JSON" in captured.err
    assert captured.out == ""


def test_guard_fails_on_missing_summary_key(capsys):
    """
    Given a results file missing the 'summary' key,
    When the guard is run,
    It should exit with 1 and print an error to stderr.
    """
    write_test_results({"results": []})

    with pytest.raises(SystemExit) as e:
        cli_main()

    assert e.value.code == 1
    captured = capsys.readouterr()
    assert "Missing key 'summary'" in captured.err
    assert captured.out == ""


def test_guard_fails_on_missing_failed_key(capsys):
    """
    Given a results file missing the 'failed' key in the summary,
    When the guard is run,
    It should exit with 1 and print an error to stderr.
    """
    write_test_results({"summary": {"passed": 1}})

    with pytest.raises(SystemExit) as e:
        cli_main()

    assert e.value.code == 1
    captured = capsys.readouterr()
    assert "Missing key 'failed'" in captured.err
    assert captured.out == ""

