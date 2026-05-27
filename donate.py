"""Clan donation automation."""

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


def _find_template(screenshot_gray, template_name: str):
    tpl_path = os.path.join(TEMPLATE_DIR, f"{template_name}.png")
    tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        return None
    result = cv2.matchTemplate(screenshot_gray, tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val >= MATCH_THRESHOLD:
        h, w = tpl.shape
        return (max_loc[0] + w // 2, max_loc[1] + h // 2)
    return None


def check_donation_request(host: str) -> bool:
    """Check if there's a donation request in chat."""
    ss_path = os.path.join(BASE_DIR, "donate_check.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False
    return _find_template(ss, "donate_button") is not None


def donate_troops(host: str) -> bool:
    """Open donation window and donate available troops."""
    ss_path = os.path.join(BASE_DIR, "donate_screen.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    # Find donate button
    btn = _find_template(ss, "donate_button")
    if not btn:
        return False

    print(f"[DONATE] Tapping donate at ({btn[0]}, {btn[1]})")
    run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
    time.sleep(1.0)

    # Check if donation window opened
    if not take_screenshot(host, ss_path):
        return False
    ss2 = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss2 is None:
        return False

    donation_win = _find_template(ss2, "donation_window")
    if donation_win:
        # Tap the first troop slot to donate
        run_adb(host, ["shell", "input", "tap", str(donation_win[0] - 80), str(donation_win[1] + 50)])
        time.sleep(0.5)
        # Close donation window
        run_adb(host, ["shell", "input", "keyevent", "4"])
        return True

    return False
