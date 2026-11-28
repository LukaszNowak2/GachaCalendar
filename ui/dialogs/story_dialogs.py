"""
Modal dialog windows for adding new story quests to a game's backlog.
"""

from tkinter import messagebox
import customtkinter as ctk
from config import DEMO_GAMES


class StoryDialogs:
    """Controller managing story quest creation dialogs."""

    def __init__(self, parent_app, db_manager, refresh_callback):
        self.app = parent_app
        self.db = db_manager
        self.refresh_cb = refresh_callback
        self.window = None

    def open_add_quest(self, default_game):
        """Opens the modal dialog to add a story quest with an estimated duration."""
        if self.window and self.window.winfo_exists():
            self.window.focus()
            return

        active_games = self.db.get_active_game_names() or DEMO_GAMES
        if default_game not in active_games:
            default_game = active_games[0]

        self.window = ctk.CTkToplevel(self.app)
        self.window.title("Add Story Quest")
        self.window.geometry("380x430")
        self.window.grab_set()

        ctk.CTkLabel(
            self.window,
            text="New Story Quest",
            font=ctk.CTkFont(family=self.app.font_family, size=18, weight="bold"),
        ).pack(pady=15)

        combo_game = ctk.CTkComboBox(self.window, values=active_games, width=320)
        combo_game.pack(pady=5)
        combo_game.set(default_game)

        entry_name = ctk.CTkEntry(self.window, placeholder_text="Quest Name / Act Title", width=320)
        entry_name.pack(pady=5)

        time_frame = ctk.CTkFrame(self.window, fg_color="transparent")
        time_frame.pack(pady=5)

        entry_h = ctk.CTkEntry(time_frame, placeholder_text="Hours (e.g. 2)", width=150)
        entry_h.pack(side="left", padx=5)

        entry_m = ctk.CTkEntry(time_frame, placeholder_text="Mins (e.g. 30)", width=150)
        entry_m.pack(side="left", padx=5)

        btn = ctk.CTkButton(
            self.window,
            text="Save Quest",
            fg_color="#2ECC71",
            hover_color="#27AE60",
            font=self.app.main_font_bold,
            command=lambda: self._save(combo_game.get(), entry_name.get(), entry_h.get(), entry_m.get()),
        )
        btn.pack(pady=20)

    def _save(self, game, name, h_str, m_str):
        """Validates quest name and duration inputs before saving to the database."""
        if not name.strip():
            messagebox.showerror("Error", "Quest name required!", parent=self.window)
            return
        try:
            hours = int(h_str.strip()) if h_str.strip() else 0
            minutes = int(m_str.strip()) if m_str.strip() else 0
            total_minutes = (hours * 60) + minutes
            if total_minutes <= 0:
                messagebox.showerror("Error", "Enter a valid duration!", parent=self.window)
                return
        except ValueError:
            messagebox.showerror("Error", "Hours and minutes must be whole numbers!", parent=self.window)
            return

        self.db.add_story_quest(game, name, total_minutes)
        self.window.destroy()
        self.refresh_cb()