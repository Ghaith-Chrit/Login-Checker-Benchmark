import unittest
from unittest.mock import patch, MagicMock
from methods.hash_table_checker import HashTableChecker


class TestHashTableChecker(unittest.TestCase):
    """Unit tests for HashTableChecker class."""

    def setUp(self) -> None:
        """Set up test fixtures before each test method."""
        # Mock hash_functions module
        self.hash_functions_mock = MagicMock()
        self.hash_functions_mock.sha256 = lambda data: (
            int.from_bytes(data[:8], "big")
            if len(data) >= 8
            else int.from_bytes(data.ljust(8, b"\x00"), "big")
        )

        # Patch the hash_functions import
        self.patcher = patch("methods.base.hash_functions", self.hash_functions_mock)
        self.patcher.start()

    def tearDown(self) -> None:
        """Clean up after each test method."""
        self.patcher.stop()

    def test_init_valid_parameters(self):
        """Test initialization with valid parameters."""
        initial_capacity = 16
        max_load_factor = 0.75

        hash_set = HashTableChecker(
            initial_capacity=initial_capacity, max_load_factor=max_load_factor
        )

        self.assertEqual(hash_set._max_load_factor, max_load_factor)
        self.assertEqual(hash_set._size, 0)

        # num_buckets should be power of two >= initial_capacity
        self.assertGreaterEqual(hash_set._num_buckets, initial_capacity)
        self.assertTrue(
            (hash_set._num_buckets & (hash_set._num_buckets - 1)) == 0
        )  # power of 2
        self.assertGreaterEqual(hash_set._num_buckets, 2)

        # buckets should be initialized correctly
        self.assertEqual(len(hash_set._buckets), hash_set._num_buckets)
        for bucket in hash_set._buckets:
            self.assertEqual(bucket, [])

    def test_init_invalid_initial_capacity(self):
        """Test initialization with invalid initial_capacity."""
        with self.assertRaises(ValueError):
            HashTableChecker(0)
        with self.assertRaises(ValueError):
            HashTableChecker(-1)

    def test_init_invalid_max_load_factor(self):
        """Test initialization with invalid max_load_factor."""
        with self.assertRaises(ValueError):
            HashTableChecker(16, max_load_factor=0.0)
        with self.assertRaises(ValueError):
            HashTableChecker(16, max_load_factor=1.1)
        with self.assertRaises(ValueError):
            HashTableChecker(16, max_load_factor=-0.1)
        with self.assertRaises(ValueError):
            HashTableChecker(16, max_load_factor=0.05)  # below 0.1

    def test_init_valid_max_load_factor_bounds(self):
        """Test initialization with boundary max_load_factor values."""
        # Test minimum valid value
        hash_set_min = HashTableChecker(16, max_load_factor=0.1)
        self.assertEqual(hash_set_min._max_load_factor, 0.1)

        # Test maximum valid value
        hash_set_max = HashTableChecker(16, max_load_factor=1.0)
        self.assertEqual(hash_set_max._max_load_factor, 1.0)

    def test_index_for_calculation(self):
        """Test _index_for method returns valid bucket index."""
        hash_set = HashTableChecker(16)
        login = "test_user"

        index = hash_set._index_for(login)

        # Index should be in valid range
        self.assertGreaterEqual(index, 0)
        self.assertLess(index, hash_set._num_buckets)

        # Should be consistent for same login
        index2 = hash_set._index_for(login)
        self.assertEqual(index, index2)

    def test_add_single_login(self):
        """Test adding a single login."""
        hash_set = HashTableChecker(16)
        result = hash_set.add("user1")

        self.assertTrue(result)
        self.assertEqual(hash_set._size, 1)
        self.assertTrue(hash_set.contains("user1"))

    def test_add_multiple_logins(self):
        """Test adding multiple logins."""
        hash_set = HashTableChecker(16)
        logins = ["user1", "user2", "admin", "guest"]

        for login in logins:
            result = hash_set.add(login)
            self.assertTrue(result)

        self.assertEqual(hash_set._size, len(logins))

        # All logins should be found
        for login in logins:
            self.assertTrue(hash_set.contains(login))

    def test_contains_existing_login(self):
        """Test contains returns True for existing logins."""
        hash_set = HashTableChecker(16)
        test_logins = ["user1", "user2", "admin"]

        for login in test_logins:
            hash_set.add(login)

        for login in test_logins:
            self.assertTrue(hash_set.contains(login))

    def test_contains_non_existing_login(self):
        """Test contains returns False for non-existing logins."""
        hash_set = HashTableChecker(16)
        hash_set.add("existing_user")

        non_existing = ["missing", "user3", "nonexistent"]
        for login in non_existing:
            self.assertFalse(hash_set.contains(login))

    def test_delete_existing_login(self):
        """Test deleting existing login removes it."""
        hash_set = HashTableChecker(16)
        login = "user1"

        hash_set.add(login)
        self.assertTrue(hash_set.contains(login))

        result = hash_set.delete(login)
        self.assertTrue(result)
        self.assertFalse(hash_set.contains(login))
        self.assertEqual(hash_set._size, 0)

    def test_delete_non_existing_login(self):
        """Test deleting non-existing login returns False."""
        hash_set = HashTableChecker(16)
        hash_set.add("existing_user")
        initial_size = hash_set._size

        result = hash_set.delete("non_existing")
        self.assertFalse(result)
        self.assertEqual(hash_set._size, initial_size)

    def test_delete_from_empty_set(self):
        """Test deleting from empty set returns False."""
        hash_set = HashTableChecker(16)
        result = hash_set.delete("any_login")
        self.assertFalse(result)
        self.assertEqual(hash_set._size, 0)

    def test_resize_mechanism(self):
        """Test that resizing occurs when load factor is exceeded."""
        # Create a small hash set with low load factor to trigger resize quickly
        initial_capacity = 4
        max_load_factor = 0.5  # resize when size > 2
        hash_set = HashTableChecker(initial_capacity, max_load_factor)

        initial_buckets = hash_set._num_buckets
        self.assertEqual(initial_buckets, 4)  # power of 2 >= 4

        # Add items until resize is triggered
        # Load factor threshold: 4 * 0.5 = 2, so 3rd item should trigger resize
        hash_set.add("user1")
        hash_set.add("user2")
        self.assertEqual(hash_set._num_buckets, 4)  # no resize yet

        hash_set.add("user3")  # should trigger resize
        self.assertEqual(hash_set._num_buckets, 8)  # doubled

        # All items should still be accessible
        self.assertTrue(hash_set.contains("user1"))
        self.assertTrue(hash_set.contains("user2"))
        self.assertTrue(hash_set.contains("user3"))
        self.assertEqual(hash_set._size, 3)

    def test_resize_preserves_all_data(self):
        """Test that resize operation preserves all existing data correctly."""
        hash_set = HashTableChecker(4, max_load_factor=0.5)

        # Add enough items to trigger multiple resizes
        logins = [f"user{i}" for i in range(10)]
        for login in logins:
            hash_set.add(login)

        # All items should be present
        for login in logins:
            self.assertTrue(hash_set.contains(login))

        self.assertEqual(hash_set._size, len(logins))
        self.assertGreater(hash_set._num_buckets, 4)  # should have resized

    def test_chain_collision_handling(self):
        """Test handling of hash collisions (multiple items in same bucket)."""

        # Mock hash function to create collisions
        def colliding_hash(data):
            return 0  # always return same hash

        with patch.object(
            HashTableChecker, "_get_hash_function", return_value=colliding_hash
        ):
            hash_set = HashTableChecker(16)

            # Add multiple items that all hash to same bucket
            logins = ["user1", "user2", "user3"]
            for login in logins:
                hash_set.add(login)

            # All should be in the same chain (bucket 0)
            self.assertEqual(len(hash_set._buckets[0]), 3)

            # All should be findable
            for login in logins:
                self.assertTrue(hash_set.contains(login))

            # Delete one and verify others remain
            hash_set.delete("user2")
            self.assertFalse(hash_set.contains("user2"))
            self.assertTrue(hash_set.contains("user1"))
            self.assertTrue(hash_set.contains("user3"))
            self.assertEqual(hash_set._size, 2)

    def test_edge_case_minimal_capacity(self):
        """Test initialization with minimal capacity."""
        hash_set = HashTableChecker(1)  # should become 2 (min power of 2)
        self.assertEqual(hash_set._num_buckets, 2)

        self.assertTrue(hash_set.add("user1"))
        self.assertTrue(hash_set.contains("user1"))
        self.assertTrue(hash_set.delete("user1"))
        self.assertFalse(hash_set.contains("user1"))

    def test_hash_function_setup(self):
        """Test hash function setup with different hash function names."""
        # Mock another hash function
        self.hash_functions_mock.md5 = lambda _: 12345

        hash_set = HashTableChecker(16, hash_name="md5")

        # Should work without error
        self.assertTrue(hash_set.add("test"))
        self.assertTrue(hash_set.contains("test"))

    def test_hash_function_setup_undefined(self):
        """Test hash function setup with undefined hash function."""
        self.hash_functions_mock.undefined_hash = None
        with self.assertRaises(ValueError):
            HashTableChecker(16, hash_name="undefined_hash")

    def test_size_accuracy(self):
        """Test that _size accurately tracks number of unique items."""
        hash_set = HashTableChecker(16)

        # Add unique items
        for i in range(5):
            hash_set.add(f"user{i}")
        self.assertEqual(hash_set._size, 5)

        # Add duplicates (should not increase size)
        for i in range(3):
            hash_set.add(f"user{i}")
        self.assertEqual(hash_set._size, 5)

        # Delete some
        for i in range(2):
            hash_set.delete(f"user{i}")
        self.assertEqual(hash_set._size, 3)

        # Add more unique
        for i in range(5, 8):
            hash_set.add(f"user{i}")
        self.assertEqual(hash_set._size, 6)

    def test_large_number_of_operations(self):
        """Test with a larger number of operations to verify correctness."""
        hash_set = HashTableChecker(16)
        total_items = 100

        # Add items
        for i in range(total_items):
            hash_set.add(f"user{i}")

        self.assertEqual(hash_set._size, total_items)

        # Verify all are present
        for i in range(total_items):
            self.assertTrue(hash_set.contains(f"user{i}"))

        # Delete half
        for i in range(0, total_items, 2):
            self.assertTrue(hash_set.delete(f"user{i}"))

        # Verify remaining
        for i in range(total_items):
            expected = i % 2 == 1  # odd indices should remain
            self.assertEqual(hash_set.contains(f"user{i}"), expected)

        self.assertEqual(hash_set._size, total_items // 2)

    def test_case_sensitivity(self):
        """Test that contains is case-sensitive."""
        hash_set = HashTableChecker(16)
        hash_set.add("User")
        self.assertTrue(hash_set.contains("User"))
        self.assertFalse(hash_set.contains("user"))
        self.assertFalse(hash_set.contains("USER"))

    def test_empty_string_handling(self):
        """Test handling of empty strings."""
        hash_set = HashTableChecker(16)

        hash_set.add("")
        self.assertTrue(hash_set.contains(""))
        self.assertEqual(hash_set._size, 1)

        hash_set.add("non_empty")
        self.assertTrue(hash_set.contains("non_empty"))

        hash_set.delete("")
        self.assertFalse(hash_set.contains(""))
        self.assertTrue(hash_set.contains("non_empty"))
        self.assertEqual(hash_set._size, 1)


if __name__ == "__main__":
    unittest.main()
