import unittest
from typing import List
from methods.linear_search_checker import LinearSearchChecker


class TestLinearSearchChecker(unittest.TestCase):
    """Unit tests for LinearSearchChecker class."""

    def setUp(self) -> None:
        """Set up test fixtures before each test method."""
        self.checker = LinearSearchChecker()

    def test_initial_state(self):
        """Test that checker starts with empty items list."""
        self.assertEqual(self.checker._items, [])
        self.assertFalse(self.checker.contains("any_login"))

    def test_add_single_login(self):
        """Test adding a single login."""
        result = self.checker.add("user1")
        self.assertTrue(result)
        self.assertEqual(self.checker._items, ["user1"])
        self.assertTrue(self.checker.contains("user1"))

    def test_add_multiple_logins_preserves_order(self):
        """Test adding multiple logins preserves insertion order (unsorted)."""
        logins = ["charlie", "alice", "bob", "david"]

        for login in logins:
            self.checker.add(login)

        # Should maintain insertion order (not sorted)
        expected = ["charlie", "alice", "bob", "david"]
        self.assertEqual(self.checker._items, expected)

        # All logins should be found
        for login in logins:
            self.assertTrue(self.checker.contains(login))

    def test_add_duplicate_login(self):
        """Test adding duplicate login adds another copy (allows duplicates)."""
        self.checker.add("user1")
        initial_length = len(self.checker._items)

        result = self.checker.add("user1")
        self.assertTrue(result)
        self.assertEqual(len(self.checker._items), initial_length + 1)
        self.assertEqual(self.checker._items, ["user1", "user1"])

        # contains should still return True
        self.assertTrue(self.checker.contains("user1"))

    def test_contains_existing_login(self):
        """Test contains returns True for existing logins."""
        test_logins = ["user1", "user2", "admin"]
        for login in test_logins:
            self.checker.add(login)

        for login in test_logins:
            self.assertTrue(self.checker.contains(login))

    def test_contains_non_existing_login(self):
        """Test contains returns False for non-existing logins."""
        self.checker.add("existing_user")

        non_existing = ["missing", "user3", "nonexistent"]
        for login in non_existing:
            self.assertFalse(self.checker.contains(login))

    def test_contains_first_occurrence(self):
        """Test contains finds login even with duplicates."""
        self.checker.add("user1")
        self.checker.add("user2")
        self.checker.add("user1")  # duplicate

        self.assertTrue(self.checker.contains("user1"))
        self.assertTrue(self.checker.contains("user2"))

    def test_delete_existing_login_first_occurrence(self):
        """Test deleting existing login removes first occurrence."""
        # Add with duplicates
        self.checker.add("user1")
        self.checker.add("user2")
        self.checker.add("user1")
        self.checker.add("user3")

        # Initial state: ["user1", "user2", "user1", "user3"]
        result = self.checker.delete("user1")
        self.assertTrue(result)
        # Should remove first occurrence: ["user2", "user1", "user3"]
        self.assertEqual(self.checker._items, ["user2", "user1", "user3"])
        # Second occurrence still exists
        self.assertTrue(self.checker.contains("user1"))

    def test_delete_non_existing_login(self):
        """Test deleting non-existing login returns False and doesn't modify list."""
        self.checker.add("user1")
        initial_state = self.checker._items.copy()

        result = self.checker.delete("nonexistent")
        self.assertFalse(result)
        self.assertEqual(self.checker._items, initial_state)

    def test_delete_from_empty_checker(self):
        """Test deleting from empty checker returns False."""
        result = self.checker.delete("any_login")
        self.assertFalse(result)
        self.assertEqual(self.checker._items, [])

    def test_delete_all_occurrences_sequentially(self):
        """Test deleting all occurrences of a login one by one."""
        # Add multiple occurrences
        for _ in range(3):
            self.checker.add("user1")
        self.checker.add("user2")

        # State: ["user1", "user1", "user1", "user2"]
        # Delete first occurrence
        self.assertTrue(self.checker.delete("user1"))
        self.assertEqual(self.checker._items, ["user1", "user1", "user2"])
        self.assertTrue(self.checker.contains("user1"))

        # Delete second occurrence
        self.assertTrue(self.checker.delete("user1"))
        self.assertEqual(self.checker._items, ["user1", "user2"])
        self.assertTrue(self.checker.contains("user1"))

        # Delete last occurrence
        self.assertTrue(self.checker.delete("user1"))
        self.assertEqual(self.checker._items, ["user2"])
        self.assertFalse(self.checker.contains("user1"))

    def test_edge_cases_empty_strings(self):
        """Test handling of empty strings and edge cases."""
        # Empty string
        self.checker.add("")
        self.assertTrue(self.checker.contains(""))

        # Add non-empty after empty
        self.checker.add("user")
        self.assertEqual(self.checker._items, ["", "user"])

        # Delete empty string
        self.assertTrue(self.checker.delete(""))
        self.assertEqual(self.checker._items, ["user"])
        self.assertFalse(self.checker.contains(""))

    def test_special_characters(self):
        """Test logins with special characters and numbers."""
        special_logins = ["user@domain", "user_123", "user", "User", "user!", "123user"]
        for login in special_logins:
            self.checker.add(login)

        # Verify all are present (in insertion order)
        self.assertEqual(self.checker._items, special_logins)

        # Verify contains works for all
        for login in special_logins:
            self.assertTrue(self.checker.contains(login))

    def test_large_number_of_logins(self):
        """Test with a larger number of logins to verify linear search correctness."""
        # Add logins in specific order
        logins = [f"user{i}" for i in range(50)]
        for login in logins:
            self.checker.add(login)

        # Should maintain insertion order
        self.assertEqual(self.checker._items, logins)

        # Test contains for various positions
        self.assertTrue(self.checker.contains("user0"))
