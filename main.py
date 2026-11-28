"""
Application entry point for Gacha Event Tracker.
Configures the UI theme, initializes the SQLite database manager, and launches the main window.
"""

import customtkinter as ctk
from database import DatabaseManager
from ui.main_window import MainWindow

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    db = DatabaseManager()
    app = MainWindow(db_manager=db)
    app.mainloop()