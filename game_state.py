"""Game state detection and navigation helpers."""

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


def _find_template(screenshot_gray, template_name: str, threshold: float = MATCH_THRESHOLD):
    tpl_path = os.path.join(TEMPLATE_DIR, f"{template_name}.png")
    tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        return None
    result = cv2.matchTemplate(screenshot_gray, tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val >= threshold:
        h, w = tpl.shape
        return (max_loc[0] + w // 2, max_loc[1] + h // 2)
    return None


def detect_state(host: str) -> str:
    """Detect the current game state.

    Returns one of:
        'home', 'loading', 'attack_search', 'in_battle', 'battle_end',
        'connection_lost', 'another_device', 'client_error', 'unknown'
    """
    ss_path = os.path.join(BASE_DIR, "state_check.png")
    if not take_screenshot(host, ss_path):
        return "unknown"
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return "unknown"

    checks = [
        ("Connection_lost", "connection_lost"),
        ("Client_error!", "client_error"),
        ("Another_device", "another_device"),
        ("Loading_screen", "loading"),
        ("end", "battle_end"),
        ("end_battle", "in_battle"),
        ("attack_criteria", "attack_search"),
    ]

    for template, state in checks:
        if _find_template(ss, template, 0.50):
            return state

    return "home"


def handle_connection_lost(host: str) -> bool:
    """Handle connection lost dialog by tapping reload."""
    ss_path = os.path.join(BASE_DIR, "conn_lost.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "Connection_lost")
    if btn:
        # Tap the reload/retry button (usually below the message)
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1] + 60)])
        time.sleep(5.0)
        return True
    return False


def handle_another_device(host: str) -> bool:
    """Handle 'another device' dialog."""
    ss_path = os.path.join(BASE_DIR, "another_dev.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "Another_device")
    if btn:
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1] + 60)])
        time.sleep(5.0)
        return True
    return False


def handle_client_error(host: str) -> bool:
    """Handle client error dialog."""
    ss_path = os.path.join(BASE_DIR, "client_err.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "Client_error!")
    if btn:
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1] + 60)])
        time.sleep(5.0)
        return True
    return False


def close_popups(host: str) -> int:
    """Close any open popup windows. Returns number of popups closed."""
    closed = 0
    close_buttons = [
        "close_button_layout", "close_button_profile",
        "close_button_setting", "close_button_shield",
        "close_button_shop", "events",
    ]

    ss_path = os.path.join(BASE_DIR, "popup_check.png")
    if not take_screenshot(host, ss_path):
        return 0
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return 0

    for btn_name in close_buttons:
        btn = _find_template(ss, btn_name)
        if btn:
            run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
            time.sleep(0.5)
            closed += 1

    return closed


def zoom_out(host: str):
    """Zoom out the game view to see the full base."""
    # Pinch to zoom out
    run_adb(host, [
        "shell", "input", "pinch",
        "800", "450", "800", "450",
        "200", "800", "10",
    ])
    time.sleep(1.0)


def tap_attack_button(host: str) -> bool:
    """Tap the attack button from the home screen."""
    ss_path = os.path.join(BASE_DIR, "attack_btn.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "icon_attack")
    if btn:
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
        time.sleep(1.5)
        return True
    return False


def search_for_base(host: str) -> bool:
    """Tap the 'Find a Match' button to search for a base."""
    # The search button is at a fixed location in most resolutions
    run_adb(host, ["shell", "input", "tap", "150", "500"])
    time.sleep(2.0)
    return True


def return_home(host: str) -> bool:
    """Return to the home village."""
    run_adb(host, ["shell", "input", "tap", "80", "540"])
    time.sleep(3.0)
    return True
