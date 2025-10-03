import gc
import time
import statistics
from methods.hash_table_checker import HashTableChecker
from methods.bloom_filter_checker import BloomFilterChecker
from methods.linear_search_checker import LinearSearchChecker
from methods.binary_search_checker import BinarySearchChecker
from methods.cuckoo_filter_checker import CuckooFilterChecker
from typing import Iterable, List, Optional, Tuple, Dict, Any


class LoginCheckerBenchmark:
    """Benchmark suite for login checker data structures."""

    SUPPORTED_STRUCTURES = ["hashtable", "linear", "sorted", "bloom", "cuckoo"]

    def __init__(
        self,
        dataset: Iterable[str],
        queries: Iterable[str],
        bloom_params: Optional[Tuple[int, float, str, str]] = None,
        cuckoo_params: Optional[Tuple[int, int, int, str, str]] = None,
        hashtable_params: Optional[Tuple[int, float, str]] = None,
        include: Optional[List[str]] = None,
        num_trials: int = 1,
    ):
        """
        Initialize a benchmark for testing membership structures.

        Args:
            dataset (Iterable[str]): Strings to insert into each structure.
            queries (Iterable[str]): Strings to test membership against each structure.
                Should include both present and absent items to measure empirical false-positive rates.
            bloom_params (tuple[int, float, str, str] | None, optional): Parameters
                (capacity, error_rate, first_hash_name, second_hash_name) for BloomFilter.
                Defaults to (len(dataset), 0.01, 'sha256', 'sha256') if None.
            cuckoo_params (tuple[int, int, int, str, str] | None, optional): Parameters
                (bucket_size, fingerprint_size, max_kicks, first_hash_name, second_hash_name) for CuckooFilter.
                Defaults to (1, 16, 500, 'sha256', 'sha256') if None.
            hashtable_params (tuple[int, float, str] | None, optional): Parameters
                (initial_capacity, max_load_factor, hash_name) for the hash table.
                Defaults to (16, 0.75, 'sha256') if None.
            include (list[str] | None, optional): Names of structures to benchmark. Supported names:
                'hashtable', 'linear', 'sorted', 'bloom', 'cuckoo'. Defaults to all if None.
            num_trials (int, optional): Number of repeated trials per structure. Median across trials is returned. Defaults to 1.

        Notes:
            - Only the specified structures in `include` are tested.
        """
        self.dataset_list = list(dataset)
        self.query_list = list(queries)
        self.n = len(self.dataset_list)
        self.q = len(self.query_list)

        self.structures_to_test = include or self.SUPPORTED_STRUCTURES
        self.num_trials = num_trials

        # Store parameters
        self.bloom_params = bloom_params
        self.cuckoo_params = cuckoo_params
        self.hashtable_params = hashtable_params

        # Prepare data once
        self._prepare_parameters()
        self._prepare_dataset_info()

    def run(self) -> Dict[str, Any]:
        """
        Execute the benchmark across the selected data structures.

        Returns:
            dict[str, Any]: Mapping from structure name to performance metrics. Metrics may include:
                - `insert_sec_median`, `lookup_sec_median` (median times in seconds)
                - `insert_ops_per_sec`, `lookup_ops_per_sec` (throughput based on medians)
                - Structure-specific fields (e.g., `m`, `k`, false-positive rates, failed inserts for Bloom/Cuckoo filters)

        Notes:
            - Only structures specified in `self.structures_to_test` are benchmarked.
            - Metrics are computed as medians over `num_trials` runs.
        """
        results = {}
        for name in self.structures_to_test:
            results[name] = self._benchmark_structure(name)
        return results

    def _prepare_parameters(self) -> None:
        """Prepare parameters for all data structures."""

        BLOOM_DEFAULTS = (self.n, 0.01, "sha256", "sha256")
        CUCKOO_DEFAULTS = (1, 16, 500, "sha256", "sha256")
        HASHTABLE_DEFAULTS = (16, 0.75, "sha256")

        def with_defaults(user_values, defaults):
            if user_values is None:
                return defaults
            return tuple(
                u if u is not None else d for u, d in zip(user_values, defaults)
            )

        bloom_capacity, bloom_error_rate, bloom_first_hash, bloom_second_hash = (
            with_defaults(self.bloom_params, BLOOM_DEFAULTS)
        )

        (
            cuckoo_bucket_size,
            cuckoo_fp_size,
            cuckoo_max_kicks,
            cuckoo_first_hash,
            cuckoo_second_hash,
        ) = with_defaults(self.cuckoo_params, CUCKOO_DEFAULTS)

        hashtable_initial_capacity, hashtable_max_load_factor, hashtable_hash_name = (
            with_defaults(self.hashtable_params, HASHTABLE_DEFAULTS)
        )

        self.params = {
            "bloom_capacity": bloom_capacity,
            "bloom_error_rate": bloom_error_rate,
            "bloom_first_hash_name": bloom_first_hash,
            "bloom_second_hash_name": bloom_second_hash,
            "cuckoo_bucket_size": cuckoo_bucket_size,
            "cuckoo_fp_size": cuckoo_fp_size,
            "cuckoo_max_kicks": cuckoo_max_kicks,
            "cuckoo_first_hash_name": cuckoo_first_hash,
            "cuckoo_second_hash_name": cuckoo_second_hash,
            "hashtable_initial_capacity": hashtable_initial_capacity,
            "hashtable_max_load_factor": hashtable_max_load_factor,
            "hashtable_hash_name": hashtable_hash_name,
        }

    def _prepare_dataset_info(self) -> None:
        """Prepare dataset information for efficient querying."""
        dataset_set = set(self.dataset_list)
        negatives = [query for query in self.query_list if query not in dataset_set]

        self.dataset_info = {
            "dataset_set": dataset_set,
            "num_negatives": len(negatives),
            "num_positives": len(self.query_list) - len(negatives),
        }

    def _benchmark_structure(self, name: str) -> Dict[str, Any]:
        """Benchmark a single structure across multiple trials."""
        trials = []
        print(f"\tBenchmarking {name}")
        for _ in range(self.num_trials):
            trial_result = self._run_single_trial(name)
            trials.append(trial_result)

        return self._aggregate_trial_results(trials, name)

    def _create_checker(self, name: str):
        """Create and return the appropriate checker instance."""
        if name == "hashtable":
            return HashTableChecker(
                initial_capacity=self.params["hashtable_initial_capacity"],
                max_load_factor=self.params["hashtable_max_load_factor"],
                hash_name=self.params["hashtable_hash_name"],
            )
        elif name == "linear":
            return LinearSearchChecker()
        elif name == "sorted":
            return BinarySearchChecker()
        elif name == "bloom":
            return BloomFilterChecker(
                capacity=self.params["bloom_capacity"],
                error_rate=self.params["bloom_error_rate"],
                first_hash_name=self.params["bloom_first_hash_name"],
                second_hash_name=self.params["bloom_second_hash_name"],
            )
        elif name == "cuckoo":
            return CuckooFilterChecker(
                capacity=self.n,
                bucket_size=self.params["cuckoo_bucket_size"],
                fingerprint_size=self.params["cuckoo_fp_size"],
                max_kicks=self.params["cuckoo_max_kicks"],
                first_hash_name=self.params["cuckoo_first_hash_name"],
                second_hash_name=self.params["cuckoo_second_hash_name"],
            )
        else:
            raise ValueError(f"Unsupported checker name: {name}")

    def _run_single_trial(self, name: str) -> Dict[str, Any]:
        """Run a single benchmark trial for the specified structure."""
        gc.collect()

        checker = self._create_checker(name)

        # Measure insertion
        start_time = time.perf_counter_ns()
        if name != "sorted":
            failed_inserts = sum(
                1 for item in self.dataset_list if not checker.add(item)
            )
        else:
            checker._sorted = sorted(set(self.dataset_list))
            failed_inserts = 0
        insert_time_ns = time.perf_counter_ns() - start_time

        # Measure lookup and accuracy
        start_time = time.perf_counter_ns()
        false_positives = true_positives = 0

        for query in self.query_list:
            is_present = checker.contains(query)
            if query in self.dataset_info["dataset_set"]:
                true_positives += is_present
            elif is_present:
                false_positives += 1

        lookup_time_ns = time.perf_counter_ns() - start_time

        result = {
            "insert_ns": insert_time_ns,
            "lookup_ns": lookup_time_ns,
            "false_positives": false_positives,
            "true_positives": true_positives,
            "failed_inserts": failed_inserts,
        }

        if name != "bloom":
            start_time = time.perf_counter_ns()
            for item in self.query_list:
                checker.delete(item)
            delete_time_ns = time.perf_counter_ns() - start_time
            result["delete_ns"] = delete_time_ns

        # Add structure-specific metadata
        if name == "bloom":
            result.update(
                {
                    "bloom_m": checker.m,
                    "bloom_k": checker.k,
                    "bloom_estimated_fp": checker.estimated_false_positive_rate(),
                }
            )
        elif name == "cuckoo":
            result.update(
                {
                    "cuckoo_bucket_size": checker.bucket_size,
                    "cuckoo_fp_bits": checker.fingerprint_size,
                    "cuckoo_count_inserted": checker._count,
                }
            )

        return result

    def _aggregate_trial_results(
        self, trials: List[Dict[str, Any]], structure_name: str
    ) -> Dict[str, Any]:
        """Aggregate results from multiple trials into final metrics."""
        insert_times = [trial["insert_ns"] for trial in trials]
        lookup_times = [trial["lookup_ns"] for trial in trials]
        false_positives = [trial["false_positives"] for trial in trials]
        true_positives = [trial["true_positives"] for trial in trials]
        failed_inserts = [trial["failed_inserts"] for trial in trials]

        insert_sec = statistics.median(insert_times) / 1e9
        lookup_sec = statistics.median(lookup_times) / 1e9

        metrics = {
            "insert_sec_median": insert_sec,
            "lookup_sec_median": lookup_sec,
            "insert_ops_per_sec": (
                self.n / insert_sec if insert_sec > 0 else float("inf")
            ),
            "lookup_ops_per_sec": (
                self.q / lookup_sec if lookup_sec > 0 else float("inf")
            ),
            "false_positive_count_median": int(statistics.median(false_positives)),
            "true_positive_count_median": int(statistics.median(true_positives)),
            "failed_inserts_median": int(statistics.median(failed_inserts)),
            "dataset_size": self.n,
            "query_size": self.q,
            "negatives_in_queries": self.dataset_info["num_negatives"],
        }

        if "delete_ns" in trials[-1]:
            delete_times = [trial["delete_ns"] for trial in trials]
            delete_sec = statistics.median(delete_times) / 1e9
            metrics["delete_sec_median"] = delete_sec
            metrics["delete_ops_per_sec"] = (
                self.q / delete_sec if delete_sec > 0 else float("inf")
            )

        # Add empirical rates
        if self.dataset_info["num_negatives"] > 0:
            metrics["false_positive_rate_empirical"] = (
                statistics.median(false_positives) / self.dataset_info["num_negatives"]
            )
        else:
            metrics["false_positive_rate_empirical"] = 0.0

        if self.dataset_info["num_positives"] > 0:
            metrics["true_positive_rate_empirical"] = (
                statistics.median(true_positives) / self.dataset_info["num_positives"]
            )
        else:
            metrics["true_positive_rate_empirical"] = 0.0

        # Add structure-specific metadata
        if structure_name in ("bloom", "cuckoo"):
            metrics.update(
                {
                    k: v
                    for k, v in trials[-1].items()
                    if k.startswith(("bloom_", "cuckoo_"))
                }
            )

        return metrics
