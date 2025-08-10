import unittest
from web_app import app, filter_todos


class TestWebApp(unittest.TestCase):
    def test_app_exists(self):
        self.assertIsNotNone(app)

    def test_filter_todos_by_text(self):
        test_todos = [
            {"id": 0, "text": "Buy groceries", "done": False},
            {"id": 1, "text": "Write code", "done": True},
            {"id": 2, "text": "Buy books", "done": False},
        ]
        filtered = filter_todos(test_todos, "buy")
        self.assertEqual(len(filtered), 2)


if __name__ == "__main__":
    unittest.main()
