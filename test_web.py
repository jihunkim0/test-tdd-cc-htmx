import unittest
from web_app import app


class TestWebApp(unittest.TestCase):
    def test_app_exists(self):
        self.assertIsNotNone(app)


if __name__ == "__main__":
    unittest.main()
