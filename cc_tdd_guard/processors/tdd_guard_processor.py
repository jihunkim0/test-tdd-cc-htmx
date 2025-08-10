
import json
import sys
from pathlib import Path
from typing import Dict, Any

from genai_processors import Processor, context

from cc_tdd_guard.context.tdd_guard_context import TddGuardContext
from cc_tdd_guard.contracts import TestRun, TestResult


class TddGuardProcessor(Processor):
    """A processor that reads TDD Guard test results."""

    def __init__(self, config: Dict[str, Any]):
        self.results_path = Path(config.get("results_file", ".tdd-guard-results.json"))

    def call(self, context: TddGuardContext) -> TddGuardContext:
        """Reads test results and populates the context."""
        if not self.results_path.exists():
            context.test_run = TestRun(passed=0, failed=0, skipped=0, results=[])
            return context

        try:
            with self.results_path.open("r") as f:
                data = json.load(f)
            
            summary = data["summary"]
            results = data.get("results", [])

            test_results = [TestResult(**result) for result in results]
            context.test_run = TestRun(
                passed=summary.get("passed", 0),
                failed=summary["failed"],
                skipped=summary.get("skipped", 0),
                results=test_results,
            )
        except json.JSONDecodeError:
            print("TDD Guard: Error: Invalid JSON in results file.", file=sys.stderr)
            context.test_run = None
        except KeyError as e:
            print(f"TDD Guard: Error: Missing key '{e.args[0]}' in results file.", file=sys.stderr)
            context.test_run = None

        return context

