
import json
import os
from pathlib import Path
import pytest

# Stash key for storing our plugin instance
tdd_guard_stash_key = pytest.StashKey()


class CCTDDGuardPlugin:
    """A pytest plugin to capture test results."""

    def __init__(self, config):
        self.config = config
        self.test_results = []
        self.summary = {"passed": 0, "failed": 0, "skipped": 0}

    def pytest_runtest_logreport(self, report):
        """Collect test results."""
        if report.when == "call":
            outcome = report.outcome
            self.summary[outcome] += 1
            result = {
                "nodeid": report.nodeid,
                "outcome": outcome,
                "duration": report.duration,
            }
            if report.failed:
                result["longrepr"] = str(report.longrepr)
            self.test_results.append(result)
        elif report.when == "setup" and report.skipped:
            self.summary["skipped"] += 1
            self.test_results.append(
                {
                    "nodeid": report.nodeid,
                    "outcome": "skipped",
                    "duration": report.duration,
                }
            )

    def pytest_sessionfinish(self, session):
        """Write test results to a file."""
        output_file = self.config.getini("cc_tdd_guard_output_file")
        if not output_file:
            return

        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Combine summary and results into one JSON object
        final_output = {
            "summary": self.summary,
            "results": self.test_results,
        }

        with open(output_path, "w") as f:
            json.dump(final_output, f, indent=2)


def pytest_addoption(parser):
    """Add options to control the plugin."""
    group = parser.getgroup("cc-tdd-guard")
    group.addoption(
        "--cc-tdd-guard",
        action="store_true",
        default=False,
        help="Enable the TDD Guard plugin.",
    )
    parser.addini(
        "cc_tdd_guard_output_file",
        "Path to save the test results JSON file.",
        default=".tdd-guard-results.json",
    )


def pytest_configure(config):
    """Configure the plugin."""
    if config.getoption("--cc-tdd-guard"):
        plugin = CCTDDGuardPlugin(config)
        config.stash[tdd_guard_stash_key] = plugin
        config.pluginmanager.register(plugin, "cc-tdd-guard-plugin")


def pytest_unconfigure(config):
    """Unconfigure the plugin."""
    plugin = config.stash.get(tdd_guard_stash_key, None)
    if plugin:
        del config.stash[tdd_guard_stash_key]
        config.pluginmanager.unregister(plugin)
