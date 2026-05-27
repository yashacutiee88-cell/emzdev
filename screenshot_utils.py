"""Screenshot utilities using ADB."""

import os
import subprocess
import sys
import time

from adb_config import ADB_BIN

CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

DEFAULT_OUTPUT = os.path.join(os.path.dirname(__file__), "screenshot.png")


def take_screenshot(host: str = "", output_path: str = DEFAULT_OUTPUT) -> str | None:
    """Capture a screenshot from the connected device via ADB.

    Returns the path to the saved screenshot, or None on failure.
    """
    if not host:
        from main import host as default_host
        host = default_host

    device_path = "/sdcard/simplicity_screen.png"

    try:
        # Capture screenshot on device
        subprocess.run(
            [ADB_BIN, "-s", host, "shell", "screencap", "-p", device_path],
            check=True, capture_output=True, timeout=15,
            creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        # Pull to local machine
        subprocess.run(
            [ADB_BIN, "-s", host, "pull", device_path, output_path],
            check=True, capture_output=True, timeout=15,
            creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        # Clean up device file
        subprocess.run(
            [ADB_BIN, "-s", host, "shell", "rm", device_path],
            capture_output=True, timeout=10,
            creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        if os.path.isfile(output_path):
            return output_path
    except subprocess.TimeoutExpired:
        print("[SCREENSHOT] Timeout capturing screenshot")
    except subprocess.CalledProcessError as e:
        print(f"[SCREENSHOT] ADB error: {e.stderr.decode().strip()}")
    except Exception as e:
        print(f"[SCREENSHOT] Unexpected error: {e}")

    return None


def take_screenshot_fast(host: str = "", output_path: str = DEFAULT_OUTPUT) -> str | None:
    """Faster screenshot using exec-out (no temp file on device)."""
    if not host:
        from main import host as default_host
        host = default_host

    try:
        result = subprocess.run(
            [ADB_BIN, "-s", host, "exec-out", "screencap", "-p"],
            capture_output=True, timeout=15,
            creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        if result.returncode == 0 and len(result.stdout) > 100:
            with open(output_path, "wb") as f:
                f.write(result.stdout)
            return output_path
    except Exception as e:
        print(f"[SCREENSHOT-FAST] Error: {e}")

    # Fallback to standard method
    return take_screenshot(host, output_path)
