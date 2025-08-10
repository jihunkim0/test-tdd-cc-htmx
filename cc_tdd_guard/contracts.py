"""Data contracts for the TDD Guard."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class TestResult:
    """Represents a single test result."""

    nodeid: str
    outcome: str
    duration: float
    longrepr: Optional[str] = None


@dataclass
class TestRun:
    """Represents a full test run, including summary and individual results."""

    passed: int
    failed: int
    skipped: int
    results: List[TestResult] = field(default_factory=list)
