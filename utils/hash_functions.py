import sys
import hashlib


def sha256(data: bytes) -> int:
    """
    Compute the SHA-256 hash of input data and return it as a non-negative integer.

    Args:
        data (bytes): Input data to hash.

    Returns:
        int: SHA-256 digest interpreted as a non-negative integer.
    """
    return int(hashlib.sha256(data).hexdigest(), 16)


def md5(data: bytes) -> int:
    """
    Compute the MD5 hash of input data and return it as a non-negative integer.

    Args:
        data (bytes): Input data to hash.

    Returns:
        int: MD5 digest interpreted as a non-negative integer.
    """
    return int(hashlib.md5(data).hexdigest(), 16)


def murmurhash3_32(data: bytes) -> int:
    """
    Compute the 32-bit MurmurHash3 of input data as a non-negative integer.

    Args:
        data (bytes): Input data to hash.

    Returns:
        int: 32-bit MurmurHash3 digest as a non-negative integer.

    Raises:
        SystemExit: If the `mmh3` library is not installed.
    """
    try:
        import mmh3
    except ImportError:
        sys.exit(
            "Error: 'mmh3' library not installed. Install it with 'pip install mmh3'"
        )
    return mmh3.hash(data, signed=False)


def murmurhash3_128(data: bytes) -> int:
    """
    Compute the 128-bit MurmurHash3 of input data as a non-negative integer.

    Args:
        data (bytes): Input data to hash.

    Returns:
        int: 128-bit MurmurHash3 digest as a non-negative integer.

    Raises:
        SystemExit: If the `mmh3` library is not installed.
    """
    try:
        import mmh3
    except ImportError:
        sys.exit(
            "Error: 'mmh3' library not installed. Install it with 'pip install mmh3'"
        )
    return mmh3.hash128(data, signed=False)


def xxhash64(data: bytes) -> int:
    """
    Compute the 64-bit xxHash of input data as a non-negative integer.

    Args:
        data (bytes): Input data to hash.

    Returns:
        int: 64-bit xxHash digest as a non-negative integer.

    Raises:
        SystemExit: If the `xxhash` library is not installed.
    """
    try:
        import xxhash
    except ImportError:
        sys.exit(
            "Error: 'xxhash' library not installed. Install it with 'pip install xxhash'"
        )
    return xxhash.xxh64(data).intdigest()


def xxhash128(data: bytes) -> int:
    """
    Compute the 128-bit xxHash of input data as a non-negative integer.

    Args:
        data (bytes): Input data to hash.

    Returns:
        int: 128-bit xxHash digest as a non-negative integer.

    Raises:
        SystemExit: If the `xxhash` library is not installed.
    """
    try:
        import xxhash
    except ImportError:
        sys.exit(
            "Error: 'xxhash' library not installed. Install it with 'pip install xxhash'"
        )
    return xxhash.xxh3_128(data).intdigest()
