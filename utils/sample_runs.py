import sys
import random
import numpy as np
from utils.plot import plot_scaling_results
from utils.benchmark import LoginCheckerBenchmark
from utils.generate_data import generate_usernames
from typing import Any, Dict, List, Optional, Tuple
from utils.misc import save_benchmark_results_json, get_file_paths_to_save


def print_benchmark_results(
    results: Dict[str, Dict[str, Any]],
    title: Optional[str] = None,
    query_size: Optional[int] = None,
    dataset_size: Optional[int] = None,
    config: Optional[Dict[str, bool]] = None,
) -> None:
    """
    Print benchmark results in an aligned ASCII table.

    The table dynamically adjusts column widths and includes optional metrics
    such as throughput, false positive rate, failed inserts, and average time per operation.

    Args:
        results (dict[str, dict[str, Any]]): Nested dictionary of results where keys
            are structure names and values are metric dictionaries. Expected metrics include:
                - `insert_sec_median`
                - `lookup_sec_median`
                - `delete_sec_median`
                - `insert_ops_per_sec`
                - `lookup_ops_per_sec`
                - `delete_ops_per_sec`
                - `false_positive_rate_empirical`
                - `failed_inserts_median`
        title (str, optional): Optional title to print centered above the table.
        query_size (int, optional): Number of queries, used to compute average time
            per lookup/delete when `print_avg_per_op` is True. Required for per-op averages.
        dataset_size (int, optional): Dataset size, used to compute average insertion time
            when `print_avg_per_op` is True. Required for per-op averages.
        config (dict[str, bool], optional): Options to toggle metrics. Supported keys:
                - `print_avg_per_op`
                - `print_throughput`
                - `print_fp`
                - `print_failed_inserts`
            Defaults to True for all options if not specified.

    Notes:
        - Time metrics are formatted either as raw seconds or averaged per item, depending on configuration.
        - Throughput metrics are formatted as operations per second.
        - If `results` is empty, prints a notice instead of a table.
    """

    if not results:
        print("No benchmark results to display.")
        return

    def last_index_or_none(
        result: Dict[str, Dict[str, Any]], key: str
    ) -> Optional[int]:
        """Return the last index that exists for all specified data structures, or None."""
        lengths = [
            len(metrics.get(key, [])) if isinstance(metrics.get(key, []), list) else 1
            for metrics in result.values()
        ]
        if not lengths or 0 in lengths:
            return None
        return max(lengths) - 1

    def get_metric_at(
        metrics: Dict[str, Any], key: str, idx: Optional[int]
    ) -> Optional[float]:
        if idx is None:
            return None
        vals = metrics.get(key)
        if not vals:
            return None
        if isinstance(vals, list):
            if idx < len(vals):
                return vals[idx]
            else:
                return None
        return vals

    def fmt_time_by_dataset(v: Optional[float]) -> str:
        if is_print_avg_per_op:
            return "N/A" if v is None else f"{v / dataset_size:.4e}"
        else:
            return "N/A" if v is None else f"{v:.4f}"

    def fmt_time_by_query(v: Optional[float]) -> str:
        if is_print_avg_per_op:
            return "N/A" if v is None else f"{v / query_size:.4e}"
        else:
            return "N/A" if v is None else f"{v:.4f}"

    def fmt_ops(v: Optional[float]) -> str:
        return "N/A" if v is None else f"{v:,.0f}"

    def fmt_other(v: Optional[float]) -> str:
        return "N/A" if v is None else f"{v:.4f}"

    # using a random key since all metrics should contain the same number of results
    largest_last_idx = last_index_or_none(results, key="lookup_sec_median")

    config = config or {}
    is_print_throughput = config.get("print_throughput", True)
    is_print_fp = config.get("print_fp", True)
    is_print_failed_inserts = config.get("print_failed_inserts", True)
    is_print_avg_per_op = (
        config.get("print_avg_per_op", True)
        and query_size is not None
        and dataset_size is not None
    )

    rows = []
    for name, metrics in results.items():
        data = {
            "name": name,
            "insert_time": fmt_time_by_dataset(
                get_metric_at(metrics, "insert_sec_median", largest_last_idx)
            ),
            "lookup_time": fmt_time_by_query(
                get_metric_at(metrics, "lookup_sec_median", largest_last_idx)
            ),
            "delete_time": fmt_time_by_query(
                get_metric_at(metrics, "delete_sec_median", largest_last_idx)
            ),
        }

        if is_print_throughput:
            data.update(
                {
                    "insert_ops": fmt_ops(
                        get_metric_at(metrics, "insert_ops_per_sec", largest_last_idx)
                    ),
                    "lookup_ops": fmt_ops(
                        get_metric_at(metrics, "lookup_ops_per_sec", largest_last_idx)
                    ),
                    "delete_ops": fmt_ops(
                        get_metric_at(metrics, "delete_ops_per_sec", largest_last_idx)
                    ),
                }
            )

        if is_print_fp:
            data.update(
                {
                    "fp_rate": fmt_other(
                        get_metric_at(
                            metrics, "false_positive_rate_empirical", largest_last_idx
                        )
                    ),
                }
            )

        if is_print_failed_inserts:
            data.update(
                {
                    "failed_insert": fmt_other(
                        get_metric_at(
                            metrics, "failed_inserts_median", largest_last_idx
                        )
                    ),
                }
            )

        rows.append(data)

    # Headers (including units where appropriate)
    hdr_name = "Structure"
    hdr_insert = "Insert (s)"
    hdr_lookup = "Lookup (s)"
    hdr_delete = "Delete (s)"
    hdr_insert_ops = "Insert (ops/s)"
    hdr_lookup_ops = "Lookup (ops/s)"
    hdr_delete_ops = "Delete (ops/s)"
    hdr_fp = "FP Rate"
    hdr_failed_inserts = "Failed Inserts"

    # Compute column widths
    name_w = max(len(hdr_name), max(len(r["name"]) for r in rows))
    insert_time_w = max(len(hdr_insert), max(len(r["insert_time"]) for r in rows))
    lookup_time_w = max(len(hdr_lookup), max(len(r["lookup_time"]) for r in rows))
    delete_time_w = max(len(hdr_delete), max(len(r["delete_time"]) for r in rows))

    header = (
        f"{hdr_name:<{name_w}} | "
        f"{hdr_insert:>{insert_time_w}} | "
        f"{hdr_lookup:>{lookup_time_w}} | "
        f"{hdr_delete:>{delete_time_w}} | "
    )

    if is_print_throughput:
        insert_ops_w = max(len(hdr_insert_ops), max(len(r["insert_ops"]) for r in rows))
        lookup_ops_w = max(len(hdr_lookup_ops), max(len(r["lookup_ops"]) for r in rows))
        delete_ops_w = max(len(hdr_delete_ops), max(len(r["delete_ops"]) for r in rows))

        header = (
            f"{header}"
            f"{hdr_insert_ops:>{insert_ops_w}} | "
            f"{hdr_lookup_ops:>{lookup_ops_w}} | "
            f"{hdr_delete_ops:>{delete_ops_w}} | "
        )

    if is_print_fp:
        fp_w = max(len(hdr_fp), max(len(r["fp_rate"]) for r in rows))
        header = f"{header}" f"{hdr_fp:>{fp_w}} | "

    if is_print_failed_inserts:
        failed_inserts_w = max(
            len(hdr_failed_inserts), max(len(r["failed_insert"]) for r in rows)
        )
        header = f"{header}" f"{hdr_failed_inserts:>{failed_inserts_w}}"

    header = header.removesuffix(" | ")
    header_line = f"| {header} |"
    border = "+" + "-" * (len(header_line) - 2) + "+"

    print()
    if title:
        print(title.center(len(border)))

    print(border)
    print(header_line)
    print(border.replace("-", "="))
    for r in rows:
        row_content = (
            f"{r['name']:<{name_w}} | "
            f"{r['insert_time']:>{insert_time_w}} | "
            f"{r['lookup_time']:>{lookup_time_w}} | "
            f"{r['delete_time']:>{delete_time_w}} | "
        )

        if is_print_throughput:
            row_content = (
                f"{row_content}"
                f"{r['insert_ops']:>{insert_ops_w}} | "
                f"{r['lookup_ops']:>{lookup_ops_w}} | "
                f"{r['delete_ops']:>{delete_ops_w}} | "
            )

        if is_print_fp:
            row_content = f"{row_content}" f"{r['fp_rate']:>{fp_w}} | "

        if is_print_failed_inserts:
            row_content = f"{row_content}" f"{r['failed_insert']:>{failed_inserts_w}}"

        row_content = row_content.removesuffix(" | ")
        print(f"| {row_content} |")
    print(border)
    print()


def demo_run(print_cfg) -> None:
    """
    Run a small demo benchmark for login checkers and print results in a formatted table.

    This demo generates a modest dataset and queries, runs the benchmark using
    default parameters, and prints results using `print_benchmark_results`.
    Plotting is skipped because plotting requires results across multiple dataset sizes.

    Args:
        print_cfg (dict[str, bool]): Configuration dictionary to control which metrics
            are printed. Expected keys include:
                - `print_avg_per_op`
                - `print_throughput`
                - `print_fp`
                - `print_failed_inserts`
            Defaults to True for all options if not specified.

    Notes:
        - Generates half of the queries from the dataset (true positives) and
          half as new, unseen items (negatives) to test false positive rates.
    """
    print(
        "Demo: generate a small-scale dataset to running the benchmark logic (using default params) \n"
        "Note: plotting skipped — plotting requires results across multiple dataset sizes. \n"
        "To enable plotting set `scaling_benchmark_run: true` and `demo_run: false`."
    )
    print("=" * 90 + "\n")

    seed = 42
    num_items = 50_000
    num_queries = 25_000

    print(f"Generating {num_items:,} unique usernames...")
    dataset, actual_length = generate_usernames(num_items, length=12, seed=seed)

    # half queries from dataset (true positives), half new (negatives)
    queries = []
    queries.extend(random.sample(dataset, k=num_queries // 2))
    negatives, _ = generate_usernames(
        num_queries - len(queries), length=actual_length, seed=seed + 1
    )
    queries.extend(negatives)
    random.shuffle(queries)

    print("Running benchmark...")
    results = LoginCheckerBenchmark(dataset, queries).run()

    # Normalize results so print_benchmark_results can use the same logic as scaling output
    normalized = {}
    for name, metrics in results.items():
        normalized[name] = {}
        for k, v in metrics.items():
            if isinstance(v, (list, tuple, np.ndarray)):
                normalized[name][k] = list(v)
            else:
                normalized[name][k] = [v]

    print_benchmark_results(
        normalized, dataset_size=num_items, query_size=num_queries, config=print_cfg
    )


def scaling_benchmark(
    min_items: int = 1_000,
    max_items: int = 200_000,
    num_steps: int = 8,
    queries_ratio: float = 0.4,
    fix_queries_ratio: bool = True,
    structures_to_test: Optional[List[str]] = None,
    bloom_params: Optional[Tuple[int, float, str, str]] = None,
    cuckoo_params: Optional[Tuple[int, int, int, str, str]] = None,
    hashtable_params: Optional[Tuple[int, float, str]] = None,
    exclude_structures_above: Optional[List[Tuple[str, int]]] = None,
    num_trials: int = 3,
    seed: int = 42,
) -> Dict[str, Dict[str, List[float]]]:
    """
    Run a scaling benchmark across increasing dataset sizes and collect performance metrics.

    This function generates datasets of increasing size, runs multiple login
    checker structures on each dataset, collects metrics for insertion, lookup,
    deletion, throughput, false positive rates, and failed inserts, and returns
    the results for further analysis or plotting.

    Args:
        min_items (int): Starting dataset size.
        max_items (int): Maximum dataset size.
        num_steps (int): Number of dataset sizes to test (logarithmically spaced).
        queries_ratio (float): Ratio of queries to dataset size (e.g., 0.4 means 40% as many queries as items).
        fix_queries_ratio (bool):
            - If True, the number of queries is based on the middle dataset size.
            - If False, queries scale with dataset size.
        structures_to_test (list[str], optional): List of structure names to benchmark.
            If None, all supported structures are tested.
        bloom_params (tuple[int, float, str, str], optional): Parameters for Bloom filter
            (capacity, error_rate, first_hash_name, second_hash_name).
        cuckoo_params (tuple[int, int, int, str, str], optional): Parameters for Cuckoo filter
            (bucket_size, fingerprint_size, max_kicks, first_hash_name, second_hash_name).
        hashtable_params (tuple[int, float, str], optional): Parameters for hashtable
            (initial_capacity, max_load_factor, hash_name).
        exclude_structures_above (list(tuple[str, int]), optional): Exclude a structure when
            dataset size exceeds a threshold. Format: [("structure_name", max_allowed_size)].
        num_trials (int): Number of repeated trials per dataset size (median is used).
        seed (int): Random seed for reproducibility.

    Returns:
        tuple:
            - all_results (dict[str, dict[str, list[float]]]): Nested dictionary mapping
              structure_name -> metric_name -> list of values across dataset sizes.
            - dataset_sizes (list[int]): The actual dataset sizes used during benchmarking.

    Notes:
        - Queries consist of at most half true positives (from the dataset) and at least half false
          positives (newly generated usernames).
        - Metrics collected include insertion time, lookup time, delete time, throughput,
          false positive rate, and failed inserts.
        - Dataset sizes are logarithmically spaced and duplicates (due to rounding) are removed.
    """

    # Generate logarithmically spaced dataset sizes
    dataset_sizes = np.logspace(
        np.log10(min_items), np.log10(max_items), num_steps, dtype=int
    )
    # Remove duplicates that may be caused by rounding
    dataset_sizes = sorted(set(dataset_sizes))
    print(
        f"Running scaling benchmark with dataset sizes: {' | '.join(f'{x:,}' for x in dataset_sizes)}"
    )

    # Initialize results structure
    all_results = {}
    metrics_to_track = [
        "insert_sec_median",
        "lookup_sec_median",
        "delete_sec_median",
        "insert_ops_per_sec",
        "lookup_ops_per_sec",
        "delete_ops_per_sec",
        "false_positive_rate_empirical",
        "failed_inserts_median",
    ]

    for size in dataset_sizes:
        print(f"Benchmarking dataset size: {size:,}")
        dataset, actual_length = generate_usernames(size, length=16, seed=seed)

        # Generate queries (half from dataset, half new)
        queries = []
        if fix_queries_ratio:
            middle_idx = len(dataset_sizes) // 2
            num_queries = max(1, int(dataset_sizes[middle_idx] * queries_ratio))
        else:
            num_queries = max(1, int(size * queries_ratio))

        if num_queries > 0:
            # True positives (from dataset)
            num_positives = min(num_queries // 2, len(dataset))
            if num_positives > 0:
                queries.extend(random.sample(dataset, k=num_positives))

            # False positives (new items)
            num_negatives = num_queries - len(queries)
            if num_negatives > 0:
                negatives, _ = generate_usernames(
                    num_negatives, length=actual_length, seed=seed + 1
                )
                queries.extend(negatives)

            random.shuffle(queries)
        else:
            queries = []

        current_structures_to_test = structures_to_test.copy()
        for structure_name, max_allowed_size in exclude_structures_above or []:
            max_allowed_size = int(float(max_allowed_size))
            if size > max_allowed_size:
                current_structures_to_test.remove(structure_name)

        try:
            benchmark = LoginCheckerBenchmark(
                dataset=dataset,
                queries=queries,
                bloom_params=bloom_params,
                cuckoo_params=cuckoo_params,
                hashtable_params=hashtable_params,
                include=current_structures_to_test,
                num_trials=num_trials,
            )
            results = benchmark.run()

            # Store results
            for structure_name, metrics in results.items():
                if structure_name not in all_results:
                    all_results[structure_name] = {
                        metric: [] for metric in metrics_to_track
                    }

                for metric in metrics_to_track:
                    if metric in metrics:
                        all_results[structure_name][metric].append(metrics[metric])

        except Exception as e:
            sys.exit(f"Error benchmarking size {size}: {e}")

    return all_results, dataset_sizes


def run_scaling_benchmark(
    min_items: int = 1_000,
    max_items: int = 200_000,
    num_steps: int = 8,
    queries_ratio: float = 0.4,
    fix_queries_ratio: bool = True,
    structures_to_test: Optional[List[str]] = None,
    bloom_params: Optional[Tuple[int, float, str, str]] = None,
    cuckoo_params: Optional[Tuple[int, int, int, str, str]] = None,
    hashtable_params: Optional[Tuple[int, float, str]] = None,
    exclude_structures_above: Optional[List[Tuple[str, int]]] = None,
    num_trials: int = 3,
    seed: int = 42,
    save_result_path: str = None,
    print_cfg: Optional[Dict[str, bool]] = None,
) -> None:
    """
    Run a complete scaling benchmark and optionally save results and plots.

    This function performs a series of benchmarks across increasing dataset sizes,
    prints the results in a formatted table, and optionally saves JSON results and
    plots to the specified path.

    Args:
        min_items (int): Minimum dataset size for the scaling benchmark.
        max_items (int): Maximum dataset size.
        num_steps (int): Number of dataset sizes to evaluate (logarithmically spaced).
        queries_ratio (float): Ratio of queries relative to dataset size.
        fix_queries_ratio (bool):
            - If True, the number of queries is fixed based on the middle dataset size.
            - If False, the number of queries scales with dataset size.
        structures_to_test (list[str], optional): Names of data structures to benchmark.
        bloom_params (tuple[int, float, str, str], optional): Bloom filter parameters
            (capacity, error_rate, first_hash_name, second_hash_name).
        cuckoo_params (tuple[int, int, int, str, str], optional): Cuckoo filter parameters
            (bucket_size, fingerprint_size, max_kicks, first_hash_name, second_hash_name).
        hashtable_params (tuple[int, float, str], optional): Hashtable parameters
            (initial_capacity, max_load_factor, hash_name).
        exclude_structures_above (list(tuple[str, int]), optional): Exclude a structure when
            dataset size exceeds a threshold. Format: [("structure_name", max_allowed_size)].
        num_trials (int): Number of trials per dataset size.
        seed (int): Random seed for reproducibility.
        save_result_path (str, optional): Root path to save JSON results and plots. If None,
            results are not saved.
        print_cfg (dict[str, bool], optional): Configuration dictionary to control which metrics
            are printed and plotted. Keys may include:
                - `print_avg_per_op`
                - `print_throughput`
                - `print_fp`
                - `print_failed_inserts`
            Defaults to True for all options if not specified.

    Notes:
        - If `save_result_path` is provided, results are saved as JSON and PDF.
    """
    print("Scaling Benchmark Run: Performance vs Dataset Size")
    print("=" * 50)

    # This is to allow scientific notations in yaml e.g. 1e9
    min_items = int(float(min_items))
    max_items = int(float(max_items))

    # Run scaling benchmark
    results, dataset_sizes = scaling_benchmark(
        min_items=min_items,
        max_items=max_items,
        num_steps=num_steps,
        queries_ratio=queries_ratio,
        fix_queries_ratio=fix_queries_ratio,
        structures_to_test=structures_to_test,
        bloom_params=bloom_params,
        cuckoo_params=cuckoo_params,
        hashtable_params=hashtable_params,
        exclude_structures_above=exclude_structures_above,
        num_trials=num_trials,
        seed=seed,
    )

    query_sizes = []
    if fix_queries_ratio:
        middle_idx = len(dataset_sizes) // 2
        num_queries = max(1, int(dataset_sizes[middle_idx] * queries_ratio))
        query_sizes = [num_queries for _ in range(len(dataset_sizes))]
    else:
        query_sizes = [
            max(1, int(dataset_size * queries_ratio))
            for dataset_size in range(len(dataset_sizes))
        ]

    print_benchmark_results(
        results,
        title=f"Results for the n={dataset_sizes[-1]:,}",
        dataset_size=dataset_sizes[-1],
        query_size=query_sizes[-1],
        config=print_cfg,
    )

    print("Generating plots...")
    if save_result_path is not None:
        file_path_json, file_path_pdf = get_file_paths_to_save(save_result_path)
        plot_scaling_results(
            results, dataset_sizes, query_sizes, file_path_pdf, print_cfg
        )
        save_benchmark_results_json(file_path_json, results, dataset_sizes)
    else:
        plot_scaling_results(results, dataset_sizes, query_sizes, config=print_cfg)
