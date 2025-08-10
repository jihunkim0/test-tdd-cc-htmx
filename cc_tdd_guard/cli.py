
import sys
from pathlib import Path
from cc_tdd_guard.context.tdd_guard_context import TddGuardContext
from cc_tdd_guard.processors.tdd_guard_processor import TddGuardProcessor

def main():
    """
    Reads test results and determines if the TDD guard should pass or fail.
    """
    config = {"results_file": ".tdd-guard-results.json"}
    processor = TddGuardProcessor(config)
    context = processor.call(TddGuardContext())

    if context.test_run is None:
        # The processor already printed the error to stderr
        sys.exit(1)

    if context.test_run.failed > 0:
        print(
            f"TDD Guard: Aborting due to {context.test_run.failed} failed test(s). "
            f"({context.test_run.passed} passed, {context.test_run.skipped} skipped)",
            file=sys.stderr,
        )
        sys.exit(1)
    else:
        if not Path(config["results_file"]).exists():
             print("TDD Guard: No test results found. Passing.", file=sys.stdout)
        else:
             print(
                f"TDD Guard: All tests passed. "
                f"({context.test_run.passed} passed, {context.test_run.skipped} skipped)",
                file=sys.stdout,
            )
        sys.exit(0)

if __name__ == "__main__":
    main()
