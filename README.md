# Gacha Event Tracker

A modern, dark-themed desktop application built with **Python** and **CustomTkinter** to track limited-time events, daily check-in streaks, and story quest backlogs across multiple gacha games.

---

## ✨ Features

* **Interactive Live Timeline**
  * Visualizes upcoming event deadlines across **7-day**, **30-day**, and **60-day** timeframes.
  * Groups events expiring on the same day into interactive nodes with game icons and priority indicators.
  * **3-Day Deadline Alert Banner:** Automatically highlights incomplete events ending within 3 days at the top of the timeline.
  * **Smart Game Pre-Selection:** Clicking **Add Event (+)** while viewing a specific game's timeline or story tab automatically selects that game.
* **Daily Check-ins & Streak Tracker**
  * Track daily tasks across all active games with an automatic daily reset at midnight.
  * Maintains a consecutive full-clear streak counter.
* **Story Quest Backlog Estimator**
  * Log main story chapters or character quests per game with estimated completion times (`Xh Ym`).
  * Automatically calculates total remaining backlog hours per game.
* **Custom Game Management**
  * Comes pre-configured with *Genshin Impact*, *Honkai: Star Rail*, *Zenless Zone Zero*, *Wuthering Waves*, *NIKKE*, and *NTE*.
  * Add custom games with automatic circular icon cropping, toggle games on/off without losing data, or permanently delete entries.
* **Account Audit & JSON Backup**
  * Tracks total completed events, missed/expired events, and current daily streak.
  * Export and import full database snapshots in `.json` format.
* **System Tray Integration**
  * Minimizes cleanly to the Windows/desktop system tray with background notification support.

---

## 📁 Project Structure

```text
GachaCalendar/
├── assets/                  # Game icons and application .ico file
├── ui/
│   ├── dialogs/
│   │   ├── event_dialogs.py # Add, inspect, edit, and delete event modals
│   │   └── story_dialogs.py # Add story quest modal
│   ├── views/
│   │   ├── dailies_view.py  # Daily checklist and streak tracker
│   │   ├── games_view.py    # Custom game manager
│   │   ├── history_view.py  # Expired events archive
│   │   ├── stats_view.py    # Statistics summary and JSON backup controls
│   │   ├── story_view.py    # Story backlog tracker
│   │   └── timeline_view.py # Interactive canvas timeline & 3-day alerts
│   └── main_window.py       # Root window, sidebar navigation, and clock
├── utils/
│   ├── image_loader.py      # Circular avatar image processor (Pillow)
│   └── system_tray.py       # Background tray icon and notifications
├── config.py                # Application constants and default game mappings
├── database.py              # SQLite database manager and CRUD operations
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
└── .gitignore               # Ignored build artifacts, venv, and local DB files
```

---

## 🚀 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/GachaCalendar.git
   cd GachaCalendar
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .\.venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python main.py
   ```
   *(The SQLite database `gacha_events.db` will be generated automatically on first launch.)*

---

## 📦 Building a Standalone Executable (Windows)

To package the application into a single `.exe` file using **PyInstaller**:

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --icon="assets/app_icon.ico" --add-data "assets;assets" main.py
```

The compiled executable will be located in the `dist/` directory.

---

## 📄 License

This project is open-source and available under the [MIT License](LICENSE).