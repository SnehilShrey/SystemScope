import platform

import psutil


def get_cpu_usage():
    """Return current CPU utilization percentage."""
    return psutil.cpu_percent(interval=None)


def get_cpu_cores():
    """Return physical and logical CPU core counts."""
    physical_cores = psutil.cpu_count(logical=False)
    logical_cores = psutil.cpu_count(logical=True)

    return {
        "physical": physical_cores,
        "logical": logical_cores,
    }


def get_cpu_frequency():
    """Return current CPU frequency in MHz."""
    frequency = psutil.cpu_freq()

    if frequency is None:
        return None

    return frequency.current


def get_processor_name():
    """Return processor model name."""

    if platform.system() == "Linux":

        try:
            with open("/proc/cpuinfo", encoding="utf-8") as cpu_info:

                for line in cpu_info:

                    if line.startswith("model name"):
                        return line.split(":", 1)[1].strip()

        except OSError:
            pass

    processor_name = platform.processor()

    return processor_name if processor_name else "Unknown Processor"