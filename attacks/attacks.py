"""Unified attack module containing both Dragon and Electro-Dragon strategies.

Usage
-----
`run_attack(cfg)` is the single entry-point the GUI (or main loop) should call.
`cfg["attack"]` must be one of:
    * "Dragon_Attack"
    * "ElectroDragon_Attack"

The side (top-left vs top-right) is chosen randomly each invocation.
"""

from __future__ import annotations
import os, sys, subprocess, time, random
import cv2, numpy as np

# project paths
project_root = os.path.abspath(os.path.join(__file__, os.pardir, os.pardir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import main
from adb_config import ADB_BIN
from screenshot_utils import take_screenshot
from unicode_utils import imread_unicode

CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

BASE_DIR = project_root
TEMPLATE_DIR = os.path.join(BASE_DIR, "Templates")
SCREENSHOT_PATH = os.path.join(BASE_DIR, "toAttack.png")

# templates / tab names
TM_NAMES = [
    "dragon", "E_Drag", "balloon", "siege_with_troops", "empty_siege",
    "queen", "bk", "warden", "prince", "rc", "rage", "freeze",
    "event_goblin", "azure_dragon",
]

MATCH_THRESHOLD = 0.52
TABS: dict[str, tuple[int, int]] = {}

# LEFT-side coordinates
DRAGON_L = [
    (170, 384), (214, 348), (246, 327), (270, 306), (305, 285), (345, 255),
    (368, 238), (396, 216), (417, 201), (442, 182), (487, 152), (535, 121),
    (640, 35), (442, 182),
]
BALLOON_L = [
    (170, 384), (214, 348), (246, 327), (270, 306), (305, 285), (345, 255),
    (368, 238), (396, 216), (417, 201), (444, 183), (486, 154), (534, 122),
    (345, 255), (444, 183), (368, 238), (246, 327), (417, 201),
]
RAGE_L = [(549, 353), (674, 247), (797, 317), (690, 439), (777, 403)]
FREEZE_L = [(614, 371), (769, 276), (770, 363), (704, 494), (798, 405), (874, 405)]

HERO_L = [
    {"name": "siege_machine", "coord": (364, 236)},
    {"name": "Queen", "coord": (364, 236)},
    {"name": "BK", "coord": (513, 135)},
    {"name": "Warden", "coord": (445, 191)},
    {"name": "Prince", "coord": (445, 191)},
    {"name": "RC", "coord": (426, 204)},
]
HERO_L_MEDIAN = HERO_L

# RIGHT-side coordinates
DRAGON_R = [
    (1344, 346), (1272, 295), (1234, 261), (1191, 229), (1150, 200), (1116, 173),
    (1074, 138), (1042, 114), (1000, 91), (946, 47), (904, 18), (1033, 108),
    (1091, 152), (1109, 172),
]
BALLOON_R = DRAGON_R.copy()
BALLOON_R.extend([(1207, 209), (1296, 273), (1311, 256)])

SCREEN_W = 1600

HERO_R_MEDIAN = [
    {"name": h["name"], "coord": (SCREEN_W - 1 - h["coord"][0], h["coord"][1])}
    for h in HERO_L_MEDIAN
]

E_DRAGON_L = DRAGON_L[2:12]
E_DRAGON_R = DRAGON_R[2:12]

RAGE_R = [(SCREEN_W - 1 - x, y) for x, y in RAGE_L]
FREEZE_R = [(SCREEN_W - 1 - x, y) for x, y in FREEZE_L]
AZURE_DRAGON_L = [HERO_L_MEDIAN[2]["coord"]]
AZURE_DRAGON_R = [HERO_R_MEDIAN[2]["coord"]]

PATTERNS = {
    "left": {
        "dragon": DRAGON_L,
        "e_drag": E_DRAGON_L,
        "balloon": BALLOON_L,
        "heroes": HERO_L_MEDIAN,
        "rage": RAGE_L,
        "freeze": FREEZE_L,
        "azure_dragon": AZURE_DRAGON_L,
    },
    "right": {
        "dragon": DRAGON_R,
        "e_drag": E_DRAGON_R,
        "balloon": BALLOON_R,
        "heroes": HERO_R_MEDIAN,
        "rage": RAGE_R,
        "freeze": FREEZE_R,
        "azure_dragon": AZURE_DRAGON_R,
    },
}

DEPLOY_COORDS: dict[str, list] = {}


# ADB helpers
def run_adb(cmd):
    try:
        kwargs = {"check": True, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
        if sys.platform == "win32":
            kwargs["creationflags"] = CREATE_NO_WINDOW
        subprocess.run([ADB_BIN, "-s", main.host] + cmd, **kwargs)
        return True
    except subprocess.CalledProcessError as e:
        print("[ADB]", e.stderr.decode().strip())
        return False


# Imaging helpers
def capture_screenshot():
    out_path = take_screenshot(main.host, output_path=SCREENSHOT_PATH)
    if not out_path:
        print("[ERROR] take_screenshot failed")
        return None
    img = imread_unicode(out_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        print(f"[ERROR] {out_path} returned None")
    return img


def find_tab(template_name: str, screenshot):
    path = os.path.join(TEMPLATE_DIR, f"{template_name}.png")
    tpl = imread_unicode(path, cv2.IMREAD_GRAYSCALE)
    if tpl is None:
        print("[TPL] missing", path)
        return None
    if screenshot is None:
        return None
    res = cv2.matchTemplate(screenshot, tpl, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, max_loc = cv2.minMaxLoc(res)
    if max_val < MATCH_THRESHOLD:
        print(f"[TPL] {template_name} not found ({max_val:.2f})")
        return None
    h, w = tpl.shape
    return (max_loc[0] + w // 2, max_loc[1] + h // 2)


def update_tabs():
    print("\n=== Detecting troop tabs ===")
    shot = capture_screenshot()
    if shot is None:
        return {}

    raw: dict[str, tuple[int, int] | None] = {
        name.lower(): find_tab(name, shot) for name in TM_NAMES
    }

    def match_score(name: str) -> tuple[tuple[int, int] | None, float]:
        tpl_path = os.path.join(TEMPLATE_DIR, f"{name}.png")
        tpl = imread_unicode(tpl_path, cv2.IMREAD_GRAYSCALE)
        if tpl is None:
            return None, 0.0
        res = cv2.matchTemplate(shot, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        print(f"[DEBUG] {name}: max match = {max_val:.3f}")
        if max_val >= MATCH_THRESHOLD:
            h, w = tpl.shape
            coord = (max_loc[0] + w // 2, max_loc[1] + h // 2)
        else:
            coord = None
        return coord, max_val

    swt_coord, swt_score = match_score("siege_with_troops")
    es_coord, es_score = match_score("empty_siege")

    if swt_coord and swt_score >= es_score:
        siege_coord = swt_coord
    else:
        siege_coord = es_coord

    tabs = {
        "dragon": raw.get("dragon"),
        "e_drag": raw.get("e_drag"),
        "balloon": raw.get("balloon"),
        "siege_machine": siege_coord,
        "queen": raw.get("queen"),
        "bk": raw.get("bk"),
        "warden": raw.get("warden"),
        "prince": raw.get("prince"),
        "rc": raw.get("rc"),
        "rage": raw.get("rage"),
        "freeze": raw.get("freeze"),
        "azure_dragon": raw.get("azure_dragon"),
    }
    return tabs


# Deploy helpers
def deploy_troops(troop_key):
    tab = TABS.get(troop_key)
    if not tab:
        print("[SKIP] tab not found for", troop_key)
        return
    coords = DEPLOY_COORDS.get(troop_key, [])
    if not coords:
        print("[SKIP] no coords for", troop_key)
        return
    print(f"\n-> Deploying {troop_key} ({len(coords)} taps)")
    run_adb(["shell", "input", "tap", *map(str, tab)])
    time.sleep(0.5)
    for x, y in coords:
        run_adb(["shell", "input", "tap", str(x), str(y)])


def deploy_heroes():
    print("\n-> Deploying Heroes")
    for hero in DEPLOY_COORDS["heroes"]:
        tab = TABS.get(hero["name"].lower())
        if not tab:
            print("[SKIP] tab for", hero["name"])
            continue
        run_adb(["shell", "input", "tap", *map(str, tab)])
        run_adb(["shell", "input", "tap", *map(str, hero["coord"])])


def deploy_spells(spell_key):
    tab = TABS.get(spell_key)
    if not tab:
        print("[SKIP] tab not found for", spell_key)
        return
    coords = DEPLOY_COORDS.get(spell_key, [])
    print(f"\n-> Casting {spell_key} ({len(coords)} taps)")
    run_adb(["shell", "input", "tap", *map(str, tab)])
    delay = 1 if spell_key == "rage" else 2
    for x, y in coords:
        time.sleep(delay)
        run_adb(["shell", "input", "tap", str(x), str(y)])


def retap_heroes():
    print("\n-> Retapping hero abilities")
    for tag in ("warden", "queen", "bk", "prince", "rc"):
        if tab := TABS.get(tag):
            run_adb(["shell", "input", "tap", *map(str, tab)])


# Public API
def run_attack(cfg: dict | None = None):
    """Entry called from GUI. Chooses side and executes chosen strategy."""
    attack = (cfg or {}).get("attack", "Dragon_Attack")
    side = random.choice(["left", "right"])
    print(f"\n==== {attack} on {side.upper()} side ====")

    global DEPLOY_COORDS, TABS
    DEPLOY_COORDS = PATTERNS[side]
    TABS = update_tabs()

    if attack == "Dragon_Attack":
        _dragon_sequence()
    elif attack == "ElectroDragon_Attack":
        _edragon_sequence()
    else:
        print("[ERROR] Unknown attack:", attack)
        return
    retap_heroes()
    print("\n=== Attack script finished ===")


# Sequences
def _dragon_sequence():
    deploy_troops("dragon")
    deploy_troops("azure_dragon")

    # Event goblin drop
    shot = imread_unicode(SCREENSHOT_PATH, cv2.IMREAD_GRAYSCALE)
    goblin_tab = find_tab("event_goblin", shot)
    if goblin_tab:
        run_adb(["shell", "input", "tap", str(goblin_tab[0]), str(goblin_tab[1])])
        for x, y in DEPLOY_COORDS["dragon"][:10]:
            run_adb(["shell", "input", "tap", str(x), str(y)])

    deploy_troops("balloon")
    deploy_troops("siege_machine")
    deploy_heroes()
    deploy_spells("rage")
    print("Waiting before Freeze...")
    deploy_spells("freeze")


def _edragon_sequence():
    deploy_troops("e_drag")
    deploy_troops("azure_dragon")

    # Event goblin drop
    shot = imread_unicode(SCREENSHOT_PATH, cv2.IMREAD_GRAYSCALE)
    goblin_tab = find_tab("event_goblin", shot)
    if goblin_tab:
        run_adb(["shell", "input", "tap", str(goblin_tab[0]), str(goblin_tab[1])])
        for x, y in DEPLOY_COORDS["dragon"][:10]:
            run_adb(["shell", "input", "tap", str(x), str(y)])

    deploy_troops("balloon")
    deploy_troops("siege_machine")
    deploy_heroes()
    deploy_spells("rage")
    print("Waiting before Freeze...")
    deploy_spells("freeze")


if __name__ == "__main__":
    run_attack({"attack": "Dragon_Attack"})
