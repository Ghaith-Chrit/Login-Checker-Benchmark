from typing import Dict, Optional, Tuple
import yaml


def load_config(path: str = "config/main.yaml") -> dict:
    """
    Load a YAML configuration file into a Python dictionary.

    Args:
        path (str, optional): Path to the YAML config file. Defaults to "config/main.yaml".

    Returns:
        dict: Parsed configuration as a dictionary.

    Raises:
        FileNotFoundError: If the file at `path` does not exist.
        yaml.YAMLError: If the file cannot be parsed as valid YAML.
    """
    with open(path, "r") as f:
        return yaml.safe_load(f)


def get_methods_config(
    config: Dict,
) -> Tuple[
    Tuple[Optional[int], float, str, str],
    Tuple[int, int, int, str, str],
    Tuple[int, float, str],
]:
    """
    Extract method-specific parameters from a configuration dictionary.

    Args:
        config (dict): Loaded configuration dictionary (e.g., from YAML).

    Returns:
        tuple: Three tuples corresponding to parameters for different structures:
            - `bloom_params` (capacity, error_rate, first_hash_name, second_hash_name)
            - `cuckoo_params` (bucket_size, fingerprint_size, max_kicks, first_hash_name, second_hash_name)
            - `hashtable_params` (initial_capacity, max_load_factor, hash_name)
    """
    bloom_cfg = config["bloom_filter"]
    cuckoo_cfg = config["cuckoo_filter"]
    hashtable_cfg = config["hashtable"]

    bloom_params = (
        bloom_cfg.get("capacity"),
        bloom_cfg.get("error_rate"),
        bloom_cfg.get("first_hash_name"),
        bloom_cfg.get("second_hash_name"),
    )

    cuckoo_params = (
        cuckoo_cfg.get("bucket_size"),
        cuckoo_cfg.get("fingerprint_size"),
        cuckoo_cfg.get("max_kicks"),
        cuckoo_cfg.get("first_hash_name"),
        cuckoo_cfg.get("second_hash_name"),
    )

    hashtable_params = (
        hashtable_cfg.get("initial_capacity"),
        hashtable_cfg.get("max_load_factor"),
        hashtable_cfg.get("hash_name"),
    )

    return bloom_params, cuckoo_params, hashtable_params
