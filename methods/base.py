from utils import hash_functions
from abc import ABC, abstractmethod


class LoginChecker(ABC):
    """
    Abstract base class for login uniqueness checkers.

    Subclasses must implement the following methods:
        - add(login: str) -> bool: Add a login if not already present.
        - contains(login: str) -> bool: Check if a login exists.

    Optional method:
        - delete(login: str) -> bool: Remove a login if present (default: not supported).
    """

    @abstractmethod
    def add(self, login: str) -> bool:
        """
        Insert a login into the data structure.

        Args:
            login (str): The username string to insert.

        Returns:
            bool: True if insertion succeeded or was acknowledged,
                  False if insertion failed (e.g., structure is full).
        """
        raise NotImplementedError

    @abstractmethod
    def contains(self, login: str) -> bool:
        """
        Check whether a login exists in the data structure.

        Args:
            login (str): The username to check.

        Returns:
            bool: True if `login` is (possibly) present. Subclasses must guarantee
                no false negatives (i.e., if a login was added, `contains` should return True).
        """
        raise NotImplementedError

    def __contains__(self, login: str) -> bool:
        """
        Enable `login in checker` syntax by delegating to `contains()`.

        Args:
            login (str): The username to check for membership.

        Returns:
            bool: True if `login` is present, False otherwise.
        """
        return self.contains(login)

    def delete(self, login: str) -> bool:
        """
        Optional method to remove a login from the data structure.

        Args:
            login (str): The username to delete.

        Returns:
            bool: True if the login was removed, False otherwise.

        Notes:
            Default behavior: not supported for most probabilistic filters (e.g., Bloom filter).
            Subclasses that support deletion should override this method.
        """
        raise NotImplementedError("delete() not implemented for this checker")

    def _setup_hash_functions(self, first_hash_name, second_hash_name):
        """
        Configure the first and second hash functions for the data structure.

        If both hash names are the same, two independent functions are derived by
        prefixing the input with different bytes (b"\\x00" and b"\\x01"). If the names
        differ, each function is obtained directly.

        Args:
            first_hash_name (str | None): Name of the first hash function. Defaults to 'sha256' if None.
            second_hash_name (str | None): Name of the second hash function. Defaults to 'sha256' if None.
        """
        first_hash_name = first_hash_name if first_hash_name is not None else "sha256"
        second_hash_name = (
            second_hash_name if second_hash_name is not None else "sha256"
        )

        if first_hash_name.lower() == second_hash_name.lower():
            hash_func = self._get_hash_function(first_hash_name)
            self._first_hash = lambda x: hash_func(b"\x00" + x)
            self._second_hash = lambda x: hash_func(b"\x01" + x)
        else:
            self._first_hash = self._get_hash_function(first_hash_name)
            self._second_hash = self._get_hash_function(second_hash_name)

    def _get_hash_function(self, hash_name):
        """
        Retrieve a hash function by name from the `hash_functions` module.

        Args:
            hash_name (str | None): The name of the hash function. Defaults to 'sha256' if None.

        Returns:
            Callable: The corresponding hash function.

        Raises:
            ValueError: If `hash_name` is not defined in `hash_functions`.
        """
        hash_name = hash_name if hash_name is not None else "sha256"
        hash = getattr(hash_functions, hash_name, None)
        if hash is None:
            raise ValueError(
                f"Undefined '{hash_name}' hash function name for {self.__class__.__name__}"
            )
        return hash
