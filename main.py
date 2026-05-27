"""Simplicity Bot v4.0.0 - Clash of Clans Automation Bot.

Main entry point with PyQt5 GUI. Supports:
- Dragon & Electro Dragon attacks
- Auto-farm with configurable loot thresholds
- Multi-account management (up to 5 accounts)
- Wall upgrade automation
- Clan Games participation
- Clan Capital raids
- Resource collector automation
- Smart reconnection
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

# Global host variable used by attack modules
host: str = ""

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QComboBox, QSpinBox, QCheckBox,
    QTextEdit, QGroupBox, QGridLayout, QLineEdit, QProgressBar,
    QMessageBox, QStatusBar, QFrame, QSplitter,
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt5.QtGui import QFont, QIcon, QPixmap, QColor, QPalette

from adb_config import list_devices, connect_device, DEFAULT_HOST
from account_manager import (
    get_account_count, set_account_count, load_stats, save_stats,
    update_stats, reset_stats, switch_account, MAX_ACCOUNTS,
)


class LogSignal(QObject):
    """Thread-safe log signal."""
    message = pyqtSignal(str)


log_signal = LogSignal()


def log(msg: str):
    """Thread-safe logging."""
    log_signal.message.emit(msg)
    print(msg)


class BotWorker:
    """Background worker for bot operations."""

    def __init__(self, gui: "SimplicityGUI"):
        self.gui = gui
        self.running = False
        self.paused = False
        self.thread: threading.Thread | None = None
        self.attack_count = 0

    def start(self):
        if self.running:
            return
        self.running = True
        self.paused = False
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        log("[BOT] Started")

    def stop(self):
        self.running = False
        self.paused = False
        log("[BOT] Stopping...")

    def pause(self):
        self.paused = not self.paused
        state = "Paused" if self.paused else "Resumed"
        log(f"[BOT] {state}")

    def _loop(self):
        from game_state import (
            detect_state, handle_connection_lost, handle_another_device,
            handle_client_error, close_popups, zoom_out,
            tap_attack_button, search_for_base, return_home,
        )
        from collectors import collect_resources
        from auto_train import check_army_ready, train_army
        from attacks.attacks import run_attack
        from ocr_utils import read_loot
        from wall_upgrade import upgrade_walls
        from clan_games import is_clan_games_active, validate_clan_games
        from clan_capital import is_capital_available, start_capital_raid, deploy_capital_troops
        from donate import check_donation_request, donate_troops

        global host
        host = self.gui.current_host

        while self.running:
            if self.paused:
                time.sleep(1)
                continue

            try:
                state = detect_state(host)
                log(f"[STATE] {state}")

                if state == "connection_lost":
                    handle_connection_lost(host)
                    time.sleep(5)
                    continue

                if state == "another_device":
                    handle_another_device(host)
                    time.sleep(5)
                    continue

                if state == "client_error":
                    handle_client_error(host)
                    time.sleep(5)
                    continue

                if state == "loading":
                    log("[BOT] Game loading, waiting...")
                    time.sleep(10)
                    continue

                if state == "battle_end":
                    log("[BOT] Battle ended, returning home")
                    return_home(host)
                    time.sleep(3)
                    continue

                if state == "in_battle":
                    log("[BOT] In battle, waiting for end...")
                    time.sleep(5)
                    continue

                # Home screen actions
                if state == "home":
                    close_popups(host)
                    time.sleep(0.5)

                    # Collect resources
                    if self.gui.collect_resources_enabled:
                        log("[BOT] Collecting resources...")
                        collected = collect_resources(host)
                        if collected > 0:
                            log(f"[BOT] Collected from {collected} collectors")

                    # Donate troops
                    if self.gui.donate_enabled:
                        if check_donation_request(host):
                            donate_troops(host)

                    # Clan Games
                    if self.gui.clan_games_enabled:
                        if is_clan_games_active(host):
                            validate_clan_games(host)

                    # Clan Capital
                    if self.gui.clan_capital_enabled:
                        if is_capital_available(host):
                            log("[BOT] Starting Clan Capital raid...")
                            if start_capital_raid(host):
                                deploy_capital_troops(host)

                    # Wall upgrade
                    if self.gui.wall_upgrade_enabled:
                        from_level = self.gui.wall_from_level
                        log(f"[BOT] Checking wall upgrades (level {from_level})...")
                        upgraded = upgrade_walls(host, from_level, max_upgrades=2)
                        if upgraded > 0:
                            log(f"[BOT] Upgraded {upgraded} walls")

                    # Check army ready
                    zoom_out(host)
                    time.sleep(0.5)

                    # Start attack
                    log("[BOT] Starting attack search...")
                    if not tap_attack_button(host):
                        log("[BOT] Could not find attack button")
                        time.sleep(5)
                        continue

                    time.sleep(1)
                    search_for_base(host)
                    time.sleep(3)

                if state in ("home", "attack_search"):
                    # Check loot thresholds
                    from screenshot_utils import take_screenshot as ts
                    from unicode_utils import imread_unicode as ir
                    import cv2

                    ss_path = os.path.join(BASE_DIR, "loot_check.png")
                    ts(host, ss_path)
                    ss = ir(ss_path, cv2.IMREAD_COLOR)

                    if ss is not None:
                        loot = read_loot(ss, attack_search=True)
                        gold = loot.get("gold", 0)
                        elixir = loot.get("elixir", 0)
                        de = loot.get("dark_elixir", 0)

                        min_gold = self.gui.min_gold
                        min_elixir = self.gui.min_elixir
                        min_de = self.gui.min_de

                        if gold >= min_gold and elixir >= min_elixir and de >= min_de:
                            log(f"[BOT] Good loot found! G:{gold} E:{elixir} DE:{de}")
                            attack_cfg = {"attack": self.gui.attack_type}
                            run_attack(attack_cfg)
                            self.attack_count += 1
                            log(f"[BOT] Attack #{self.attack_count} complete")

                            # Update stats
                            update_stats(
                                self.gui.current_account,
                                gold=gold, elixir=elixir, de=de, stars=2,
                            )
                            time.sleep(5)
                        else:
                            log(f"[BOT] Skipping base (G:{gold} E:{elixir} DE:{de})")
                            # Search next
                            from game_state import search_for_base as sfb
                            sfb(host)
                            time.sleep(2)
                    else:
                        time.sleep(2)

                # Multi-account switching
                if self.gui.multi_account_enabled:
                    account_count = get_account_count()
                    if account_count > 1 and self.attack_count > 0 and self.attack_count % self.gui.attacks_per_account == 0:
                        next_account = (self.gui.current_account % account_count) + 1
                        log(f"[BOT] Switching to account {next_account}")
                        switch_account(host, next_account)
                        self.gui.current_account = next_account
                        time.sleep(5)

            except Exception as e:
                log(f"[ERROR] {e}")
                time.sleep(5)

            time.sleep(1)

        log("[BOT] Stopped")


class SimplicityGUI(QMainWindow):
    """Main GUI window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Simplicity Bot v4.0.0 - Clash of Clans")
        self.setMinimumSize(900, 700)

        # Bot configuration
        self.current_host = DEFAULT_HOST
        self.current_account = 1
        self.attack_type = "Dragon_Attack"
        self.min_gold = 200000
        self.min_elixir = 200000
        self.min_de = 1000
        self.collect_resources_enabled = True
        self.donate_enabled = False
        self.clan_games_enabled = True
        self.clan_capital_enabled = True
        self.wall_upgrade_enabled = False
        self.wall_from_level = 14
        self.multi_account_enabled = False
        self.attacks_per_account = 10

        # Worker
        self.worker = BotWorker(self)

        # Load saved config
        self._load_config()

        self._setup_ui()
        self._connect_signals()

        # Set icon
        icon_path = os.path.join(BASE_DIR, "Templates", "app_icon.ico")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.statusBar().showMessage("Ready - Connect to your emulator to begin")

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Header
        header = QHBoxLayout()
        title = QLabel("Simplicity Bot v4.0.0")
        title.setFont(QFont("Arial", 18, QFont.Bold))
        header.addWidget(title)
        header.addStretch()

        # Connection controls
        conn_group = QGroupBox("Device Connection")
        conn_layout = QHBoxLayout(conn_group)

        self.device_combo = QComboBox()
        self.device_combo.setEditable(True)
        self.device_combo.setMinimumWidth(200)
        self.device_combo.setCurrentText(self.current_host)
        conn_layout.addWidget(QLabel("Device:"))
        conn_layout.addWidget(self.device_combo)

        self.refresh_btn = QPushButton("Refresh")
        conn_layout.addWidget(self.refresh_btn)

        self.connect_btn = QPushButton("Connect")
        conn_layout.addWidget(self.connect_btn)

        header.addWidget(conn_group)
        layout.addLayout(header)

        # Tabs
        tabs = QTabWidget()

        # Attack Tab
        attack_tab = QWidget()
        attack_layout = QVBoxLayout(attack_tab)

        # Attack type selection
        type_group = QGroupBox("Attack Strategy")
        type_layout = QHBoxLayout(type_group)
        self.attack_combo = QComboBox()
        self.attack_combo.addItems(["Dragon_Attack", "ElectroDragon_Attack"])
        self.attack_combo.setCurrentText(self.attack_type)
        type_layout.addWidget(QLabel("Strategy:"))
        type_layout.addWidget(self.attack_combo)
        attack_layout.addWidget(type_group)

        # Loot thresholds
        loot_group = QGroupBox("Minimum Loot Thresholds")
        loot_layout = QGridLayout(loot_group)

        loot_layout.addWidget(QLabel("Gold:"), 0, 0)
        self.gold_spin = QSpinBox()
        self.gold_spin.setRange(0, 10_000_000)
        self.gold_spin.setSingleStep(50000)
        self.gold_spin.setValue(self.min_gold)
        loot_layout.addWidget(self.gold_spin, 0, 1)

        loot_layout.addWidget(QLabel("Elixir:"), 0, 2)
        self.elixir_spin = QSpinBox()
        self.elixir_spin.setRange(0, 10_000_000)
        self.elixir_spin.setSingleStep(50000)
        self.elixir_spin.setValue(self.min_elixir)
        loot_layout.addWidget(self.elixir_spin, 0, 3)

        loot_layout.addWidget(QLabel("Dark Elixir:"), 1, 0)
        self.de_spin = QSpinBox()
        self.de_spin.setRange(0, 500_000)
        self.de_spin.setSingleStep(500)
        self.de_spin.setValue(self.min_de)
        loot_layout.addWidget(self.de_spin, 1, 1)

        attack_layout.addWidget(loot_group)
        attack_layout.addStretch()
        tabs.addTab(attack_tab, "Attack")

        # Automation Tab
        auto_tab = QWidget()
        auto_layout = QVBoxLayout(auto_tab)

        self.collect_check = QCheckBox("Auto-Collect Resources")
        self.collect_check.setChecked(self.collect_resources_enabled)
        auto_layout.addWidget(self.collect_check)

        self.donate_check = QCheckBox("Auto-Donate Troops")
        self.donate_check.setChecked(self.donate_enabled)
        auto_layout.addWidget(self.donate_check)

        self.clan_games_check = QCheckBox("Clan Games Participation")
        self.clan_games_check.setChecked(self.clan_games_enabled)
        auto_layout.addWidget(self.clan_games_check)

        self.clan_capital_check = QCheckBox("Clan Capital Raids")
        self.clan_capital_check.setChecked(self.clan_capital_enabled)
        auto_layout.addWidget(self.clan_capital_check)

        # Wall upgrade
        wall_group = QGroupBox("Wall Upgrade")
        wall_layout = QHBoxLayout(wall_group)
        self.wall_check = QCheckBox("Enable Wall Upgrade")
        self.wall_check.setChecked(self.wall_upgrade_enabled)
        wall_layout.addWidget(self.wall_check)
        wall_layout.addWidget(QLabel("From Level:"))
        self.wall_level_spin = QSpinBox()
        self.wall_level_spin.setRange(8, 18)
        self.wall_level_spin.setValue(self.wall_from_level)
        wall_layout.addWidget(self.wall_level_spin)
        auto_layout.addWidget(wall_group)

        auto_layout.addStretch()
        tabs.addTab(auto_tab, "Automation")

        # Accounts Tab
        account_tab = QWidget()
        account_layout = QVBoxLayout(account_tab)

        self.multi_check = QCheckBox("Enable Multi-Account")
        self.multi_check.setChecked(self.multi_account_enabled)
        account_layout.addWidget(self.multi_check)

        acc_group = QGroupBox("Account Settings")
        acc_layout = QGridLayout(acc_group)
        acc_layout.addWidget(QLabel("Number of Accounts:"), 0, 0)
        self.account_count_spin = QSpinBox()
        self.account_count_spin.setRange(1, MAX_ACCOUNTS)
        self.account_count_spin.setValue(get_account_count())
        acc_layout.addWidget(self.account_count_spin, 0, 1)

        acc_layout.addWidget(QLabel("Attacks per Account:"), 1, 0)
        self.attacks_spin = QSpinBox()
        self.attacks_spin.setRange(1, 100)
        self.attacks_spin.setValue(self.attacks_per_account)
        acc_layout.addWidget(self.attacks_spin, 1, 1)

        account_layout.addWidget(acc_group)

        # Stats display
        stats_group = QGroupBox("Account Statistics")
        stats_layout = QVBoxLayout(stats_group)
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        self.stats_text.setMaximumHeight(200)
        stats_layout.addWidget(self.stats_text)

        refresh_stats_btn = QPushButton("Refresh Stats")
        refresh_stats_btn.clicked.connect(self._refresh_stats)
        stats_layout.addWidget(refresh_stats_btn)

        account_layout.addWidget(stats_group)
        account_layout.addStretch()
        tabs.addTab(account_tab, "Accounts")

        layout.addWidget(tabs)

        # Control buttons
        controls = QHBoxLayout()
        self.start_btn = QPushButton("START")
        self.start_btn.setFont(QFont("Arial", 14, QFont.Bold))
        self.start_btn.setMinimumHeight(50)
        self.start_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        controls.addWidget(self.start_btn)

        self.pause_btn = QPushButton("PAUSE")
        self.pause_btn.setFont(QFont("Arial", 14, QFont.Bold))
        self.pause_btn.setMinimumHeight(50)
        self.pause_btn.setStyleSheet("background-color: #FF9800; color: white;")
        self.pause_btn.setEnabled(False)
        controls.addWidget(self.pause_btn)

        self.stop_btn = QPushButton("STOP")
        self.stop_btn.setFont(QFont("Arial", 14, QFont.Bold))
        self.stop_btn.setMinimumHeight(50)
        self.stop_btn.setStyleSheet("background-color: #f44336; color: white;")
        self.stop_btn.setEnabled(False)
        controls.addWidget(self.stop_btn)

        layout.addLayout(controls)

        # Log area
        log_group = QGroupBox("Bot Log")
        log_layout = QVBoxLayout(log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)
        self.log_text.setFont(QFont("Consolas", 9))
        log_layout.addWidget(self.log_text)
        layout.addWidget(log_group)

    def _connect_signals(self):
        self.refresh_btn.clicked.connect(self._refresh_devices)
        self.connect_btn.clicked.connect(self._connect_device)
        self.start_btn.clicked.connect(self._start_bot)
        self.pause_btn.clicked.connect(self._pause_bot)
        self.stop_btn.clicked.connect(self._stop_bot)
        self.attack_combo.currentTextChanged.connect(self._update_attack_type)
        self.gold_spin.valueChanged.connect(lambda v: setattr(self, "min_gold", v))
        self.elixir_spin.valueChanged.connect(lambda v: setattr(self, "min_elixir", v))
        self.de_spin.valueChanged.connect(lambda v: setattr(self, "min_de", v))
        self.collect_check.toggled.connect(lambda v: setattr(self, "collect_resources_enabled", v))
        self.donate_check.toggled.connect(lambda v: setattr(self, "donate_enabled", v))
        self.clan_games_check.toggled.connect(lambda v: setattr(self, "clan_games_enabled", v))
        self.clan_capital_check.toggled.connect(lambda v: setattr(self, "clan_capital_enabled", v))
        self.wall_check.toggled.connect(lambda v: setattr(self, "wall_upgrade_enabled", v))
        self.wall_level_spin.valueChanged.connect(lambda v: setattr(self, "wall_from_level", v))
        self.multi_check.toggled.connect(lambda v: setattr(self, "multi_account_enabled", v))
        self.attacks_spin.valueChanged.connect(lambda v: setattr(self, "attacks_per_account", v))
        self.account_count_spin.valueChanged.connect(set_account_count)

        log_signal.message.connect(self._append_log)

    def _append_log(self, msg: str):
        self.log_text.append(msg)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

    def _refresh_devices(self):
        self.device_combo.clear()
        devices = list_devices()
        if devices:
            self.device_combo.addItems(devices)
            log(f"[DEVICE] Found {len(devices)} device(s)")
        else:
            self.device_combo.addItem(DEFAULT_HOST)
            log("[DEVICE] No devices found, using default")

    def _connect_device(self):
        target = self.device_combo.currentText().strip()
        if not target:
            target = DEFAULT_HOST
        log(f"[DEVICE] Connecting to {target}...")
        if connect_device(target):
            self.current_host = target
            global host
            host = target
            self.statusBar().showMessage(f"Connected to {target}")
            log(f"[DEVICE] Connected to {target}")
        else:
            log(f"[DEVICE] Failed to connect to {target}")

    def _update_attack_type(self, text: str):
        self.attack_type = text

    def _start_bot(self):
        if not self.current_host:
            QMessageBox.warning(self, "Warning", "Please connect to a device first!")
            return
        self.worker.start()
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)
        self.statusBar().showMessage("Bot running...")

    def _pause_bot(self):
        self.worker.pause()
        if self.worker.paused:
            self.pause_btn.setText("RESUME")
            self.statusBar().showMessage("Bot paused")
        else:
            self.pause_btn.setText("PAUSE")
            self.statusBar().showMessage("Bot running...")

    def _stop_bot(self):
        self.worker.stop()
        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("PAUSE")
        self.stop_btn.setEnabled(False)
        self.statusBar().showMessage("Bot stopped")
        self._save_config()

    def _refresh_stats(self):
        self.stats_text.clear()
        for i in range(1, get_account_count() + 1):
            stats = load_stats(i)
            self.stats_text.append(f"--- Account {i} ---")
            self.stats_text.append(f"  Gold: {stats['gold']:,}")
            self.stats_text.append(f"  Elixir: {stats['elixir']:,}")
            self.stats_text.append(f"  Dark Elixir: {stats['de']:,}")
            self.stats_text.append(f"  Attacks: {stats['attacks']}")
            stars = stats.get("stars", {})
            self.stats_text.append(
                f"  Stars: 0={stars.get('0', 0)} 1={stars.get('1', 0)} "
                f"2={stars.get('2', 0)} 3={stars.get('3', 0)}"
            )
            self.stats_text.append("")

    def _save_config(self):
        config = {
            "host": self.current_host,
            "attack_type": self.attack_type,
            "min_gold": self.min_gold,
            "min_elixir": self.min_elixir,
            "min_de": self.min_de,
            "collect_resources": self.collect_resources_enabled,
            "donate": self.donate_enabled,
            "clan_games": self.clan_games_enabled,
            "clan_capital": self.clan_capital_enabled,
            "wall_upgrade": self.wall_upgrade_enabled,
            "wall_from_level": self.wall_from_level,
            "multi_account": self.multi_account_enabled,
            "attacks_per_account": self.attacks_per_account,
        }
        config_path = os.path.join(BASE_DIR, "config.json")
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)

    def _load_config(self):
        config_path = os.path.join(BASE_DIR, "config.json")
        if not os.path.isfile(config_path):
            return
        try:
            with open(config_path) as f:
                config = json.load(f)
            self.current_host = config.get("host", DEFAULT_HOST)
            self.attack_type = config.get("attack_type", "Dragon_Attack")
            self.min_gold = config.get("min_gold", 200000)
            self.min_elixir = config.get("min_elixir", 200000)
            self.min_de = config.get("min_de", 1000)
            self.collect_resources_enabled = config.get("collect_resources", True)
            self.donate_enabled = config.get("donate", False)
            self.clan_games_enabled = config.get("clan_games", True)
            self.clan_capital_enabled = config.get("clan_capital", True)
            self.wall_upgrade_enabled = config.get("wall_upgrade", False)
            self.wall_from_level = config.get("wall_from_level", 14)
            self.multi_account_enabled = config.get("multi_account", False)
            self.attacks_per_account = config.get("attacks_per_account", 10)
        except (json.JSONDecodeError, KeyError):
            pass

    def closeEvent(self, event):
        self.worker.stop()
        self._save_config()
        event.accept()


def main_entry():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = SimplicityGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main_entry()
