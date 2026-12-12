import ctypes
import platform
from pathlib import Path

import psutil

# ---------------------------------------------------------------------------
# Common helpers
# ---------------------------------------------------------------------------

def _read_value(path):
    """Read an integer from a sysfs file."""
    try:
        return int(path.read_text().strip())
    except (OSError, ValueError, TypeError):
        return None


def _read_text(path):
    """Read a text value from a sysfs file."""
    try:
        value = path.read_text().strip()
        return value if value else None
    except OSError:
        return None


def _calculate_remaining_time(status, energy_now, energy_full, power):
    """Estimate battery time remaining in seconds."""

    if not power or power <= 0:
        return None

    if status == "Discharging" and energy_now is not None:
        return int((energy_now / power) * 3600)

    if status == "Charging" and energy_full is not None:
        remaining = max(energy_full - energy_now, 0)
        return int((remaining / power) * 3600)

    return None


# ---------------------------------------------------------------------------
# Linux battery information
# ---------------------------------------------------------------------------

def _get_linux_battery_info():
    supply_path = Path("/sys/class/power_supply")

    batteries = sorted(supply_path.glob("BAT*"))

    if not batteries:
        return None

    battery = next(
        (
            item for item in batteries
            if _read_value(item / "present") != 0
        ),
        None,
    )

    if battery is None:
        return None

    status = _read_text(battery / "status") or "Unknown"

    percentage = _read_value(battery / "capacity")

    # Energy values are reported in micro-watt-hours.
    energy_now_raw = _read_value(battery / "energy_now")
    energy_full_raw = _read_value(battery / "energy_full")
    energy_design_raw = _read_value(battery / "energy_full_design")

    energy_now = (
        energy_now_raw / 1_000_000
        if energy_now_raw is not None else None
    )

    energy_full = (
        energy_full_raw / 1_000_000
        if energy_full_raw is not None else None
    )

    energy_design = (
        energy_design_raw / 1_000_000
        if energy_design_raw is not None else None
    )

    # Voltage is reported in microvolts.
    voltage_raw = _read_value(battery / "voltage_now")

    voltage = (
        voltage_raw / 1_000_000
        if voltage_raw is not None else None
    )

    # Power is reported in microwatts.
    power_raw = _read_value(battery / "power_now")

    power = (
        power_raw / 1_000_000
        if power_raw is not None else None
    )

    # If power_now is unavailable, calculate power from current and voltage.
    if power is None:
        current_raw = _read_value(battery / "current_now")

        if current_raw is not None and voltage is not None:
            current = current_raw / 1_000_000
            power = current * voltage

    # Some batteries expose charge instead of energy.
    if energy_now is None:
        charge_now = _read_value(battery / "charge_now")
        charge_full = _read_value(battery / "charge_full")
        charge_design = _read_value(battery / "charge_full_design")

        if voltage is not None:
            if charge_now is not None:
                energy_now = charge_now * voltage / 1_000_000

            if charge_full is not None:
                energy_full = charge_full * voltage / 1_000_000

            if charge_design is not None:
                energy_design = charge_design * voltage / 1_000_000

    # Calculate percentage if the OS does not expose it.
    if percentage is None and energy_now is not None and energy_full:
        percentage = round((energy_now / energy_full) * 100)

    # Battery health = current full capacity / original design capacity.
    health = None

    if energy_full is not None and energy_design:
        health = round((energy_full / energy_design) * 100, 1)

    cycle_count = _read_value(battery / "cycle_count")

    # Temperature is usually reported in tenths of a degree Celsius.
    temperature_raw = _read_value(battery / "temp")

    temperature = (
        temperature_raw / 10
        if temperature_raw is not None else None
    )

    # Detect AC adapter or external power connection.
    ac_connected = None

    for source in supply_path.iterdir():
        if source == battery:
            continue

        source_type = _read_text(source / "type")

        if source_type in ("Mains", "USB", "USB_C"):
            online = _read_value(source / "online")

            if online is not None:
                ac_connected = bool(online)

                if ac_connected:
                    break

    remaining_time = _calculate_remaining_time(
        status,
        energy_now,
        energy_full,
        power,
    )

    return {
        "available": True,
        "source": "Linux sysfs",

        "vendor": _read_text(battery / "manufacturer"),
        "model": _read_text(battery / "model_name"),
        "technology": _read_text(battery / "technology"),

        "status": status,
        "percentage": percentage,
        "health": health,

        "energy_now": energy_now,
        "energy_full": energy_full,
        "energy_design": energy_design,

        "voltage": voltage,
        "power": power,

        "cycle_count": cycle_count,
        "temperature": temperature,

        "ac_connected": ac_connected,
        "time_remaining": remaining_time,
    }


# ---------------------------------------------------------------------------
# Windows battery information
# ---------------------------------------------------------------------------

def _get_windows_battery_info():

    class SYSTEM_POWER_STATUS(ctypes.Structure):
        _fields_ = [
            ("ACLineStatus", ctypes.c_byte),
            ("BatteryFlag", ctypes.c_byte),
            ("BatteryLifePercent", ctypes.c_byte),
            ("SystemStatusFlag", ctypes.c_byte),
            ("BatteryLifeTime", ctypes.c_ulong),
            ("BatteryFullLifeTime", ctypes.c_ulong),
        ]

    status_data = SYSTEM_POWER_STATUS()

    try:
        success = ctypes.windll.kernel32.GetSystemPowerStatus(
            ctypes.byref(status_data)
        )

        if not success:
            return None

    except (AttributeError, OSError):
        return None

    battery = psutil.sensors_battery()

    percentage = (
        round(battery.percent, 1)
        if battery is not None else
        (
            status_data.BatteryLifePercent
            if status_data.BatteryLifePercent != 255 else None
        )
    )

    ac_connected = (
        bool(status_data.ACLineStatus)
        if status_data.ACLineStatus != 255 else None
    )

    if battery is not None:
        if battery.power_plugged:
            battery_status = "Charging" if percentage != 100 else "Fully charged"
        else:
            battery_status = "Discharging"
    else:
        battery_status = "Unknown"

    time_remaining = (
        battery.secsleft
        if battery is not None and battery.secsleft >= 0
        else None
    )

    return {
        "available": True,
        "source": "Windows Power API",

        "vendor": None,
        "model": None,
        "technology": None,

        "status": battery_status,
        "percentage": percentage,
        "health": None,

        "energy_now": None,
        "energy_full": None,
        "energy_design": None,

        "voltage": None,
        "power": None,

        "cycle_count": None,
        "temperature": None,

        "ac_connected": ac_connected,
        "time_remaining": time_remaining,
    }


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------

def get_battery_info():
    """Return battery information in a common cross-platform format."""

    system = platform.system()

    try:
        if system == "Linux":
            return _get_linux_battery_info()

        if system == "Windows":
            return _get_windows_battery_info()

    except (OSError, ValueError, PermissionError):
        return None

    return None