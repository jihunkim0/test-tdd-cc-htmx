import unittest
from web_app_advanced import create_user


class TestAdvancedFeatures(unittest.TestCase):
    def test_create_user(self):
        import random

        test_username = f"testuser_{random.randint(1000, 9999)}"
        user_id = create_user(test_username, "password123")
        self.assertIsNotNone(user_id)
        self.assertIsInstance(user_id, int)


if __name__ == "__main__":
    unittest.main()
