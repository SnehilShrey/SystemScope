import time

import psutil
from core.cpu import (
    get_cpu_cores,
    get_cpu_frequency,
    get_cpu_frequency_details,
    get_cpu_load_average,
    get_cpu_per_core_usage,
    get_cpu_statistics,
    get_cpu_temperature,
    get_cpu_times,
    get_cpu_usage,
)


def main():
    print("\n========== PROCESSOR TEST ==========\n")

    # Initialize CPU measurement
    print("Initializing CPU measurement...")
    psutil.cpu_percent(interval=None)
    time.sleep(1)

    # Basic processor information
    print("\nProcessor Usage:", get_cpu_usage(), "%")
    print("Core Information:", get_cpu_cores())
    print("Current Frequency:", get_cpu_frequency(), "MHz")

    # Per-core utilization
    print("\nPer-Core Usage:")
    print(get_cpu_per_core_usage())

    # Frequency details
    print("\nFrequency Details:")
    print(get_cpu_frequency_details())

    # CPU time distribution
    print("\nCPU Time Distribution:")
    print(get_cpu_times())

    # CPU statistics
    print("\nCPU Statistics:")
    print(get_cpu_statistics())

    # Load average
    print("\nLoad Average:")
    print(get_cpu_load_average())

    # CPU temperature
    print("\nCPU Temperature:")
    print(get_cpu_temperature())

    print("\n====================================")


if __name__ == "__main__":
    main()