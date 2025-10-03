from typing import List
from methods.base import LoginChecker


class LinearSearchChecker(LoginChecker):
    """
    Naive checker using an unsorted Python list and linear scan for membership.
    """

    def __init__(self) -> None:
        """
        Create an instance of BinarySearchChecker
        """
        self._items: List[str] = []

    def add(self, login: str) -> bool:
        self._items.append(login)
        return True

    def contains(self, login: str) -> bool:
        for existing in self._items:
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
        try:
            self._items.remove(login)
            return True
        except ValueError:
            return False
