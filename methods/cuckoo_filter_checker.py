import math
import random
from typing import List, Optional
from methods.base import LoginChecker
from utils.hash_functions import sha256


class CuckooFilterChecker(LoginChecker):
    """
    Simple Cuckoo filter implementation.
    """

    def __init__(
        self,
        capacity: int,
        bucket_size: int = 1,
        fingerprint_size: int = 16,
        max_kicks: int = 500,
        first_hash_name: Optional[str] = "sha256",
        second_hash_name: Optional[str] = "sha256",
    ) -> None:
        """
        Initialize a Cuckoo Filter checker with the specified parameters.

        Args:
            capacity (int): Expected maximum number of items (n). Must be > 0.
            bucket_size (int, optional): Number of items per bucket. Defaults to 1.
            fingerprint_size (int, optional): Bits per fingerprint (1-64). Defaults to 16.
            max_kicks (int, optional): Maximum number of evictions allowed during insertion. Defaults to 500.
            first_hash_name (str | None, optional): Name of the first hash function. Defaults to 'sha256'.
            second_hash_name (str | None, optional): Name of the second hash function. Defaults to 'sha256'.

        Raises:
            ValueError: If `capacity <= 0` or `fingerprint_size` is not in [1, 64].

        Notes:
            - Number of buckets is chosen as the smallest power of two greater than or equal to capacity / bucket_size.
            - Each bucket stores a small list of integer fingerprints.
            - `_setup_hash_functions` is called to configure hash functions.
        """
        if capacity <= 0:
            raise ValueError("capacity must be > 0")
        if fingerprint_size <= 0 or fingerprint_size > 64:
            raise ValueError("fingerprint_size must be between 1 and 64")

        self.capacity = capacity
        self.bucket_size = bucket_size
        self.fingerprint_size = fingerprint_size
        self.max_kicks = max_kicks
        self._setup_hash_functions(first_hash_name, second_hash_name)

        # Choose number of buckets: at least capacity / bucket_size, rounded up to power-of-two
        initial_buckets = math.ceil(capacity / bucket_size)
        buckets_power_of_two = 1 << (initial_buckets - 1).bit_length()
        self.num_buckets = max(2, buckets_power_of_two)

        # buckets: each is a small list of integer fingerprints
        self._buckets: List[List[int]] = [[] for _ in range(self.num_buckets)]
        self._count = 0

    def _fingerprint(self, login: str) -> int:
        """
        Generate a compact integer fingerprint for a login.

        Args:
            login (str): The username to fingerprint.

        Returns:
            int: Fingerprint in the range [1, 2^f - 1], where `f` is `fingerprint_size`.

        Notes:
            - Computes a cryptographic hash of `login` and extracts the low-order bits.
            - A bitmask `mask = (1 << f) - 1` is used to retain only `f` bits.
              Example: if `f = 12`, mask = `0xFFF` (binary ...0000111111111111).
            - The fingerprint is `fp = digest & mask`.
            - Zero fingerprints are avoided (`fp == 0` → `fp = 1`) to prevent ambiguities
              in lookup or deletion and to maintain non-zero entropy.
        """
        digest = sha256(login.encode("utf-8"))
        mask = (1 << self.fingerprint_size) - 1
        fp = digest & mask
        if fp == 0:
            fp = 1
        return fp

    def _index1(self, login: str) -> int:
        """
        Compute the primary bucket index for a login.

        Args:
            login (str): The username to hash.

        Returns:
            int: Primary bucket index in the range [0, num_buckets - 1].

        Notes:
            - The login is hashed using the first hash function (`_first_hash`) to produce a large integer.
            - Given that the `num_buckets` is a power of two, `h & (num_buckets - 1)` is equivalent to
              `h % num_buckets` but faster, selecting the low-order bits required for the index.
        """
        h = self._first_hash(login.encode("utf-8"))
        return h & (self.num_buckets - 1)

    def _index2(self, index: int, fingerprint: int) -> int:
        """
        Compute the alternate bucket index for a fingerprint given a primary index.

        Args:
            index (int): Primary bucket index.
            fingerprint (int): Fingerprint of the item.

        Returns:
            int: Alternate bucket index in the range [0, num_buckets - 1].

        Notes:
            - The alternate index depends on the fingerprint, so the pair (index1, index2)
              depends only on the fingerprint and not the original item hash.
            - Convert `fingerprint` to bytes and hash it using the second hash function
              to produce a spread value `h`.
            - Compute `alt = index XOR (h & (num_buckets - 1))`. XOR:
                * Produces a distinct index with high probability.
                * Is symmetric: swapping `index` and `alt` with the same fingerprint gives the same result.
            - Mask with `(num_buckets - 1)` to ensure the index stays within range.
            - Fingerprint bytes use `byteorder='little'`. Endianness does not affect correctness
              as long as hashing is consistent.
        """
        fp_bytes = fingerprint.to_bytes(
            (self.fingerprint_size + 7) // 8, byteorder="little"
        )
        h = self._second_hash(fp_bytes)
        alt = (index ^ (h & (self.num_buckets - 1))) & (self.num_buckets - 1)
        return alt

    def add(self, login: str) -> bool:
        fp = self._fingerprint(login)
        i1 = self._index1(login)
        i2 = self._index2(i1, fp)

        # Try direct insert
        if len(self._buckets[i1]) < self.bucket_size:
            self._buckets[i1].append(fp)
            self._count += 1
            return True
        if len(self._buckets[i2]) < self.bucket_size:
            self._buckets[i2].append(fp)
            self._count += 1
            return True

        # Eviction loop (cuckoo)
        cur_index = random.choice([i1, i2])
        cur_fp = fp
        for _ in range(self.max_kicks):
            # choose a random position to evict
            pos = random.randrange(self.bucket_size)
            if pos < len(self._buckets[cur_index]):
                kicked_fp = self._buckets[cur_index][pos]
                self._buckets[cur_index][pos] = cur_fp
                cur_fp = kicked_fp
            else:
                # bucket shorter than bucket_size, append
                self._buckets[cur_index].append(cur_fp)
                self._count += 1
                return True

            # compute alternate index for the kicked fingerprint
            cur_index = self._index2(cur_index, cur_fp)
            if len(self._buckets[cur_index]) < self.bucket_size:
                self._buckets[cur_index].append(cur_fp)
                self._count += 1
                return True

        # failed to insert after many kicks
        return False

    def contains(self, login: str) -> bool:
        fp = self._fingerprint(login)
        i1 = self._index1(login)
        i2 = self._index2(i1, fp)
        return (fp in self._buckets[i1]) or (fp in self._buckets[i2])

    def delete(self, login: str) -> bool:
        """
        Remove a login from the data structure.

        Args:
            login (str): The username to delete.

        Returns:
            bool: True if the login was removed, False otherwise.
        """
        fp = self._fingerprint(login)
        i1 = self._index1(login)
        i2 = self._index2(i1, fp)
        bucket1 = self._buckets[i1]
        if fp in bucket1:
            bucket1.remove(fp)
            self._count -= 1
            return True
        bucket2 = self._buckets[i2]
        if fp in bucket2:
            bucket2.remove(fp)
            self._count -= 1
            return True
        return False
