import math
import unittest
from unittest.mock import patch, MagicMock
from methods.bloom_filter_checker import BloomFilterChecker


class TestBloomFilterChecker(unittest.TestCase):
    """Unit tests for BloomFilterChecker class."""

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
        capacity = 1000
        error_rate = 0.01

        bloom = BloomFilterChecker(capacity, error_rate)

        self.assertEqual(bloom.capacity, capacity)
        self.assertEqual(bloom.error_rate, error_rate)
        self.assertGreater(bloom.m, 0)  # bit array size
        self.assertGreaterEqual(bloom.k, 1)  # number of hash functions
        self.assertEqual(bloom._inserted, 0)
        self.assertEqual(len(bloom._bits), (bloom.m + 7) // 8)

    def test_init_invalid_capacity(self):
        """Test initialization with invalid capacity."""
        with self.assertRaises(ValueError):
            BloomFilterChecker(0)
        with self.assertRaises(ValueError):
            BloomFilterChecker(-1)

    def test_init_invalid_error_rate(self):
        """Test initialization with invalid error rate."""
        with self.assertRaises(ValueError):
            BloomFilterChecker(100, 0.0)
        with self.assertRaises(ValueError):
            BloomFilterChecker(100, 1.0)
        with self.assertRaises(ValueError):
            BloomFilterChecker(100, -0.1)
        with self.assertRaises(ValueError):
            BloomFilterChecker(100, 1.5)

    def test_init_same_hash_functions(self):
        """Test initialization with same hash function names."""
        bloom = BloomFilterChecker(100, 0.01, "sha256", "sha256")

        # Should create two different hash functions using prefixes
        test_data = b"test"
        h1 = bloom._first_hash(test_data)
        h2 = bloom._second_hash(test_data)
        self.assertNotEqual(h1, h2)

    def test_init_different_hash_functions(self):
        """Test initialization with different hash function names."""
        # Mock another hash function
        self.hash_functions_mock.md5 = lambda _: 12345

        bloom = BloomFilterChecker(100, 0.01, "sha256", "md5")

        test_data = b"test"
        h2 = bloom._second_hash(test_data)

        # Should use different hash functions
        self.assertEqual(h2, 12345)

    def test_init_undefined_hash_function(self):
        """Test initialization with undefined hash function."""
        # Ensure that accessing 'undefined_hash' on the mock returns None
        self.hash_functions_mock.undefined_hash = None
        with self.assertRaises(ValueError):
            BloomFilterChecker(100, 0.01, "undefined_hash", "sha256")
        with self.assertRaises(ValueError):
            BloomFilterChecker(100, 0.01, "sha256", "undefined_hash")

    def test_add_single_login(self):
        """Test adding a single login."""
        bloom = BloomFilterChecker(100, 0.01)
        result = bloom.add("user1")

        self.assertTrue(result)
        self.assertEqual(bloom._inserted, 1)

        # Should contain the login (no false negatives)
        self.assertTrue(bloom.contains("user1"))

    def test_add_multiple_logins(self):
        """Test adding multiple logins."""
        bloom = BloomFilterChecker(1000, 0.01)
        logins = ["user1", "user2", "user3", "admin"]

        for login in logins:
            bloom.add(login)

        self.assertEqual(bloom._inserted, len(logins))

        # All added logins should be found (no false negatives)
        for login in logins:
            self.assertTrue(bloom.contains(login))

    def test_contains_non_existing_login(self):
        """Test contains returns False or True (false positive) for non-existing logins."""
        bloom = BloomFilterChecker(100, 0.01)
        bloom.add("existing_user")

        # Non-existing login might return False or True (false positive)
        # Can't guarantee it will be False, but can test the behavior
        result = bloom.contains("non_existing")
        self.assertIsInstance(result, bool)  # Should be boolean

    def test_no_false_negatives(self):
        """Test that there are no false negatives (added items are always found)."""
        bloom = BloomFilterChecker(1000, 0.01)
        test_logins = [f"user{i}" for i in range(100)]

        # Add all logins
        for login in test_logins:
            bloom.add(login)

        # All should be found (no false negatives)
        for login in test_logins:
            self.assertTrue(bloom.contains(login), f"False negative for {login}")

    def test_estimated_false_positive_rate_empty(self):
        """Test false positive rate when no items are inserted."""
        bloom = BloomFilterChecker(100, 0.01)
        self.assertEqual(bloom.estimated_false_positive_rate(), 0.0)

    def test_estimated_false_positive_rate_after_insertion(self):
        """Test false positive rate calculation after insertion."""
        capacity = 100
        error_rate = 0.01
        bloom = BloomFilterChecker(capacity, error_rate)

        # Add some items
        for i in range(50):
            bloom.add(f"user{i}")

        # Should have a positive false positive rate
        fpr = bloom.estimated_false_positive_rate()
        self.assertGreater(fpr, 0.0)
        self.assertLessEqual(fpr, 1.0)

    def test_bit_array_operations(self):
        """Test internal bit array operations."""
        bloom = BloomFilterChecker(100, 0.01)

        # Test _set_bit and _get_bit
        pos = 42
        self.assertEqual(bloom._get_bit(pos), 0)

        bloom._set_bit(pos)
        self.assertEqual(bloom._get_bit(pos), 1)

        # Setting again should still be 1
        bloom._set_bit(pos)
        self.assertEqual(bloom._get_bit(pos), 1)

    def test_hash_positions_generation(self):
        """Test that _hash_positions generates k positions."""
        bloom = BloomFilterChecker(100, 0.01)
        login = "test_user"

        positions = list(bloom._hash_positions(login))
        self.assertEqual(len(positions), bloom.k)

        # All positions should be within [0, m)
        for pos in positions:
            self.assertGreaterEqual(pos, 0)
            self.assertLess(pos, bloom.m)

    def test_hash_positions_consistency(self):
        """Test that _hash_positions returns same positions for same login."""
        bloom = BloomFilterChecker(100, 0.01)
        login = "consistent_user"

        positions1 = list(bloom._hash_positions(login))
        positions2 = list(bloom._hash_positions(login))

        self.assertEqual(positions1, positions2)

    def test_add_increments_counter(self):
        """Test that add increments the inserted counter."""
        bloom = BloomFilterChecker(100, 0.01)
        initial_count = bloom._inserted

        bloom.add("user1")
        self.assertEqual(bloom._inserted, initial_count + 1)

        bloom.add("user2")
        self.assertEqual(bloom._inserted, initial_count + 2)

    def test_contains_empty_bloom(self):
        """Test contains on empty Bloom filter."""
        bloom = BloomFilterChecker(100, 0.01)

        # Should return False for any query on empty filter
        self.assertFalse(bloom.contains("any_login"))

    def test_large_capacity_initialization(self):
        """Test initialization with large capacity."""
        large_capacity = 1000000
        bloom = BloomFilterChecker(large_capacity, 0.001)

        self.assertEqual(bloom.capacity, large_capacity)
        self.assertGreater(bloom.m, large_capacity)  # bit array should be larger
        self.assertGreaterEqual(bloom.k, 1)

    def test_edge_case_minimal_capacity(self):
        """Test initialization with minimal capacity."""
        bloom = BloomFilterChecker(1, 0.01)

        self.assertEqual(bloom.capacity, 1)
        self.assertGreater(bloom.m, 0)
        self.assertEqual(bloom.k, 7)  # Should be reasonable for small capacity

    def test_hash_function_prefix_differentiation(self):
        """Test that same hash function with different prefixes produces different results."""
        bloom = BloomFilterChecker(100, 0.01, "sha256", "sha256")

        test_data = b"test_data"
        h1 = bloom._first_hash(test_data)
        h2 = bloom._second_hash(test_data)

        # Should be different due to different prefixes (\x00 vs \x01)
        self.assertNotEqual(h1, h2)

    def test_false_positive_rate_theoretical_vs_actual(self):
        """Test that actual false positive rate is close to theoretical."""
        capacity = 1000
        error_rate = 0.01
        bloom = BloomFilterChecker(capacity, error_rate)

        # Fill to capacity
        for i in range(capacity):
            bloom.add(f"user{i}")

        theoretical_fpr = bloom.estimated_false_positive_rate()

        # Test with many non-existing items
        test_count = 10000
        false_positives = 0
        for i in range(test_count):
            if bloom.contains(f"nonexistent{i}"):
                false_positives += 1

        actual_fpr = false_positives / test_count

        # Actual FPR should be reasonably close to theoretical
        # (allowing for statistical variation)
        self.assertLess(actual_fpr, 0.05)  # Should be less than 5% for 1% target
        self.assertGreaterEqual(actual_fpr, 0.0)  # Can't be negative
        self.assertLessEqual(
            math.fabs(actual_fpr - theoretical_fpr), 0.02
        )  # Should be less than 2% from theoretical target


if __name__ == "__main__":
    unittest.main()
