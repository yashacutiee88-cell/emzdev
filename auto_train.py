"""Smart auto-train army management."""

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
TRAIN_DIR = os.path.join(TEMPLATE_DIR, "Smart_Auto_train")

MATCH_THRESHOLD = 0.52

# Army compositions
ARMY_DRAGON = {
    "dragons": 13,
    "balloons": 15,
    "rage": 4,
    "freeze": 3,
}

ARMY_EDRAG = {
    "e_drags": 10,
    "balloons": 15,
    "rage": 4,
    "freeze": 3,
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


def _find_template(screenshot_gray, template_name: str, search_dir: str = ""):
    search_dir = search_dir or TEMPLATE_DIR
    tpl_path = os.path.join(search_dir, f"{template_name}.png")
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


def open_army_window(host: str) -> bool:
    """Open the army training window."""
    ss_path = os.path.join(BASE_DIR, "train_check.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "army_window", TRAIN_DIR)
    if btn:
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
        time.sleep(1.5)
        return True
    return False


def check_army_ready(host: str) -> bool:
    """Check if the army is fully trained."""
    ss_path = os.path.join(BASE_DIR, "army_ready.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    # Check if army is full by looking for army space indicator
    for i in range(8):
        result = _find_template(ss, f"army_space_{i}", TRAIN_DIR)
        if result:
            return True
    return False


def use_saved_army(host: str) -> bool:
    """Use a saved army composition."""
    ss_path = os.path.join(BASE_DIR, "train_use.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    btn = _find_template(ss, "use_button", TRAIN_DIR)
    if btn:
        run_adb(host, ["shell", "input", "tap", str(btn[0]), str(btn[1])])
        time.sleep(1.0)

        # Confirm use
        if not take_screenshot(host, ss_path):
            return False
        ss2 = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
        if ss2 is None:
            return False

        confirm = _find_template(ss2, "use_army_recipe_window", TRAIN_DIR)
        if confirm:
            run_adb(host, ["shell", "input", "tap", str(confirm[0]), str(confirm[1])])
            time.sleep(0.5)
            return True
    return False


def remove_troops(host: str) -> bool:
    """Remove current troops before training new ones."""
    ss_path = os.path.join(BASE_DIR, "train_remove.png")
    if not take_screenshot(host, ss_path):
        return False
    ss = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
    if ss is None:
        return False

    trash = _find_template(ss, "trash_icon", TRAIN_DIR)
    if trash:
        run_adb(host, ["shell", "input", "tap", str(trash[0]), str(trash[1])])
        time.sleep(0.5)

        # Confirm removal
        if not take_screenshot(host, ss_path):
            return False
        ss2 = imread_unicode(ss_path, cv2.IMREAD_GRAYSCALE)
        if ss2 is None:
            return False

        confirm = _find_template(ss2, "remove_troops_window", TRAIN_DIR)
        if confirm:
            run_adb(host, ["shell", "input", "tap", str(confirm[0]), str(confirm[1])])
            time.sleep(0.5)
            return True
    return False


def train_army(host: str, attack_type: str = "Dragon_Attack") -> bool:
    """Train the army for the specified attack type."""
    if not open_army_window(host):
        print("[TRAIN] Could not open army window")
        return False

    time.sleep(1.0)

    # Use saved army composition
    if use_saved_army(host):
        print("[TRAIN] Using saved army composition")
        return True

    print("[TRAIN] No saved army found, manual training required")
    return False
