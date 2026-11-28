"""
System tray integration and desktop notification helpers using pystray and plyer.
"""

import os
import threading
import pystray
from PIL import Image
from plyer import notification


def setup_tray(app_instance):
    """Initializes and starts the background system tray icon in a daemon thread."""
    tray_img = None

    # Candidate icon locations in order of preference
    icon_paths = [
        "assets/app_icon.ico",
        "app_icon.ico",
        "assets/genshin.webp",
        "genshin.webp",
    ]

    for path in icon_paths:
        if os.path.exists(path):
            try:
                tray_img = Image.open(path)
                break
            except Exception:
                pass

    # Fallback green icon if no image file could be loaded
    if tray_img is None:
        tray_img = Image.new("RGBA", (32, 32), (46, 204, 113, 255))

    menu = pystray.Menu(
        pystray.MenuItem("Open Tracker 🔓", lambda: app_instance.show_from_tray()),
        pystray.MenuItem("Exit Completely ❌", lambda: app_instance.exit_from_tray()),
    )

    app_instance.tray_icon = pystray.Icon("gacha_tracker", tray_img, "Gacha Event Tracker", menu)
    threading.Thread(target=app_instance.tray_icon.run, daemon=True).start()


def minimize_to_tray(app_instance):
    """Hides the main window and displays a desktop notification."""
    app_instance.withdraw()
    try:
        notification.notify(
            title="Gacha Tracker 🔒",
            message="App is running in the background!",
            app_name="Gacha Tracker",
            timeout=3,
        )
    except Exception:
        pass