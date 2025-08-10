
from dataclasses import dataclass
from typing import Optional

from cc_tdd_guard.contracts import TestRun


@dataclass
class TddGuardContext:
    """Context for the TDD Guard processor."""

    test_run: Optional[TestRun] = None
