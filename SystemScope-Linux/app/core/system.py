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

def get_network_interfaces():
    """Return network interface details and their IP addresses."""

    addresses = psutil.net_if_addrs()
    interface_stats = psutil.net_if_stats()

    interfaces = []

    for name, address_list in addresses.items():

        stats = interface_stats.get(name)

        ipv4 = []
        ipv6 = []
        mac = None

        for address in address_list:

            if address.family == getattr(psutil, "AF_LINK", object()):
                mac = address.address

            elif address.family == 2:
                if address.address:
                    ipv4.append({
                        "address": address.address,
                        "netmask": address.netmask,
                        "broadcast": address.broadcast,
                    })

            elif address.family == 10 and address.address:
                ipv6.append({
                    "address": address.address.split("%")[0],
                    "netmask": address.netmask,
                })

        name_lower = name.lower()

        if (
            name_lower.startswith(("wl", "wifi"))
            or any(word in name_lower for word in ("wi-fi", "wireless"))
        ):
            interface_type = "Wi-Fi"
        elif any(word in name_lower for word in ("eth", "enp", "eno", "ethernet")):
            interface_type = "Ethernet"
        elif "lo" == name_lower or "loopback" in name_lower:
            interface_type = "Loopback"
        else:
            interface_type = "Other"

        interfaces.append({
            "name": name,
            "type": interface_type,
            "is_up": stats.isup if stats else False,
            "speed": stats.speed if stats else 0,
            "mtu": stats.mtu if stats else 0,
            "mac": mac or "Unavailable",
            "ipv4": ipv4,
            "ipv6": ipv6,
        })

    return interfaces


def get_network_interface_counters():
    """Return cumulative traffic counters for every network interface."""

    counters = psutil.net_io_counters(pernic=True)

    if not counters:
        return {}

    result = {}

    for name, counter in counters.items():

        result[name] = {
            "bytes_sent": counter.bytes_sent,
            "bytes_recv": counter.bytes_recv,
            "packets_sent": counter.packets_sent,
            "packets_recv": counter.packets_recv,
            "errin": counter.errin,
            "errout": counter.errout,
            "dropin": counter.dropin,
            "dropout": counter.dropout,
        }

    return result


def get_network_default_gateway():
    """Return the default network gateway."""

    if platform.system() == "Linux":

        output = run_command(["ip", "route", "show", "default"])

        for line in output.splitlines():
            parts = line.split()

            if "via" in parts:
                return parts[parts.index("via") + 1]

    elif platform.system() == "Windows":

        output = run_command([
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "Get-NetRoute -DestinationPrefix '0.0.0.0/0' "
                "-ErrorAction SilentlyContinue | "
                "Sort-Object RouteMetric | "
                "Select-Object -First 1 -ExpandProperty NextHop"
            )
        ])

        if output:
            return output.splitlines()[0].strip()

    return "Unavailable"


def get_network_dns_servers():
    """Return configured DNS server addresses."""

    dns_servers = []

    if platform.system() == "Linux":

        try:
            with open("/etc/resolv.conf", encoding="utf-8") as file:

                for line in file:

                    parts = line.split()

                    if len(parts) >= 2 and parts[0] == "nameserver":
                        dns_servers.append(parts[1])

        except OSError:
            pass

    elif platform.system() == "Windows":

        output = run_command([
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "Get-DnsClientServerAddress | "
                "ForEach-Object { $_.ServerAddresses }"
            )
        ])

        dns_servers = [
            address.strip()
            for address in output.splitlines()
            if address.strip()
        ]

    return list(dict.fromkeys(dns_servers))

def get_os_details():
    """Return operating system and environment information."""

    import datetime
    import time

    system = platform.system()

    details = {
        "os_name": platform.system(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "kernel": platform.release(),
        "hostname": platform.node(),
        "manufacturer": "Unavailable",
        "model": "Unavailable",
        "boot_time": "Unavailable",
        "uptime": "Unavailable",
        "desktop_environment": "Unavailable",
        "display_server": "N/A",
        "python_version": platform.python_version(),
        "timezone": datetime.datetime.now().astimezone().tzname()
        or "Unavailable",
        "locale": "Unavailable",
        "username": os.environ.get("USERNAME")
        or os.environ.get("USER")
        or "Unavailable",
        "shell": os.environ.get("SHELL")
        or os.environ.get("COMSPEC")
        or "Unavailable",
    }

    # -------------------------------------------------------
    # Linux information
    # -------------------------------------------------------

    if system == "Linux":

        try:
            with open("/etc/os-release", encoding="utf-8") as file:
                os_info = {}

                for line in file:
                    if "=" in line:
                        key, value = line.rstrip().split("=", 1)
                        os_info[key] = value.strip().strip('"')

            details["os_name"] = os_info.get(
                "PRETTY_NAME",
                platform.system(),
            )

            details["os_version"] = os_info.get(
                "VERSION",
                os_info.get("VERSION_ID", "Unavailable"),
            )

        except OSError:
            pass

        details["desktop_environment"] = (
            os.environ.get("XDG_CURRENT_DESKTOP")
            or os.environ.get("DESKTOP_SESSION")
            or "Unavailable"
        )

        details["display_server"] = (
            os.environ.get("XDG_SESSION_TYPE", "Unavailable").capitalize()
        )

        details["locale"] = (
            os.environ.get("LANG")
            or os.environ.get("LC_ALL")
            or "Unavailable"
        )

        details["manufacturer"] = run_command([
            "cat", "/sys/class/dmi/id/sys_vendor"
        ]) or "Unavailable"

        details["model"] = run_command([
            "cat", "/sys/class/dmi/id/product_name"
        ]) or "Unavailable"

    # -------------------------------------------------------
    # Windows information
    # -------------------------------------------------------

    elif system == "Windows":

        output = run_command([
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "$os = Get-CimInstance Win32_OperatingSystem; "
                "$computer = Get-CimInstance Win32_ComputerSystem; "
                "[PSCustomObject]@{ "
                "Caption=$os.Caption; "
                "Version=$os.Version; "
                "Build=$os.BuildNumber; "
                "Manufacturer=$computer.Manufacturer; "
                "Model=$computer.Model "
                "} | ConvertTo-Json -Compress"
            ),
        ])

        if output:
            try:
                import json

                windows_info = json.loads(output)

                details["os_name"] = windows_info.get(
                    "Caption", details["os_name"]
                )

                details["os_version"] = windows_info.get(
                    "Version", details["os_version"]
                )

                details["kernel"] = (
                    f"Build {windows_info.get('Build', 'Unavailable')}"
                )

                details["manufacturer"] = windows_info.get(
                    "Manufacturer", "Unavailable"
                )

                details["model"] = windows_info.get(
                    "Model", "Unavailable"
                )

            except (ValueError, TypeError):
                pass

        details["desktop_environment"] = "Windows Desktop"
        details["display_server"] = "N/A"
        details["locale"] = (
            os.environ.get("LANG")
            or os.environ.get("LC_ALL")
            or "Unavailable"
        )

    # -------------------------------------------------------
    # Common information
    # -------------------------------------------------------

    details["hostname"] = platform.node() or "Unavailable"

    laptop_name = get_laptop_name()

    if (
        laptop_name
        and laptop_name != "Unknown Device"
        and details["model"] == "Unavailable"
    ):
        details["model"] = laptop_name

    try:
        boot_timestamp = psutil.boot_time()

        boot_datetime = datetime.datetime.fromtimestamp(
            boot_timestamp
        )

        details["boot_time"] = boot_datetime.strftime(
            "%d %b %Y, %H:%M:%S"
        )

        uptime_seconds = max(0, int(time.time() - boot_timestamp))

        days, remainder = divmod(uptime_seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, _ = divmod(remainder, 60)

        details["uptime"] = (
            f"{days}d {hours}h {minutes}m"
            if days
            else f"{hours}h {minutes}m"
        )

    except (OSError, ValueError, OverflowError):
        pass

    return details
