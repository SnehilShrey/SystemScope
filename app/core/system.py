import os
import platform
import subprocess

import psutil
from core.cpu import (
    get_cpu_cores,
    get_cpu_frequency,
    get_processor_name,
)


def run_command(command):
    """Run a system command and return its output."""

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )

        if result.returncode == 0:
            return result.stdout.strip()

    except (OSError, subprocess.TimeoutExpired):
        pass

    return ""


def get_laptop_name():
    """Return the computer manufacturer and model."""

    system = platform.system()

    if system == "Linux":

        try:
            with open(
                "/sys/class/dmi/id/product_name",
                encoding="utf-8"
            ) as file:
                model = file.read().strip()

            with open(
                "/sys/class/dmi/id/sys_vendor",
                encoding="utf-8"
            ) as file:
                manufacturer = file.read().strip()

            if model:
                if manufacturer and manufacturer.lower() not in model.lower():
                    return f"{manufacturer} {model}"

                return model

        except OSError:
            pass

    elif system == "Windows":

        model = run_command([
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_ComputerSystem).Model"
        ])

        manufacturer = run_command([
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_ComputerSystem).Manufacturer"
        ])

        if model:
            if manufacturer and manufacturer.lower() not in model.lower():
                return f"{manufacturer} {model}"

            return model

    return platform.node() or "Unknown Device"


def get_gpu_name():
    """Return detected graphics processor names."""

    system = platform.system()

    if system == "Linux":

        output = run_command(["lspci"])

        gpu_names = []

        for line in output.splitlines():

            if any(
                device_type in line.lower()
                for device_type in (
                    "vga compatible controller",
                    "3d controller",
                    "display controller",
                )
            ):
                gpu_names.append(line.split(":", 2)[-1].strip())

        if gpu_names:
            return ", ".join(gpu_names)

    elif system == "Windows":

        output = run_command([
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "Get-CimInstance Win32_VideoController | "
                "ForEach-Object { $_.Name }"
            )
        ])

        gpu_names = [
            name.strip()
            for name in output.splitlines()
            if name.strip()
        ]

        if gpu_names:
            return ", ".join(gpu_names)

    return "Unavailable"


def format_storage_size(size_bytes):
    """Convert bytes into a readable storage size."""

    size_gb = size_bytes / (1024 ** 3)

    if size_gb >= 1024:
        return f"{size_gb / 1024:.2f} TB"

    return f"{size_gb:.1f} GB"

def get_valid_storage_partitions():
    """Return actual storage partitions, excluding virtual filesystems."""

    excluded_filesystems = {
        "squashfs",
        "tmpfs",
        "devtmpfs",
        "overlay",
    }

    partitions = []
    checked_mountpoints = set()

    for partition in psutil.disk_partitions(all=False):

        if partition.fstype.lower() in excluded_filesystems:
            continue

        if partition.mountpoint in checked_mountpoints:
            continue

        checked_mountpoints.add(partition.mountpoint)
        partitions.append(partition)

    return partitions

def get_total_storage():
    """Return total storage across detected local partitions."""

    total_storage = 0
    checked_mountpoints = set()

    for partition in get_valid_storage_partitions():

        if partition.mountpoint in checked_mountpoints:
            continue

        checked_mountpoints.add(partition.mountpoint)

        try:
            usage = psutil.disk_usage(partition.mountpoint)
            total_storage += usage.total

        except (OSError, PermissionError):
            continue

    return format_storage_size(total_storage)


def get_memory_usage():
    """Return current RAM utilization percentage."""

    return psutil.virtual_memory().percent


def get_system_drive_usage():
    """Return utilization percentage of the system drive."""

    system_drive = os.path.abspath(os.sep)

    try:
        return psutil.disk_usage(system_drive).percent

    except (OSError, PermissionError):
        return None


def get_system_summary():
    """Collect static hardware information for the Overview page."""

    cpu_name = get_processor_name()
    gpu_name = get_gpu_name()
    cpu_cores = get_cpu_cores()
    cpu_frequency = get_cpu_frequency()

    frequency_text = (
        f"{cpu_frequency / 1000:.2f} GHz"
        if cpu_frequency is not None
        else "Unavailable"
    )

    memory_total = format_storage_size(
        psutil.virtual_memory().total
    )

    return {
        "laptop_name": get_laptop_name(),
        "processor": cpu_name,
        "graphics": gpu_name,
        "physical_cores": cpu_cores["physical"],
        "logical_cores": cpu_cores["logical"],
        "frequency": frequency_text,
        "memory": memory_total,
        "storage": get_total_storage(),
    }

def get_cpu_model():
    """Return the processor model name across platforms."""

    if platform.system() == "Windows":

        cpu_name = run_command([
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "(Get-CimInstance Win32_Processor | "
                "Select-Object -First 1).Name"
            )
        ])

        if cpu_name:
            return cpu_name

    return get_processor_name()

def get_network_counters():
    """Return cumulative network upload and download bytes."""

    counters = psutil.net_io_counters()

    if counters is None:
        return {
            "bytes_sent": 0,
            "bytes_recv": 0,
        }

    return {
        "bytes_sent": counters.bytes_sent,
        "bytes_recv": counters.bytes_recv,
    }

def get_memory_details():
    """Return RAM capacity information in GB."""

    memory = psutil.virtual_memory()

    return {
        "total": memory.total / (1024 ** 3),
        "used": (memory.total - memory.available) / (1024 ** 3),
        "available": memory.available / (1024 ** 3),
    }


def get_storage_details():
    """Return aggregate storage capacity information in GB."""

    total = 0
    used = 0
    free = 0

    checked_mountpoints = set()

    for partition in get_valid_storage_partitions():

        if partition.mountpoint in checked_mountpoints:
            continue

        checked_mountpoints.add(partition.mountpoint)

        try:
            usage = psutil.disk_usage(partition.mountpoint)

            total += usage.total
            used += usage.used
            free += usage.free

        except (OSError, PermissionError):
            continue

    return {
        "total": total / (1024 ** 3),
        "used": used / (1024 ** 3),
        "free": free / (1024 ** 3),
    }

def get_memory_statistics():
    """Return detailed physical memory statistics."""

    memory = psutil.virtual_memory()

    def to_gb(value):
        if value is None:
            return None

        return round(value / (1024 ** 3), 2)

    return {
        "total": to_gb(memory.total),
        "used": to_gb(memory.used),
        "available": to_gb(memory.available),
        "percent": memory.percent,
        "active": to_gb(getattr(memory, "active", None)),
        "inactive": to_gb(getattr(memory, "inactive", None)),
        "cached": to_gb(getattr(memory, "cached", None)),
        "buffers": to_gb(getattr(memory, "buffers", None)),
        "shared": to_gb(getattr(memory, "shared", None)),
        "slab": to_gb(getattr(memory, "slab", None)),
    }


def get_swap_details():
    """Return swap memory statistics."""

    swap = psutil.swap_memory()

    return {
        "total": round(swap.total / (1024 ** 3), 2),
        "used": round(swap.used / (1024 ** 3), 2),
        "free": round(swap.free / (1024 ** 3), 2),
        "percent": swap.percent,
    }

def get_storage_partitions():
    """Return information about detected storage partitions."""

    partitions = []
    checked_mountpoints = set()

    for partition in get_valid_storage_partitions():

        mountpoint = partition.mountpoint

        if mountpoint in checked_mountpoints:
            continue

        checked_mountpoints.add(mountpoint)

        try:
            usage = psutil.disk_usage(mountpoint)

            partitions.append({
                "device": partition.device,
                "mountpoint": mountpoint,
                "filesystem": partition.fstype,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": usage.percent,
            })

        except (OSError, PermissionError):
            continue

    return partitions


def get_disk_io_counters():
    """Return cumulative disk read/write statistics."""

    counters = psutil.disk_io_counters()

    if counters is None:
        return None

    return {
        "read_bytes": counters.read_bytes,
        "write_bytes": counters.write_bytes,
        "read_count": counters.read_count,
        "write_count": counters.write_count,
        "read_time": counters.read_time,
        "write_time": counters.write_time,
    }