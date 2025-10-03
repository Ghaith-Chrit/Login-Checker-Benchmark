from typing import List, Tuple
from methods.base import LoginChecker


class BinarySearchChecker(LoginChecker):
    """
    Sorted array implementation that uses binary search for lookups.
    """

    def __init__(self) -> None:
        """
        Create an instance of BinarySearchChecker
        """
        self._sorted: List[str] = []

    def _find_index(self, login: str) -> Tuple[bool, int]:
        """
        Perform a manual binary search on a sorted list of logins.

        Args:
            login (str): The value to search for in the sorted list.

        Returns:
            tuple:
                found (bool): True if `login` exists in the list, False otherwise.
                index (int):
                    - If `found` is True, the index where `login` is located.
                    - If `found` is False, the insertion point where `login` should be
                      inserted to maintain sorted order (i.e., the first index >= login).

        Notes:
            - Uses a half-open interval [lo, hi) where `lo` is inclusive and `hi` is exclusive.
            - Loop invariant: the correct insertion position is always within [lo, hi].
            - On exit, `lo == hi` indicates the correct insertion point.
        """

        lo = 0
        hi = len(self._sorted)

        while lo < hi:
            mid = lo + (hi - lo) // 2
            mid_val = self._sorted[mid]
            if mid_val == login:
                return True, mid
            if login < mid_val:
                hi = mid
            else:
                lo = mid + 1
        return False, lo

    def add(self, login: str) -> bool:
        """
        Insert a login into a sorted list if it is not already present.

        Args:
            login (str): The value to insert into the sorted list.

        Returns:
            bool: True if `login` was already present (no insertion performed),
                  False if `login` was inserted.
        """

        found, idx = self._find_index(login)
        if found:
            return True
        self._sorted.insert(idx, login)
        return True

    def contains(self, login: str) -> bool:
        """
        Check if a login exists in a sorted list using binary search.

        Args:
            login (str): The value to search for in the sorted list.

        Returns:
            bool: True if `login` exists in the list, False otherwise.
        """
        found, idx = self._find_index(login)
        return found

    def delete(self, login: str) -> bool:
        """
        Remove a login from the sorted list if it is present.

        Args:
            login (str): The value to remove from the sorted list.

        Returns:
            bool: True if `login` was found and removed, False if it was not present.
        """
        found, idx = self._find_index(login)
        if not found:
            return False
        # remove and shift O(n)
        self._sorted.pop(idx)
        return True
