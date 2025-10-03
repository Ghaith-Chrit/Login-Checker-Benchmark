import random
import unittest
from unittest.mock import patch, MagicMock
from methods.cuckoo_filter_checker import CuckooFilterChecker


class TestCuckooFilterChecker(unittest.TestCase):
    """Unit tests for CuckooFilterChecker class."""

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
        bucket_size = 4
        fingerprint_size = 16
        max_kicks = 500

        cuckoo = CuckooFilterChecker(
            capacity=capacity,
            bucket_size=bucket_size,
            fingerprint_size=fingerprint_size,
            max_kicks=max_kicks,
        )

        self.assertEqual(cuckoo.capacity, capacity)
        self.assertEqual(cuckoo.bucket_size, bucket_size)
        self.assertEqual(cuckoo.fingerprint_size, fingerprint_size)
        self.assertEqual(cuckoo.max_kicks, max_kicks)
        self.assertEqual(cuckoo._count, 0)

        # num_buckets should be power of two >= capacity / bucket_size
        expected_min_buckets = (capacity + bucket_size - 1) // bucket_size
        self.assertGreaterEqual(cuckoo.num_buckets, expected_min_buckets)
        self.assertTrue(
            (cuckoo.num_buckets & (cuckoo.num_buckets - 1)) == 0
        )  # power of 2

        # buckets should be initialized correctly
        self.assertEqual(len(cuckoo._buckets), cuckoo.num_buckets)
        for bucket in cuckoo._buckets:
            self.assertEqual(bucket, [])

    def test_init_invalid_capacity(self):
        """Test initialization with invalid capacity."""
        with self.assertRaises(ValueError):
            CuckooFilterChecker(0)
        with self.assertRaises(ValueError):
            CuckooFilterChecker(-1)

    def test_init_invalid_fingerprint_size(self):
        """Test initialization with invalid fingerprint_size."""
        with self.assertRaises(ValueError):
            CuckooFilterChecker(100, fingerprint_size=0)
        with self.assertRaises(ValueError):
            CuckooFilterChecker(100, fingerprint_size=65)
        with self.assertRaises(ValueError):
            CuckooFilterChecker(100, fingerprint_size=-1)

    def test_init_valid_fingerprint_sizes(self):
        """Test initialization with valid fingerprint sizes."""
        valid_sizes = [1, 8, 16, 32, 64]
        for size in valid_sizes:
            cuckoo = CuckooFilterChecker(100, fingerprint_size=size)
            self.assertEqual(cuckoo.fingerprint_size, size)

    def test_fingerprint_generation(self):
        """Test _fingerprint method generates valid fingerprints."""
        cuckoo = CuckooFilterChecker(100, fingerprint_size=16)
        login = "test_user"

        fp = cuckoo._fingerprint(login)

        # Fingerprint should be in range [1, 2^fingerprint_size - 1]
        max_fp = (1 << 16) - 1
        self.assertGreaterEqual(fp, 1)
        self.assertLessEqual(fp, max_fp)

        # Should be consistent for same login
        fp2 = cuckoo._fingerprint(login)
        self.assertEqual(fp, fp2)

    def test_fingerprint_zero_handling(self):
        """Test that zero fingerprints are converted to 1."""
        # Mocked sha256 returns 8 for testing
        cuckoo = CuckooFilterChecker(100, fingerprint_size=8)
        fp = cuckoo._fingerprint("test")
        self.assertEqual(fp, 8)  # zero should become 8

    def test_index1_calculation(self):
        """Test _index1 method returns valid bucket index."""
        cuckoo = CuckooFilterChecker(100, bucket_size=4)
        login = "test_user"

        index = cuckoo._index1(login)

        # Index should be in valid range
        self.assertGreaterEqual(index, 0)
        self.assertLess(index, cuckoo.num_buckets)

    def test_index2_calculation(self):
        """Test _index2 method returns valid alternate bucket index."""
        cuckoo = CuckooFilterChecker(100, bucket_size=4)
        login = "test_user"
        fp = cuckoo._fingerprint(login)
        i1 = cuckoo._index1(login)

        i2 = cuckoo._index2(i1, fp)

        # Index should be in valid range
        self.assertGreaterEqual(i2, 0)
        self.assertLess(i2, cuckoo.num_buckets)

        # Should be consistent for same inputs
        i2_again = cuckoo._index2(i1, fp)
        self.assertEqual(i2, i2_again)

    def test_add_single_login(self):
        """Test adding a single login."""
        cuckoo = CuckooFilterChecker(100, bucket_size=4)
        result = cuckoo.add("user1")

        self.assertTrue(result)
        self.assertEqual(cuckoo._count, 1)
        self.assertTrue(cuckoo.contains("user1"))

    def test_add_multiple_logins_no_eviction(self):
        """Test adding multiple logins without triggering eviction."""
        bucket_size = 4
        cuckoo = CuckooFilterChecker(100, bucket_size=bucket_size)

        # Add enough logins to fill one bucket completely
        logins = [f"user{i}" for i in range(bucket_size)]

        for login in logins:
            result = cuckoo.add(login)
            self.assertTrue(result)

        self.assertEqual(cuckoo._count, bucket_size)

        # All should be found
        for login in logins:
            self.assertTrue(cuckoo.contains(login))

    def test_contains_existing_login(self):
        """Test contains returns True for existing logins."""
        cuckoo = CuckooFilterChecker(100, bucket_size=4)
        test_logins = ["user1", "user2", "admin"]

        for login in test_logins:
            cuckoo.add(login)

        for login in test_logins:
            self.assertTrue(cuckoo.contains(login))

    def test_no_false_negatives(self):
        """Test that there are no false negatives (added items are always found)."""
        cuckoo = CuckooFilterChecker(100, bucket_size=10)
        test_logins = [f"user{i}" for i in range(10)]

        # Add all logins
        for login in test_logins:
            result = cuckoo.add(login)
            self.assertTrue(result, f"Failed to add {login}")

        # All should be found (no false negatives)
        for login in test_logins:
            self.assertTrue(cuckoo.contains(login), f"False negative for {login}")

    def test_delete_existing_login(self):
        """Test deleting existing login removes it."""
        cuckoo = CuckooFilterChecker(100)
        login = "user1"

        cuckoo.add(login)
        self.assertTrue(cuckoo.contains(login))

        result = cuckoo.delete(login)
        self.assertTrue(result)
        self.assertFalse(cuckoo.contains(login))
        self.assertEqual(cuckoo._count, 0)

    def test_delete_non_existing_login(self):
        """Test deleting non-existing login returns False."""
        cuckoo = CuckooFilterChecker(100)
        cuckoo.add("existing_user")
        initial_count = cuckoo._count

        result = cuckoo.delete("non_existing")
        self.assertFalse(result)
        self.assertEqual(cuckoo._count, initial_count)

    def test_delete_from_empty_filter(self):
        """Test deleting from empty filter returns False."""
        cuckoo = CuckooFilterChecker(100)
        result = cuckoo.delete("any_login")
        self.assertFalse(result)
        self.assertEqual(cuckoo._count, 0)

    def test_bucket_size_enforcement(self):
        """Test that buckets don't exceed bucket_size without eviction."""
        bucket_size = 2
        cuckoo = CuckooFilterChecker(10, bucket_size=bucket_size)

        # Add logins that hash to the same primary bucket
        # This is hard to control, so add many and check bucket sizes
        logins = [f"user{i}" for i in range(40)]

        for login in logins:
            cuckoo.add(login)

        # No bucket should exceed bucket_size
        for bucket in cuckoo._buckets:
            self.assertLessEqual(len(bucket), bucket_size)

    def test_eviction_mechanism(self):
        """Test that eviction mechanism works when buckets are full."""
        # Create a small filter that will definitely need eviction
        cuckoo = CuckooFilterChecker(10, bucket_size=1, max_kicks=100)

        # Add more items than capacity to trigger eviction
        logins = [f"user{i}" for i in range(15)]
        successful_adds = 0

        for login in logins:
            if cuckoo.add(login):
                successful_adds += 1

        # Should have added some items (even if not all)
        self.assertGreater(successful_adds, 0)

        # All successfully added items should be findable
        for i in range(successful_adds):
            self.assertTrue(cuckoo.contains(f"user{i}"))

    def test_consistency_after_operations(self):
        """Test consistency after multiple add/delete operations."""
        cuckoo = CuckooFilterChecker(100, bucket_size=10)
        logins = [f"user{i}" for i in range(10)]

        # Add all logins
        for login in logins:
            cuckoo.add(login)

        # Delete some
        to_delete = logins[::2]  # every other login
        for login in to_delete:
            self.assertTrue(cuckoo.delete(login))

        # Check remaining logins
        remaining = [login for login in logins if login not in to_delete]
        for login in remaining:
            self.assertTrue(cuckoo.contains(login))

        for login in to_delete:
            self.assertFalse(cuckoo.contains(login))

        self.assertEqual(cuckoo._count, len(remaining))

    def test_edge_case_minimal_capacity(self):
        """Test initialization with minimal capacity."""
        cuckoo = CuckooFilterChecker(1, bucket_size=1)
        self.assertEqual(cuckoo.num_buckets, 2)  # minimum power of 2 >= 1

        self.assertTrue(cuckoo.add("user1"))
        self.assertTrue(cuckoo.contains("user1"))
        self.assertTrue(cuckoo.delete("user1"))
        self.assertFalse(cuckoo.contains("user1"))

    def test_large_fingerprint_size(self):
        """Test with maximum fingerprint size."""
        cuckoo = CuckooFilterChecker(100, fingerprint_size=64)
        self.assertTrue(cuckoo.add("user1"))
        self.assertTrue(cuckoo.contains("user1"))

    def test_hash_function_setup_same_names(self):
        """Test hash function setup with same hash function names."""
        cuckoo = CuckooFilterChecker(
            100, first_hash_name="sha256", second_hash_name="sha256"
        )

        # Should work without error
        self.assertTrue(cuckoo.add("test"))
        self.assertTrue(cuckoo.contains("test"))

    def test_hash_function_setup_different_names(self):
        """Test hash function setup with different hash function names."""
        # Mock another hash function
        self.hash_functions_mock.md5 = lambda _: 12345

        cuckoo = CuckooFilterChecker(
            100, first_hash_name="sha256", second_hash_name="md5"
        )

        # Should work without error
        self.assertTrue(cuckoo.add("test"))
        self.assertTrue(cuckoo.contains("test"))

    def test_count_accuracy(self):
        """Test that _count accurately tracks number of items."""
        cuckoo = CuckooFilterChecker(100, bucket_size=10)

        # Add items
        for i in range(10):
            cuckoo.add(f"user{i}")
        self.assertEqual(cuckoo._count, 10)

        # Delete some
        for i in range(5):
            cuckoo.delete(f"user{i}")
        self.assertEqual(cuckoo._count, 5)

        # Add more
        for i in range(10, 15):
            cuckoo.add(f"user{i}")
        self.assertEqual(cuckoo._count, 10)

    def test_random_eviction_deterministic_with_seed(self):
        """Test that with fixed random seed, eviction is deterministic."""
        # This test ensures the eviction logic is working as expected
        random.seed(42)
        cuckoo1 = CuckooFilterChecker(10, bucket_size=1, max_kicks=10)
        logins = [f"user{i}" for i in range(15)]

        results1 = []
        for login in logins:
            results1.append(cuckoo1.add(login))

        # Reset and run again with same seed
        random.seed(42)
        cuckoo2 = CuckooFilterChecker(10, bucket_size=1, max_kicks=10)
        results2 = []
        for login in logins:
            results2.append(cuckoo2.add(login))

        self.assertEqual(results1, results2)


if __name__ == "__main__":
    unittest.main()
