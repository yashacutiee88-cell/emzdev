"""Clan Capital raid automation module."""

import os
import subprocess
import sys
import time

import cv2

from adb_config import ADB_BIN
from unicode_utils import imread_unicode
from screenshot_utils import take_screenshot

CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

BASE_DIR = os.path.dirname(__file__)
TEMPLATE_DIR = os.path.join(BASE_DIR, "Templates")
CC_DIR = os.path.join(TEMPLATE_DIR, "Clan Capital")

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


def _find_template(screenshot_gray, template_name: str, search_dir: str = ""):
    """Find a template match in the screenshot."""
    search_dir = search_dir or CC_DIR
    tpl_path = os.path.join(search_dir, f"{template_name}.png")
    if not os.path.isfile(tpl_path):
        tpl_path = os.path.join(TEMPLATE_DIR, f"{template_name}.png")
    if not os.path.isfile(tpl_path):
        return None

    tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        return None

    result = cv2.matchTemplate(screenshot_gray, tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val >= MATCH_THRESHOLD:
        h, w = tpl.shape
        return (max_loc[0] + w // 2, max_loc[1] + h // 2)
    return None


def is_capital_available(host: str) -> bool:
    """Check if Clan Capital raid is available."""
    ss_path = os.path.join(BASE_DIR, "cc_check.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False
    return _find_template(ss, "capital_available") is not None


def start_capital_raid(host: str) -> bool:
    """Navigate to and start a Clan Capital raid."""
    ss_path = os.path.join(BASE_DIR, "cc_raid.png")

    # Look for the capital available button
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "capital_available")
    if not btn:
        btn = _find_template(ss, "capital_attack_ready")
    if not btn:
        btn = _find_template(ss, "capital_attack_ready_2")

    if btn:
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
        time.sleep(2.0)
        return True

    return False


def check_attacks_available(host: str) -> bool:
    """Check if there are available attacks in the capital."""
    ss_path = os.path.join(BASE_DIR, "cc_attacks.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False
    return _find_template(ss, "available_attacks") is not None


def deploy_capital_troops(host: str) -> bool:
    """Deploy troops during a Clan Capital attack."""
    ss_path = os.path.join(BASE_DIR, "cc_deploy.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    troops_dir = os.path.join(CC_DIR, "Troops")
    if not os.path.isdir(troops_dir):
        return False

    # Find available troop tabs
    found_troops = []
    for fname in os.listdir(troops_dir):
        if not fname.endswith(".png"):
            continue
        tpl = imread_unicode(os.path.join(troops_dir, fname), cv2.IMREAD_GRAYSCALE)
        if tpl is None:
            continue
        result = cv2.matchTemplate(ss, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        if max_val >= MATCH_THRESHOLD:
            h, w = tpl.shape
            found_troops.append((max_loc[0] + w // 2, max_loc[1] + h // 2))

    if not found_troops:
        return False

    # Deploy troops in a line
    deploy_coords = [
        (400, 400), (500, 350), (600, 300), (700, 350), (800, 400),
        (450, 375), (550, 325), (650, 325), (750, 375),
    ]

    for troop_tab in found_troops:
        run_adb(host, ["shell", "input", "tap", str(troop_tab[0]), str(troop_tab[1])])
        time.sleep(0.3)
        for x, y in deploy_coords:
            run_adb(host, ["shell", "input", "tap", str(x), str(y)])

    return True


def return_home(host: str) -> bool:
    """Return home after a capital raid."""
    ss_path = os.path.join(BASE_DIR, "cc_return.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "capital_return")
    if btn:
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
        time.sleep(2.0)
        return True
    return False
