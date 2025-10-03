from typing import List, Optional
from methods.base import LoginChecker


class HashTableChecker(LoginChecker):
    """
    Exact membership checker implemented as an explicit hash table (separate chaining).
    """

    def __init__(
        self,
        initial_capacity: int = 16,
        max_load_factor: float = 0.75,
        hash_name: Optional[str] = "sha256",
    ) -> None:
        """
        Initialize a simple hash table with chaining.

        Args:
            initial_capacity (int, optional): Initial number of buckets. Must be > 0. Defaults to 16.
            max_load_factor (float, optional): Maximum load factor before resizing. Must be between 0.1 and 1.0. Defaults to 0.75.
            hash_name (str | None, optional): Name of the hash function to use. Defaults to 'sha256'.

        Raises:
            ValueError: If `initial_capacity` <= 0 or `max_load_factor` is outside [0.1, 1.0].

        Notes:
            - Number of buckets is rounded up to the next power of two, minimum 2.
            - Buckets are implemented as a list of lists (chaining for collisions).
            - `_size` tracks the number of stored elements.
            - `_hash` is set to the specified hash function.
        """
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
        Compute the bucket index for a given login using the hash function.

        Args:
            login (str): The username to hash.

        Returns:
            int: Bucket index in the range [0, num_buckets - 1].

        Notes:
            - The login is encoded to bytes and hashed using the configured hash function.
            - A bitmask `self._num_buckets - 1` is applied to obtain the index.
              This is equivalent to modulo since `num_buckets` is a power of two,
              but is faster than division.
        """
        h = self._hash(login.encode("utf-8"))
        return h & (self._num_buckets - 1)

    def _resize_if_needed(self) -> None:
        """
        Resize the bucket array if the load factor exceeds the maximum allowed.

        Notes:
            - If the current load factor (`_size / _num_buckets`) exceeds `_max_load_factor`,
              the number of buckets is doubled.
            - All existing items are rehashed into the new bucket array.
            - The same hash function is used, with bitmasking adapted for the new number of buckets.
            - This ensures that the average chain length remains low and performance is maintained.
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
        idx = self._index_for(login)
        chain = self._buckets[idx]
        for existing in chain:
            if existing == login:
                return True
        return False

    def delete(self, login: str) -> bool:
        """
        Remove a login from the data structure.

        Args:
            login (str): The username to delete.

        Returns:
            bool: True if the login was removed, False otherwise.
        """
        idx = self._index_for(login)
        chain = self._buckets[idx]
        for i, existing in enumerate(chain):
            if existing == login:
                # remove by index for O(1) amortized cost on the chain list
                chain.pop(i)
                self._size -= 1
                return True
        return False
