"""Clan Games automation module."""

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
CG_TEMPLATE_DIR = os.path.join(TEMPLATE_DIR, "Clan Games")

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
    """Find a template in the screenshot."""
    for ext in (".png", ""):
        tpl_path = os.path.join(TEMPLATE_DIR, f"{template_name}{ext}")
        if os.path.isfile(tpl_path):
            break
    else:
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


def is_clan_games_active(host: str) -> bool:
    """Check if clan games icon is visible on the screen."""
    ss_path = os.path.join(BASE_DIR, "cg_check.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False
    return _find_template(ss, "clan_games") is not None


def check_clan_games_status(host: str) -> str:
    """Check clan games status: 'active', 'finished', 'busy', or 'unavailable'."""
    ss_path = os.path.join(BASE_DIR, "cg_status.png")
    if not take_screenshot(host, ss_path):
        return "unavailable"
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return "unavailable"

    if _find_template(ss, "clan_games_finished"):
        return "finished"

    for i in range(1, 6):
        if _find_template(ss, f"clan_games_busy_{i}"):
            return "busy"

    if _find_template(ss, "clan_games_validate"):
        return "active"

    return "unavailable"


def validate_clan_games(host: str) -> bool:
    """Attempt to validate/complete a clan games challenge."""
    ss_path = os.path.join(BASE_DIR, "cg_validate.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "clan_games_validate", 0.60)
    if btn:
        print(f"[CLAN GAMES] Validating at ({btn[0]}, {btn[1]})")
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
        time.sleep(1.5)
        return True
    return False


def select_challenge(host: str, challenge_index: int = 0) -> bool:
    """Select a clan games challenge by index."""
    ss_path = os.path.join(BASE_DIR, "cg_select.png")
    if not take_screenshot(host, ss_path):
        return False

    cg_dir = os.path.join(TEMPLATE_DIR, "Clan Games")
    if not os.path.isdir(cg_dir):
        return False

    templates = sorted([
        f for f in os.listdir(cg_dir)
        if f.endswith(".png") and f[0].isdigit()
    ])

    if challenge_index >= len(templates):
        return False

    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    tpl_path = os.path.join(cg_dir, templates[challenge_index])
    tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        return False

    result = cv2.matchTemplate(ss, tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(result)
    if max_val >= MATCH_THRESHOLD:
        h, w = tpl.shape
        cx, cy = max_loc[0] + w // 2, max_loc[1] + h // 2
        run_adb(host, ["shell", "input", "tap", str(cx), str(cy)])
        time.sleep(1.0)
        return True

    return False
