import unittest
import sys
from unittest.mock import patch
from main import get_version, list_commands, parse_args


class TestMainExtensions(unittest.TestCase):
    def test_get_version_returns_string(self):
        version = get_version()
        self.assertIsInstance(version, str)
        self.assertIn("0.2.0", version)

    def test_list_commands_returns_list(self):
        commands = list_commands()
        self.assertIsInstance(commands, list)
        self.assertIn("init", commands)

    def test_parse_args_with_version(self):
        with patch.object(sys, "argv", ["main.py", "--version"]):
            args = parse_args()
            self.assertTrue(args.version)


if __name__ == "__main__":
    unittest.main()
