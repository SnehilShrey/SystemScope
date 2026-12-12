from pathlib import Path

DRM_PATH = Path("/sys/class/drm")

GPU_MODELS = {
    "743f": {
        "name": "AMD Radeon RX 6400/6500 XT/6500M",
        "architecture": "Navi 24",
        "type": "Dedicated GPU",
    },
    "1638": {
        "name": "AMD Radeon Vega",
        "architecture": "Cezanne",
        "type": "Integrated GPU",
    },
}


def read_value(path):
    """Read a numeric value from a sysfs file."""

    try:
        return int(path.read_text().strip(), 0)
    except (OSError, ValueError):
        return None


def get_gpu_temperatures(device_path):
    """Read available GPU temperature sensors."""

    temperatures = {}

    for hwmon in device_path.glob("hwmon/hwmon*"):

        for sensor in hwmon.glob("temp*_input"):

            value = read_value(sensor)

            if value is None:
                continue

            label_file = sensor.with_name(
                sensor.name.replace("_input", "_label")
            )

            try:
                label = label_file.read_text().strip().lower()
            except OSError:
                label = sensor.stem

            temperatures[label] = round(value / 1000, 1)

    return temperatures


def get_gpu_frequency(device_path):
    """Read GPU clock frequency in MHz."""

    for hwmon in device_path.glob("hwmon/hwmon*"):

        for sensor in hwmon.glob("freq*_input"):

            value = read_value(sensor)

            if value is not None:
                return round(value / 1_000_000, 1)

    return None


def get_gpu_memory(device_path):
    """Read GPU VRAM and shared memory statistics."""

    return {
        "vram_total": read_value(
            device_path / "mem_info_vram_total"
        ),
        "vram_used": read_value(
            device_path / "mem_info_vram_used"
        ),
        "gtt_total": read_value(
            device_path / "mem_info_gtt_total"
        ),
        "gtt_used": read_value(
            device_path / "mem_info_gtt_used"
        ),
    }


def get_gpu_devices():
    """Discover AMD GPUs and collect available monitoring data."""

    devices = []

    for card in sorted(DRM_PATH.glob("card[0-9]")):

        device_path = card / "device"

        vendor = read_value(
            device_path / "vendor"
        )

        if vendor != 0x1002:
            continue

        device_id = read_value(
            device_path / "device"
        )

        if device_id is None:
            continue

        device_id_hex = f"{device_id:04x}"

        model = GPU_MODELS.get(
            device_id_hex,
            {
                "name": f"AMD GPU ({device_id_hex})",
                "architecture": "Unknown",
                "type": "AMD GPU",
            },
        )

        try:
            status = (
                device_path / "power/runtime_status"
            ).read_text().strip()
        except OSError:
            status = "unknown"

        try:
            driver = (device_path / "driver").resolve().name
        except OSError:
            driver = "Unknown"

        suspended = status == "suspended"

        devices.append({
            "card": card.name,
            "name": model["name"],
            "architecture": model["architecture"],
            "type": model["type"],
            "pci_id": device_id_hex,
            "driver": driver,
            "power_state": status,

            "utilization": (
                None if suspended else read_value(
                    device_path / "gpu_busy_percent"
                )
            ),

            "temperatures": (
                {} if suspended else
                get_gpu_temperatures(device_path)
            ),

            "frequency": (
                None if suspended else
                get_gpu_frequency(device_path)
            ),

            "memory": get_gpu_memory(device_path),
        })

    return devices