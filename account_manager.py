"""Multi-account management for Simplicity Bot."""

import json
import os
import subprocess
import sys
import time

from adb_config import ADB_BIN
from unicode_utils import imread_unicode
from screenshot_utils import take_screenshot

CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

BASE_DIR = os.path.dirname(__file__)
PROFILES_DIR = os.path.join(BASE_DIR, "profiles")
TEMPLATE_DIR = os.path.join(BASE_DIR, "Templates")

MAX_ACCOUNTS = 5

EMPTY_STATS = {
    "gold": 0,
    "elixir": 0,
    "de": 0,
    "attacks": 0,
    "stars": {"0": 0, "1": 0, "2": 0, "3": 0},
    "last_update_ts": 0,
}


def run_adb(host: str, cmd: list[str]) -> bool:
    try:
        subprocess.run(
            [ADB_BIN, "-s", host] + cmd,
            check=True, capture_output=True, timeout=10,
            creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        return True
    except Exception:
        return False


def get_account_count() -> int:
    """Read the total number of accounts from profiles/accounts.txt."""
    path = os.path.join(PROFILES_DIR, "accounts.txt")
    try:
        with open(path) as f:
            return int(f.read().strip())
    except (FileNotFoundError, ValueError):
        return 1


def set_account_count(count: int):
    """Save the account count."""
    count = max(1, min(count, MAX_ACCOUNTS))
    os.makedirs(PROFILES_DIR, exist_ok=True)
    with open(os.path.join(PROFILES_DIR, "accounts.txt"), "w") as f:
        f.write(str(count))


def load_stats(account_index: int) -> dict:
    """Load statistics for a specific account (1-indexed)."""
    path = os.path.join(PROFILES_DIR, f"Stats_{account_index}.json")
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return EMPTY_STATS.copy()


def save_stats(account_index: int, stats: dict):
    """Save statistics for a specific account."""
    os.makedirs(PROFILES_DIR, exist_ok=True)
    path = os.path.join(PROFILES_DIR, f"Stats_{account_index}.json")
    with open(path, "w") as f:
        json.dump(stats, f, indent=2)


def update_stats(account_index: int, gold: int = 0, elixir: int = 0,
                 de: int = 0, stars: int = 0):
    """Update statistics after an attack."""
    import time as _time
    stats = load_stats(account_index)
    stats["gold"] += gold
    stats["elixir"] += elixir
    stats["de"] += de
    stats["attacks"] += 1
    stars_key = str(min(stars, 3))
    stats["stars"][stars_key] = stats["stars"].get(stars_key, 0) + 1
    stats["last_update_ts"] = int(_time.time())
    save_stats(account_index, stats)


def reset_stats(account_index: int):
    """Reset statistics for a specific account."""
    save_stats(account_index, EMPTY_STATS.copy())


def switch_account(host: str, target_index: int) -> bool:
    """Switch to a different Supercell ID account.

    Uses the in-game account switching through Settings > Supercell ID.
    """
    print(f"[ACCOUNT] Switching to account {target_index}")

    # Open settings
    ss_path = os.path.join(BASE_DIR, "account_switch.png")

    # Tap settings gear (top-right area)
    run_adb(host, ["shell", "input", "tap", "1540", "20"])
    time.sleep(1.5)

    if not take_screenshot(host, ss_path):
        return False
    import cv2
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    # Tap "Connected" / Supercell ID button
    tpl_path = os.path.join(TEMPLATE_DIR, "account_counter.png")
    tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
    if tpl is not None:
        result = cv2.matchTemplate(ss, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        if max_val >= 0.50:
            h, w = tpl.shape
            run_adb(host, ["shell", "input", "tap",
                           str(max_loc[0] + w // 2),
                           str(max_loc[1] + h // 2)])
            time.sleep(2.0)

    # Tap the target account slot
    # Accounts are typically listed vertically with ~80px spacing
    account_y = 250 + (target_index - 1) * 80
    run_adb(host, ["shell", "input", "tap", "800", str(account_y)])
    time.sleep(2.0)

    # Confirm switch
    run_adb(host, ["shell", "input", "tap", "800", "600"])
    time.sleep(5.0)

    print(f"[ACCOUNT] Switched to account {target_index}")
    return True
