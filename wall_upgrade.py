"""Wall upgrade detection and automation."""

import os
import subprocess
import sys
import time

import cv2
import numpy as np

from adb_config import ADB_BIN
from unicode_utils import imread_unicode
from screenshot_utils import take_screenshot

CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

BASE_DIR = os.path.dirname(__file__)
WALLS_DIR = os.path.join(BASE_DIR, "walls")
TEMPLATE_DIR = os.path.join(BASE_DIR, "Templates")

# Wall upgrade costs per level (gold or elixir)
WALL_COSTS = {
    8: 500_000,
    9: 1_000_000,
    10: 2_000_000,
    11: 4_000_000,
    12: 6_000_000,
    13: 7_000_000,
    14: 8_000_000,
    15: 9_000_000,
    16: 10_000_000,
    17: 11_000_000,
    18: 12_000_000,
}

MATCH_THRESHOLD = 0.60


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


def find_wall_level(screenshot_gray, target_level: int) -> list[tuple[int, int]]:
    """Find walls of a specific level in the screenshot."""
    level_dir = os.path.join(WALLS_DIR, str(target_level))
    if not os.path.isdir(level_dir):
        print(f"[WALL] No templates for level {target_level}")
        return []

    found = []
    for fname in os.listdir(level_dir):
        if not fname.endswith(".png"):
            continue
        tpl_path = os.path.join(level_dir, fname)
        tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
        if tpl is None:
            continue

        result = cv2.matchTemplate(screenshot_gray, tpl, cv2.TM_CCOEFF_NORMED)
        locations = np.where(result >= MATCH_THRESHOLD)

        for pt in zip(*locations[::-1]):
            h, w = tpl.shape
            center = (pt[0] + w // 2, pt[1] + h // 2)
            # Deduplicate nearby matches
            is_dup = False
            for existing in found:
                if abs(existing[0] - center[0]) < 20 and abs(existing[1] - center[1]) < 20:
                    is_dup = True
                    break
            if not is_dup:
                found.append(center)

    return found


def validate_upgrade_window(screenshot_gray) -> tuple[int, int] | None:
    """Check if the wall upgrade confirmation window is showing."""
    validate_patterns = []
    for level_dir_name in os.listdir(WALLS_DIR):
        validate_dir = os.path.join(WALLS_DIR, level_dir_name, "Validate_Upgrade")
        if os.path.isdir(validate_dir):
            for fname in os.listdir(validate_dir):
                if fname.endswith(".png"):
                    validate_patterns.append(os.path.join(validate_dir, fname))

    for tpl_path in validate_patterns:
        tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
        if tpl is None:
            continue
        result = cv2.matchTemplate(screenshot_gray, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        if max_val >= 0.70:
            h, w = tpl.shape
            return (max_loc[0] + w // 2, max_loc[1] + h // 2)
    return None


def upgrade_walls(host: str, from_level: int, max_upgrades: int = 5) -> int:
    """Find and upgrade walls from a specific level.

    Returns the number of walls upgraded.
    """
    upgraded = 0

    for _ in range(max_upgrades):
        # Take fresh screenshot
        ss_path = os.path.join(BASE_DIR, "wall_check.png")
        if not take_screenshot(host, ss_path):
            break

        screenshot = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
        if screenshot is None:
            break

        walls = find_wall_level(screenshot, from_level)
        if not walls:
            print(f"[WALL] No more level {from_level} walls found")
            break

        wall = walls[0]
        print(f"[WALL] Tapping wall at ({wall[0]}, {wall[1]})")
        run_adb(host, ["shell", "input", "tap", str(wall[0]), str(wall[1])])
        time.sleep(1.0)

        # Look for upgrade button
        ss2_path = os.path.join(BASE_DIR, "wall_check2.png")
        take_screenshot(host, ss2_path)
        ss2 = imread_unicode(ss2_path, cv2.IMREAD_GRAYSCALE)
        if ss2 is None:
            break

        upgrade_btn = validate_upgrade_window(ss2)
        if upgrade_btn:
            print(f"[WALL] Upgrading wall at ({upgrade_btn[0]}, {upgrade_btn[1]})")
            run_adb(host, ["shell", "input", "tap", str(upgrade_btn[0]), str(upgrade_btn[1])])
            time.sleep(0.5)
            upgraded += 1
        else:
            print("[WALL] No upgrade button found, closing")
            run_adb(host, ["shell", "input", "keyevent", "4"])
            time.sleep(0.5)

    return upgraded
