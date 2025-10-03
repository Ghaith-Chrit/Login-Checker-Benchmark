#!/usr/bin/env python3

from utils.config import get_methods_config, load_config
from utils.sample_runs import demo_run, run_scaling_benchmark


def main():
    config = load_config()
    print_cfg = config["print_config"]

    if config["demo_run"]:
        demo_run(print_cfg)
    elif config["scaling_benchmark_run"]:
        scaling_cfg = config["scaling_benchmark"]
        bloom_params, cuckoo_params, hashtable_params = get_methods_config(config)

        run_scaling_benchmark(
            bloom_params=bloom_params,
            cuckoo_params=cuckoo_params,
            hashtable_params=hashtable_params,
            print_cfg=print_cfg,
            **scaling_cfg
        )


if __name__ == "__main__":
    main()
