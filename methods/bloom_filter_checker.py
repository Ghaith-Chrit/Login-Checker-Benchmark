import math
from typing import Iterator, Optional
from methods.base import LoginChecker


class BloomFilterChecker(LoginChecker):
    """
    Basic Bloom filter implementation.
    """

    def __init__(
        self,
        capacity: int,
        error_rate: float = 0.01,
        first_hash_name: Optional[str] = "sha256",
        second_hash_name: Optional[str] = "sha256",
    ) -> None:
        """
        Initialize a Bloom filter data structure with a given capacity and desired error rate.

        Args:
            capacity (int): Maximum number of elements expected to be stored. Must be > 0.
            error_rate (float, optional): Desired false positive rate (between 0 and 1). Defaults to 0.01.
            first_hash_name (str | None, optional): Name of the first hash function. Defaults to 'sha256'.
            second_hash_name (str | None, optional): Name of the second hash function. Defaults to 'sha256'.

        Raises:
            ValueError: If `capacity` is not positive or `error_rate` is not in (0, 1).

        Notes:
            - Automatically calculates optimal Bloom filter parameters:
                - `m`: number of bits
                - `k`: number of hash functions
            - Initializes a bit array (using `bytearray`) to store the filter.
            - Sets up the hash functions using `_setup_hash_functions`.
        """
        if capacity <= 0:
            raise ValueError("capacity must be > 0")
        if not (0 < error_rate < 1):
            raise ValueError("error_rate must be in (0,1)")

        self.capacity = capacity
        self.error_rate = error_rate
        self._setup_hash_functions(first_hash_name, second_hash_name)

        # Optimal Bloom parameters
        # Set the number of bits
        m_float = -(capacity * math.log(error_rate)) / (math.log(2) ** 2)
        self.m = int(math.ceil(m_float))

        # Set the number of hashes
        k_float = (self.m / capacity) * math.log(2)
        self.k = int(max(1, math.ceil(k_float)))

        # Create a bit array as bytearray (one bit per entry)
        self._bits = bytearray((self.m + 7) // 8)
        self._inserted = 0

    def _set_bit(self, pos: int) -> None:
        """
        Set the bit at the specified position in the bit array to 1.

        Args:
            pos (int): Overall bit position to set.

        Notes:
            - Bits are stored in a `bytearray` (8 bits per byte).
            - `byte_idx = pos // 8` selects the byte containing the target bit.
            - `bit_offset = pos % 8` selects the bit within that byte (0 = least significant bit).
            - A mask `1 << bit_offset` is used to set the target bit.
            Example: if `bit_offset == 3`, mask == `0b00001000` (decimal 8).
            - `self._bits[byte_idx] |= mask` sets the target bit to 1 while preserving others.
        """
        byte_idx = pos // 8
        bit_offset = pos % 8
        mask = 1 << bit_offset
        self._bits[byte_idx] |= mask

    def _get_bit(self, pos: int) -> int:
        """
        Retrieve the value of the bit at the specified position in the bit array.

        Args:
            pos (int): Overall bit position to read.

        Returns:
            int: 0 or 1, representing the value of the bit at `pos`.

        Notes:
            - Bits are stored in a `bytearray` (8 bits per byte).
            - `byte_idx = pos // 8` selects the byte containing the target bit.
            - `bit_offset = pos % 8` selects the bit within that byte (0 = least significant bit).
            - Right-shift the byte by `bit_offset` so the target bit moves to the least significant bit.
              Example: if the byte is `0b10110010` and `bit_offset` is 2, shifted = `0b00101100`.
            - Mask with `& 1` to extract the value of the target bit (0 or 1).
        """
        byte_idx = pos // 8
        bit_offset = pos % 8
        return (self._bits[byte_idx] >> bit_offset) & 1

    def _hash_positions(self, login: str) -> Iterator[int]:
        """
        Generate `k` bit positions for a login using double hashing.

        Args:
            login (str): The username to hash.

        Returns:
            Iterator[int]: An iterator over `k` bit positions in the range [0, m).

        Notes:
            - Uses double hashing to efficiently compute multiple positions:
              `pos_i = (h1 + i * h2) % m`.
            - Reduces the computational cost compared to using `k` independent hash functions.
            - These positions are used to set or check bits in the Bloom filter.
        """
        b = login.encode("utf-8")
        h1 = self._first_hash(b)
        h2 = self._second_hash(b) or 1
        for i in range(self.k):
            yield (h1 + i * h2) % self.m

    def add(self, login: str) -> bool:
        for pos in self._hash_positions(login):
            self._set_bit(pos)
        self._inserted += 1
        return True

    def contains(self, login: str) -> bool:
        return all(self._get_bit(pos) for pos in self._hash_positions(login))

    def estimated_false_positive_rate(self) -> float:
        """
        Compute the theoretical current false positive rate of the Bloom filter.

        Returns:
            float: Estimated probability that `contains()` returns True for an element
                   that has not been added.

        Notes:
            - Calculated using the formula:
              `p = (1 - exp(-k * n / m))^k`, where:
                - `n` is the number of inserted elements,
                - `m` is the number of bits in the filter,
                - `k` is the number of hash functions.
            - Returns 0.0 if no elements have been inserted (`n == 0`).
        """
        n = self._inserted
        if n == 0:
            return 0.0
        return (1 - math.exp(-(self.k * n) / self.m)) ** self.k
