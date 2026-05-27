# Simplicity Bot v4.0.0 - Clash of Clans Automation

An advanced open-source automation bot for Clash of Clans featuring intelligent attack strategies, resource collection, and multi-account management.

**Updated for TH18** | Based on [SimplicityBot](https://github.com/luizunc/SimplicityBot)

---

## Features

### Attack Strategies
- **Dragon Attack** - 13 dragons + balloons + siege + all heroes
- **Electro Dragon Attack** - 10 e-drags + balloons + siege + all heroes
- **Azure Dragon Support** - Event troop deployment
- **Smart Troop Deployment** - Coordinate-based placement (left/right random)
- **Hero Management** - Auto hero ability activation (Queen, King, Warden, Prince, RC)
- **Spell Casting** - Rage and freeze spell timing

### Automation
- **Auto-Farm** - Configurable gold/elixir/dark elixir thresholds
- **Auto-Collect Resources** - Tap gold, elixir, and dark elixir collectors
- **Auto-Donate Troops** - Detect and fulfill donation requests
- **Wall Upgrade** - Smart wall detection (levels 8-18)
- **Clan Games** - Automated challenge participation
- **Clan Capital** - Raid automation
- **Multi-Account** - Manage up to 5 accounts with stats tracking
- **Smart Reconnection** - Auto-handle connection lost, client errors

### Technical
- **Computer Vision** - OpenCV template matching
- **OCR** - EasyOCR for loot reading
- **ADB Integration** - Full Android Debug Bridge support
- **Emulator Support** - BlueStacks, MEmu, LDPlayer, Nox
- **PyQt5 GUI** - Modern graphical interface
- **Cross-platform** - Windows primary, Linux/macOS compatible
- **Full Python Source** - No compiled binaries required

---

## Requirements

- **Python 3.10+**
- **Android Emulator** (BlueStacks, MEmu, or LDPlayer)
- **ADB (Android Debug Bridge)**
- **Clash of Clans** installed on emulator

---

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/yashacutiee88-cell/emzdev.git
cd emzdev
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Setup emulator
1. Install an Android emulator (BlueStacks recommended - Pie 64-bit)
2. Enable ADB in emulator settings
3. Set resolution to **1600x900**
4. Install Clash of Clans

### 4. Run the bot
```bash
python main.py
```

---

## Usage

1. **Connect** - Select your emulator from the device list or enter the ADB address
2. **Configure Attack** - Choose Dragon or E-Drag strategy, set loot thresholds
3. **Enable Features** - Toggle auto-collect, wall upgrade, clan games, etc.
4. **Start** - Click START and let the bot farm for you

### Loot Thresholds
Set minimum gold, elixir, and dark elixir values. The bot will skip bases that don't meet your criteria.

### Multi-Account
Enable multi-account mode to cycle through up to 5 Supercell ID accounts. Set how many attacks per account before switching.

### Wall Upgrade
Select the wall level to upgrade from (8-18). The bot will find and upgrade walls when resources are available.

---

## Project Structure
```
emzdev/
├── main.py              # GUI application entry point
├── adb_config.py        # ADB device management
├── screenshot_utils.py  # Screenshot capture via ADB
├── unicode_utils.py     # Unicode-safe image reading
├── ocr_utils.py         # OCR for resource reading
├── game_state.py        # Game state detection & navigation
├── account_manager.py   # Multi-account management
├── auto_train.py        # Army training automation
├── collectors.py        # Resource collector automation
├── wall_upgrade.py      # Wall upgrade automation
├── clan_games.py        # Clan Games automation
├── clan_capital.py      # Clan Capital raid automation
├── donate.py            # Troop donation automation
├── attacks/
│   └── attacks.py       # Attack strategies (Dragon, E-Drag)
├── Templates/           # CV template images
├── walls/               # Wall level templates (8-18)
├── profiles/            # Account stats & settings
├── requirements.txt     # Python dependencies
└── README.md
```

---

## Emulator Setup

### BlueStacks
- Download Pie 64-bit version
- Settings > Advanced > Enable ADB
- Default ADB: `127.0.0.1:5555`

### MEmu
- Default ADB: `127.0.0.1:21503`
- Set resolution: 1600x900

### LDPlayer
- Settings > Other > Enable ADB
- Default ADB: `127.0.0.1:5555`

---

## Disclaimer

This bot is for **educational and research purposes only**. Using automation tools on Clash of Clans may violate Supercell's Terms of Service and could result in account suspension. Use at your own risk.

---

## License

MIT License - See [LICENSE](LICENSE) for details.

## Credits

- Based on [SimplicityBot](https://github.com/luizunc/SimplicityBot) by luizunc
- Inspired by [MyBotRun](https://github.com/MyBotRun/MyBot)
