import unittest
from methods.binary_search_checker import BinarySearchChecker


class TestBinarySearchChecker(unittest.TestCase):
    """Unit tests for BinarySearchChecker class."""

    def setUp(self) -> None:
        """Set up test fixtures before each test method."""
        self.checker = BinarySearchChecker()

    def test_initial_state(self):
        """Test that checker starts with empty sorted list."""
        self.assertEqual(self.checker._sorted, [])
        self.assertFalse(self.checker.contains("any_login"))

    def test_add_single_login(self):
        """Test adding a single login."""
        result = self.checker.add("user1")
        self.assertTrue(result)
        self.assertEqual(self.checker._sorted, ["user1"])
        self.assertTrue(self.checker.contains("user1"))

    def test_add_multiple_logins_sorted_order(self):
        """Test adding multiple logins maintains sorted order."""
        logins = ["charlie", "alice", "bob", "david"]

        for login in logins:
            self.checker.add(login)

        # Should be sorted alphabetically
        expected = ["alice", "bob", "charlie", "david"]
        self.assertEqual(self.checker._sorted, expected)

        # All logins should be found
        for login in logins:
            self.assertTrue(self.checker.contains(login))

    def test_add_duplicate_login(self):
        """Test adding duplicate login returns True but doesn't add duplicate."""
        self.checker.add("user1")
        initial_length = len(self.checker._sorted)

        result = self.checker.add("user1")
        self.assertTrue(result)
        self.assertEqual(len(self.checker._sorted), initial_length)
        self.assertEqual(self.checker._sorted, ["user1"])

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

    def test_delete_existing_login(self):
        """Test deleting existing login removes it from the list."""
        logins = ["user1", "user2", "user3"]
        for login in logins:
            self.checker.add(login)

        # Delete middle element
        result = self.checker.delete("user2")
        self.assertTrue(result)
        self.assertEqual(self.checker._sorted, ["user1", "user3"])
        self.assertFalse(self.checker.contains("user2"))

    def test_delete_non_existing_login(self):
        """Test deleting non-existing login returns False and doesn't modify list."""
        self.checker.add("user1")
        initial_state = self.checker._sorted.copy()

        result = self.checker.delete("nonexistent")
        self.assertFalse(result)
        self.assertEqual(self.checker._sorted, initial_state)

    def test_delete_from_empty_checker(self):
        """Test deleting from empty checker returns False."""
        result = self.checker.delete("any_login")
        self.assertFalse(result)
        self.assertEqual(self.checker._sorted, [])

    def test_delete_all_logins(self):
        """Test deleting all logins one by one."""
        logins = ["user1", "user2", "user3"]
        for login in logins:
            self.checker.add(login)

        delete_order = ["user2", "user1", "user3"]
        for login in delete_order:
            self.assertTrue(self.checker.delete(login))
            self.assertFalse(self.checker.contains(login))

        self.assertEqual(self.checker._sorted, [])
        self.assertEqual(len(self.checker._sorted), 0)

    def test_find_index_existing(self):
        """Test _find_index returns correct index for existing logins."""
        logins = ["alpha", "beta", "gamma", "delta"]
        for login in logins:
            self.checker.add(login)

        # After sorting: ["alpha", "beta", "delta", "gamma"]
        sorted_logins = sorted(logins)
        for i, login in enumerate(sorted_logins):
            found, idx = self.checker._find_index(login)
            self.assertTrue(found)
            self.assertEqual(idx, i)

    def test_find_index_non_existing(self):
        """Test _find_index returns correct insertion point for non-existing logins."""
        self.checker.add("beta")
        self.checker.add("delta")

        # Test insertion points
        test_cases = [("alpha", 0), ("gamma", 2), ("epsilon", 2), ("beta", 0)]

        for login, expected_idx in test_cases:
            found, idx = self.checker._find_index(login)
            if not found:
                self.assertEqual(
                    idx,
                    expected_idx,
                    f"Insertion point for '{login}' should be {expected_idx}, got {idx}",
                )

    def test_edge_cases_empty_strings(self):
        """Test handling of empty strings and edge cases."""
        # Empty string
        self.checker.add("")
        self.assertTrue(self.checker.contains(""))

        # Add non-empty after empty
        self.checker.add("user")
        self.assertEqual(self.checker._sorted, ["", "user"])

        # Delete empty string
        self.assertTrue(self.checker.delete(""))
        self.assertEqual(self.checker._sorted, ["user"])

    def test_special_characters(self):
        """Test logins with special characters and numbers."""
        special_logins = ["user@domain", "user_123", "User", "user", "user!", "123user"]
        for login in special_logins:
            self.checker.add(login)

        # Verify all are present
        for login in special_logins:
            self.assertTrue(self.checker.contains(login))

        # Verify sorted order (lexicographic)
        expected = sorted(special_logins)
        self.assertEqual(self.checker._sorted, expected)

    def test_large_number_of_logins(self):
        """Test with a larger number of logins to verify binary search correctness."""
        # Add logins in reverse order to test sorting
        logins = [f"user{i:03d}" for i in range(100, 0, -1)]
        for login in logins:
            self.checker.add(login)

        # Should be sorted
        expected = sorted(logins)
        self.assertEqual(self.checker._sorted, expected)

        # Test contains for random samples
        test_samples = ["user001", "user050", "user100", "user025"]
        for sample in test_samples:
            self.assertTrue(self.checker.contains(sample))

        # Test non-existing
        self.assertFalse(self.checker.contains("user999"))


if __name__ == "__main__":
    unittest.main()
