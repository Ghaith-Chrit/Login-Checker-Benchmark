import numpy as np
from matplotlib import pyplot as plt
from typing import Dict, Optional


def plot_scaling_results(
    results: Dict[str, Dict[str, list]],
    dataset_sizes: list,
    query_sizes: Optional[list] = None,
    save_path: Optional[str] = None,
    config: Optional[Dict[str, bool]] = None,
) -> None:
    """
    Plot benchmark scaling results for login checkers.

    If a metric has fewer points than `dataset_sizes`, the remaining points are
    linearly extrapolated and displayed as a dashed line.

    Args:
        results (dict[str, dict[str, list]]): Nested dictionary of results from
            `scaling_benchmark()`. Format: `structure_name -> metric_name -> values`.
        dataset_sizes (list[int]): Sizes of datasets corresponding to each result point.
        query_sizes (list[int], optional): Sizes of queries per dataset, used to plot
            average time per operation (required if `plot_avg_per_op` is True in `config`).
        save_path (str, optional): Path to save the plot as a file. If not provided,
            the plot is displayed interactively.
        config (dict[str, bool], optional): Options to control which plots are shown.
            Supported keys:
                - `plot_avg_per_op`
                - `plot_throughput`
                - `plot_fp`
                - `plot_failed_inserts`
            Default for all options is True.

    Notes:
        - Average time per operation is computed as `metric / dataset_size` or
          `metric / query_size` when `plot_avg_per_op` is enabled.
        - Metrics include insertion, lookup, delete times, throughput, false positive
          rates, and failed inserts.
        - Extrapolated points are shown with dashed lines for visual continuity.
        - Uses logarithmic or linear scaling depending on the metric.
    """

    config = config or {}
    is_plot_throughput = config.get("plot_throughput", True)
    is_plot_fp = config.get("plot_fp", True)
    is_plot_failed_inserts = config.get("plot_failed_inserts", True)
    is_plot_avg_per_op = (
        config.get("plot_avg_per_op", True)
        and query_sizes is not None
        and len(query_sizes) == len(dataset_sizes)
    )

    n_plots = 3
    if is_plot_throughput:
        n_plots += 3
    if is_plot_fp:
        n_plots += 1
    if is_plot_failed_inserts:
        n_plots += 1

    # Decide layout: 2 rows, ceil(n_plots / 2) columns
    n_rows = 2
    n_cols = (n_plots + 1) // 2

    fig, axes = plt.subplots(n_rows, n_cols, figsize=(6 * n_cols, 5 * n_rows))
    fig.suptitle("Login Checker Performance Scaling", fontsize=16)

    axes_flat = axes.flatten()

    plot_configs = [
        ("insert_sec_median", "Insertion Time (seconds)", "log", "log"),
        ("lookup_sec_median", "Lookup Time (seconds)", "log", "log"),
        ("delete_sec_median", "Delete Time (seconds)", "log", "log"),
    ]

    if is_plot_throughput:
        plot_configs.extend(
            [
                (
                    "insert_ops_per_sec",
                    "Insertion Throughput (ops/sec)",
                    "log",
                    "linear",
                ),
                ("lookup_ops_per_sec", "Lookup Throughput (ops/sec)", "log", "linear"),
                ("delete_ops_per_sec", "Delete Throughput (ops/sec)", "log", "linear"),
            ]
        )

    if is_plot_fp:
        plot_configs.append(
            ("false_positive_rate_empirical", "False Positive Rate", "log", "linear"),
        )

    if is_plot_failed_inserts:
        plot_configs.append(
            ("failed_inserts_median", "Failed Inserts", "log", "linear"),
        )

    n_used = 0
    colors = plt.cm.tab10(np.linspace(0, 1, len(results)))
    structure_colors = dict(zip(results.keys(), colors))

    for idx, (metric_name, title, x_scale, y_scale) in enumerate(plot_configs):
        ax = axes_flat[idx]

        for structure_name, metrics in results.items():
            values = metrics.get(metric_name, [])
            if (not values or all(v <= 0 for v in values)) and not (
                metric_name == "false_positive_rate_empirical"
                and structure_name == "bloom"
            ):
                continue

            if is_plot_avg_per_op:
                if metric_name == "insert_sec_median":
                    values = [v / d for v, d in zip(values, dataset_sizes)]
                elif (
                    metric_name == "lookup_sec_median"
                    or metric_name == "delete_sec_median"
                ):
                    values = [v / q for v, q in zip(values, query_sizes)]

            # Split into actual and extrapolated parts
            actual_len = len(values)
            actual_x = dataset_sizes[:actual_len]
            actual_y = values

            ax.plot(
                actual_x,
                actual_y,
                marker="o",
                label=structure_name,
                color=structure_colors[structure_name],
                linewidth=2,
                markersize=6,
            )

            if actual_len < len(dataset_sizes):
                extrap_x = dataset_sizes[actual_len:]
                if len(actual_x) >= 2:
                    # Linear extrapolation using last two points
                    slope = (actual_y[-1] - actual_y[-2]) / (
                        actual_x[-1] - actual_x[-2]
                    )
                else:
                    slope = 0

                # Extrapolate the y-values
                extrap_y = [actual_y[-1] + slope * (x - actual_x[-1]) for x in extrap_x]

                # Prepend last actual point to extrap_x and extrap_y to connect visually
                extrap_x_plot = [actual_x[-1]] + extrap_x
                extrap_y_plot = [actual_y[-1]] + extrap_y

                # Only plot if there are positive values (needed for log scale)
                if any(v > 0 for v in extrap_y_plot):
                    ax.plot(
                        extrap_x_plot,
                        extrap_y_plot,
                        linestyle="--",
                        marker="",
                        color=structure_colors[structure_name],
                        linewidth=1.5,
                        alpha=0.7,
                    )

        n_used = idx + 1
        ax.set_xlabel("Dataset Size")
        ax.set_ylabel(f"{'Log ' if y_scale == 'log' else ''}{title}")
        ax.set_xscale(x_scale)
        ax.set_yscale(y_scale)

        # Set some limits on the y-axis for better visualization
        ymin, ymax = ax.get_ylim()
        ax.set_ylim(bottom=max(0, ymin), top=max(0.01, ymax))

        ax.grid(True, alpha=0.3)
        ax.legend()
        ax.set_title(title)

    for ax in axes_flat[n_used:]:
        ax.axis("off")

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        print(f"Plot saved to {save_path}")
    else:
        plt.show()
