"""Resource collector detection and collection."""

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
TEMPLATE_DIR = os.path.join(BASE_DIR, "Templates")

COLLECTOR_TEMPLATES = {
    "gold_collector": "gold_collector.png",
    "elixir_collector": "elixir_collector.png",
    "de_collector": "DE_collector.png",
}

MATCH_THRESHOLD = 0.55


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


def find_collectors(screenshot_gray) -> list[tuple[str, int, int]]:
    """Find resource collectors that are ready to collect."""
    found: list[tuple[str, int, int]] = []

    for name, tpl_file in COLLECTOR_TEMPLATES.items():
        tpl_path = os.path.join(TEMPLATE_DIR, tpl_file)
        tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
        if tpl is None:
            continue

        result = cv2.matchTemplate(screenshot_gray, tpl, cv2.TM_CCOEFF_NORMED)
        locations = np.where(result >= MATCH_THRESHOLD)

        for pt in zip(*locations[::-1]):
            h, w = tpl.shape
            center_x = pt[0] + w // 2
            center_y = pt[1] + h // 2
            # Deduplicate
            is_dup = False
            for existing in found:
                if abs(existing[1] - center_x) < 30 and abs(existing[2] - center_y) < 30:
                    is_dup = True
                    break
            if not is_dup:
                found.append((name, center_x, center_y))

    return found


def collect_resources(host: str) -> int:
    """Tap all ready collectors. Returns number of collectors tapped."""
    ss_path = os.path.join(BASE_DIR, "collector_check.png")
    if not take_screenshot(host, ss_path):
        return 0

    screenshot = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if screenshot is None:
        return 0

    collectors = find_collectors(screenshot)
    print(f"[COLLECTOR] Found {len(collectors)} collectors")

    for name, x, y in collectors:
        print(f"[COLLECTOR] Tapping {name} at ({x}, {y})")
        run_adb(host, ["shell", "input", "tap", str(x), str(y)])
        time.sleep(0.3)

    return len(collectors)
