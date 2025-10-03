from typing import List, Optional
from methods.base import LoginChecker


class HashSetChecker(LoginChecker):
    """
    Exact membership checker implemented as an explicit hash table (separate chaining).

    Notes:
      - This class compute `h = _hash(login_bytes)` then index = h & (num_buckets - 1).
        The bitmask is equivalent to `h % num_buckets` but faster when `num_buckets`
        is a power of two.
      - Resizing requires rehashing all existing entries into the new bucket array.
    """

    def __init__(
        self,
        initial_capacity: int = 16,
        max_load_factor: float = 0.75,
        hash_name: Optional[str] = "sha256",
    ) -> None:
        if initial_capacity <= 0:
            raise ValueError("initial_capacity must be > 0")
        if not (0.1 <= max_load_factor <= 1.0):
            raise ValueError("max_load_factor should be between 0.1 and 1.0")

        # Choose bucket count as the next power of two >= initial_capacity
        power = 1 << ((initial_capacity - 1).bit_length())
        self._num_buckets: int = max(2, power)

        # buckets: list of lists (each inner list is a chain of stored strings)
        self._buckets: List[List[str]] = [[] for _ in range(self._num_buckets)]
        self._hash = self._get_hash_function(hash_name)

        self._size: int = 0  # number of stored elements
        self._max_load_factor = max_load_factor

    def _index_for(self, login: str) -> int:
        """
        Compute bucket index for `login` using passed hash function and bitmasking.

        Steps:
          - encode login to bytes
          - compute integer hash
          - use bitmask `self._num_buckets - 1` to get index in [0, num_buckets-1]
            (valid because num_buckets is power of two)

        Using bitmask is equivalent to modulo for power-of-two sizes, but avoids
        the more expensive division operation.
        """
        h = self._hash(login.encode("utf-8"))
        return h & (self._num_buckets - 1)

    def _resize_if_needed(self) -> None:
        """
        Grow the bucket array (double size) if load factor exceeded.

        Rehashes all existing items into the new buckets.
        """
        if (self._size / self._num_buckets) <= self._max_load_factor:
            return  # no resize needed

        old_buckets = self._buckets
        new_num_buckets = self._num_buckets * 2
        new_buckets: List[List[str]] = [[] for _ in range(new_num_buckets)]

        # Recompute indices for every element into the larger bucket array.
        # Keep using the same hashing function and bitmasking with the new bucket mask.
        for chain in old_buckets:
            for item in chain:
                h = self._hash(item.encode("utf-8"))
                idx = h & (new_num_buckets - 1)
                new_buckets[idx].append(item)

        self._buckets = new_buckets
        self._num_buckets = new_num_buckets

    def add(self, login: str) -> bool:
        """
        Insert `login` into the hash table.

        Returns:
          True if the login is present after the call (either newly inserted or already existed).
        """
        # Compute target bucket index
        idx = self._index_for(login)
        chain = self._buckets[idx]

        # Check if already present
        for existing in chain:
            if existing == login:
                return True

        # Not present so append to chain
        chain.append(login)
        self._size += 1

        # Resize if the load factor is too high
        self._resize_if_needed()
        return True

    def contains(self, login: str) -> bool:
        """Exact membership test using the computed bucket index and a chain scan."""
        idx = self._index_for(login)
        chain = self._buckets[idx]
        for existing in chain:
            if existing == login:
                return True
        return False

    def delete(self, login: str) -> bool:
        """Remove `login` if present. Return True if removed, False otherwise."""
        idx = self._index_for(login)
        chain = self._buckets[idx]
        for i, existing in enumerate(chain):
            if existing == login:
                # remove by index for O(1) amortized cost on the chain list
                chain.pop(i)
                self._size -= 1
                return True
        return False
