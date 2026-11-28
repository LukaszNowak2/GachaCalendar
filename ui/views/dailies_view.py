"""
Daily quests checklist and streak tracker view.
Allows checking off daily tasks per active game and updates the consecutive clear streak.
"""

import os
import customtkinter as ctk


class DailiesView(ctk.CTkFrame):
    """View for daily check-ins across all active gacha games."""

    def __init__(self, parent, db_manager, ctk_icons):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self.ctk_icons = ctk_icons

        self.font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        self.main_font_bold = ctk.CTkFont(family=self.font_family, size=14, weight="bold")

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="#1E1E1E", corner_radius=15)
        self.scroll.pack(fill="both", expand=True, padx=15, pady=15)

    def render_view(self):
        """Validates daily reset state and renders the streak banner and game checkboxes."""
        self.db.check_and_reset_daily_streak()
        for widget in self.scroll.winfo_children():
            widget.destroy()

        current_streak = self.db.get_current_streak()
        rows = self.db.get_dailies()

        self.lbl_streak = ctk.CTkLabel(
            self.scroll,
            text=f"🔥 Current Daily Streak: {current_streak} Days",
            font=ctk.CTkFont(family=self.font_family, size=22, weight="bold"),
            text_color="#E67E22",
        )
        self.lbl_streak.pack(pady=25)

        for game_name, checked, last_date in rows:
            card = ctk.CTkFrame(self.scroll, fg_color="#242424", corner_radius=10)
            card.pack(fill="x", padx=50, pady=6)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", padx=15, pady=12)

            if game_name in self.ctk_icons:
                ctk.CTkLabel(left, image=self.ctk_icons[game_name], text="").pack(side="left", padx=(0, 15))

            ctk.CTkLabel(left, text=game_name, font=self.main_font_bold, text_color="white").pack(side="left")

            var = ctk.BooleanVar(value=(checked == 1))
            cb = ctk.CTkCheckBox(
                card,
                text="Done today",
                font=self.main_font_bold,
                variable=var,
                checkbox_width=22,
                checkbox_height=22,
                corner_radius=6,
                command=lambda g=game_name, v=var: self.toggle_daily(g, v),
            )
            cb.pack(side="right", padx=25, pady=12)

    def toggle_daily(self, game_name, var):
        """Toggles daily completion for a game and updates the displayed streak counter."""
        streak = self.db.toggle_daily_game(game_name, var.get())
        self.lbl_streak.configure(text=f"🔥 Current Daily Streak: {streak} Days")