"""
Global configuration constants for the Gacha Event Tracker application.
Defines database paths, window properties, default games, icon mappings, and theme colors.
"""

# Database & Window Settings
DB_NAME = "gacha_events.db"
APP_TITLE = "Gacha Event Tracker v1.0"
APP_GEOMETRY = "1150x700"

# Default Gacha Games seeded on first launch
DEMO_GAMES = [
    "Genshin Impact",
    "Honkai: Star Rail",
    "Zenless Zone Zero",
    "Wuthering Waves",
    "NIKKE",
    "NTE",
]

# Default asset paths for game icons
ICON_MAPPING = {
    "Genshin Impact": "assets/genshin.webp",
    "Honkai: Star Rail": "assets/honkai.png",
    "Zenless Zone Zero": "assets/zzz.webp",
    "Wuthering Waves": "assets/wuwa.png",
    "NIKKE": "assets/nikke.jpg",
    "NTE": "assets/nte.webp",
}

# Accent colors used for timeline nodes and UI highlights
GAME_THEME_COLORS = {
    "Genshin Impact": "#E5D2A0",
    "Honkai: Star Rail": "#9B59B6",
    "Zenless Zone Zero": "#E6FF00",
    "Wuthering Waves": "#7F8C8D",
    "NIKKE": "#D35400",
    "NTE": "#1ABC9C",
}