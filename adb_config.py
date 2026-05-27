"""ADB configuration and device management."""

import os
import subprocess
import shutil

# Try to find adb in known locations
_ADB_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "adb", "adb.exe"),
    os.path.join(os.path.dirname(__file__), "adb", "adb"),
    shutil.which("adb") or "",
]

ADB_BIN = ""
for path in _ADB_CANDIDATES:
    if path and os.path.isfile(path):
        ADB_BIN = path
        break

if not ADB_BIN:
    ADB_BIN = shutil.which("adb") or "adb"

# Default emulator connection
DEFAULT_HOST = "127.0.0.1:5555"

# Supported emulators and their default ADB ports
EMULATOR_PORTS = {
    "BlueStacks": [5555, 5565, 5575, 5585],
    "MEmu": [21503, 21513, 21523],
    "LDPlayer": [5555, 5556, 5557, 5558],
    "Nox": [62001, 62025, 62026],
}


def list_devices() -> list[str]:
    """Return list of connected ADB device serials."""
    try:
        result = subprocess.run(
            [ADB_BIN, "devices"],
            capture_output=True, text=True, timeout=10,
        )
        devices = []
        for line in result.stdout.strip().splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                devices.append(parts[0])
        return devices
    except Exception as e:
        print(f"[ADB] Error listing devices: {e}")
        return []


def connect_device(host: str) -> bool:
    """Connect to an ADB device."""
    try:
        result = subprocess.run(
            [ADB_BIN, "connect", host],
            capture_output=True, text=True, timeout=10,
        )
        return "connected" in result.stdout.lower()
    except Exception as e:
        print(f"[ADB] Connection error: {e}")
        return False


def get_screen_resolution(host: str) -> tuple[int, int] | None:
    """Get the screen resolution of the connected device."""
    try:
        result = subprocess.run(
            [ADB_BIN, "-s", host, "shell", "wm", "size"],
            capture_output=True, text=True, timeout=10,
        )
        for line in result.stdout.splitlines():
            if "Physical size" in line or "Override size" in line:
                size_str = line.split(":")[-1].strip()
                w, h = size_str.split("x")
                return int(w), int(h)
    except Exception:
        pass
    return None
