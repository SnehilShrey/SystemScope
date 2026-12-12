import math
import platform

import psutil


def get_cpu_usage():
    """Return current overall CPU utilization percentage."""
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


def get_cpu_per_core_usage():
    """Return CPU utilization percentage for each logical CPU."""
    return psutil.cpu_percent(
        interval=None,
        percpu=True,
    )


def get_cpu_frequency_details():
    """Return current, minimum and maximum CPU frequency in MHz."""
    frequency = psutil.cpu_freq()

    if frequency is None:
        return {
            "current": None,
            "minimum": None,
            "maximum": None,
        }

    return {
        "current": frequency.current,
        "minimum": frequency.min,
        "maximum": frequency.max,
    }


def get_cpu_times():
    """Return CPU time distribution as percentages."""
    cpu_times = psutil.cpu_times_percent(interval=None)

    return cpu_times._asdict()


def get_cpu_statistics():
    """Return CPU context switches, interrupts and other statistics."""
    statistics = psutil.cpu_stats()

    return {
        "context_switches": statistics.ctx_switches,
        "interrupts": statistics.interrupts,
        "soft_interrupts": getattr(
            statistics,
            "soft_interrupts",
            None,
        ),
        "system_calls": getattr(
            statistics,
            "syscalls",
            None,
        ),
    }


def get_cpu_load_average():
    """Return system load averages for 1, 5 and 15 minutes."""

    try:
        load_average = psutil.getloadavg()

        return {
            "1_minute": load_average[0],
            "5_minutes": load_average[1],
            "15_minutes": load_average[2],
        }

    except (OSError, AttributeError, NotImplementedError):
        return None


def get_cpu_temperature():
    """Return the highest detected CPU temperature in Celsius."""

    try:
        temperatures = psutil.sensors_temperatures()

    except (
        AttributeError,
        NotImplementedError,
        OSError,
    ):
        return None

    if not temperatures:
        return None

    cpu_keywords = (
        "cpu",
        "core",
        "package",
        "coretemp",
        "k10temp",
        "zenpower",
        "tctl",
        "tdie",
    )

    cpu_readings = []

    for sensor_name, entries in temperatures.items():

        for entry in entries:

            sensor_description = (
                f"{sensor_name} {entry.label}"
            ).lower()

            if not any(
                keyword in sensor_description
                for keyword in cpu_keywords
            ):
                continue

            temperature = entry.current

            if (
                temperature is not None
                and math.isfinite(temperature)
            ):
                cpu_readings.append(temperature)

    return max(cpu_readings) if cpu_readings else None