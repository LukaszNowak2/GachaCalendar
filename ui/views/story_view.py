"""
Story quests backlog view.
Allows tracking main story chapters and character quests per game along with
estimated completion times.
"""

import os
import customtkinter as ctk
from config import DEMO_GAMES


class StoryView(ctk.CTkFrame):
    """View for managing per-game story quest backlogs and estimated durations."""

    def __init__(self, parent, db_manager, open_add_quest_fn):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self.open_add_quest_fn = open_add_quest_fn
        self.selected_game = DEMO_GAMES[0]

        self.font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        self.main_font_bold = ctk.CTkFont(family=self.font_family, size=14, weight="bold")
        self.main_font_normal = ctk.CTkFont(family=self.font_family, size=12)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="#1E1E1E", corner_radius=15)
        self.scroll.pack(fill="both", expand=True, padx=15, pady=15)

    def render_view(self):
        """Renders the game selector bar, remaining time banner, and story quest cards."""
        for widget in self.scroll.winfo_children():
            widget.destroy()

        active_games = self.db.get_active_game_names()
        if not active_games:
            ctk.CTkLabel(
                self.scroll,
                text="No active games available. Enable a game in Manage Games.",
                font=ctk.CTkFont(family=self.font_family, size=14, slant="italic"),
                text_color="gray50",
            ).pack(pady=60)
            return

        if self.selected_game not in active_games:
            self.selected_game = active_games[0]

        top_bar = ctk.CTkFrame(self.scroll, fg_color="transparent")
        top_bar.pack(fill="x", padx=20, pady=(10, 15))

        game_selector = ctk.CTkSegmentedButton(
            top_bar,
            values=active_games,
            font=self.main_font_bold,
            command=self.change_game,
        )
        game_selector.set(self.selected_game)
        game_selector.pack(side="left", fill="x", expand=True, padx=(0, 15))

        btn_add = ctk.CTkButton(
            top_bar,
            text="Add Story Quest (+)",
            font=self.main_font_bold,
            fg_color="#27AE60",
            hover_color="#2ECC71",
            width=160,
            height=35,
            command=self.open_add_quest_fn,
        )
        btn_add.pack(side="right")

        rem_min = self.db.get_remaining_story_minutes(self.selected_game)
        formatted_time = self.db.format_minutes(rem_min)

        banner = ctk.CTkFrame(self.scroll, fg_color="#2C3E50", corner_radius=10)
        banner.pack(fill="x", padx=20, pady=(0, 15))

        ctk.CTkLabel(
            banner,
            text=f"📖 Remaining Story Backlog for {self.selected_game}: {formatted_time}",
            font=ctk.CTkFont(family=self.font_family, size=18, weight="bold"),
            text_color="#F39C12",
        ).pack(pady=15)

        quests = self.db.get_story_quests(self.selected_game)
        if not quests:
            ctk.CTkLabel(
                self.scroll,
                text="No story quests added for this game yet!",
                font=ctk.CTkFont(family=self.font_family, size=14, slant="italic"),
                text_color="gray50",
            ).pack(pady=50)
            return

        for q_id, q_name, q_min, q_status in quests:
            card = ctk.CTkFrame(self.scroll, fg_color="#242424", corner_radius=8)
            card.pack(fill="x", padx=20, pady=5)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", padx=15, pady=12)

            q_time_str = self.db.format_minutes(q_min)
            status_color = "#2ECC71" if q_status == "Done" else "#E74C3C"

            ctk.CTkLabel(left, text=q_name, font=self.main_font_bold, text_color="white").pack(anchor="w")
            ctk.CTkLabel(
                left,
                text=f"Est. Time: {q_time_str} • Status: {q_status}",
                font=self.main_font_normal,
                text_color=status_color,
            ).pack(anchor="w", pady=(2, 0))

            right = ctk.CTkFrame(card, fg_color="transparent")
            right.pack(side="right", padx=15)

            var = ctk.BooleanVar(value=(q_status == "Done"))
            cb = ctk.CTkCheckBox(
                right,
                text="Completed",
                font=self.main_font_bold,
                variable=var,
                command=lambda id_=q_id, v=var: self.toggle_quest(id_, v),
            )
            cb.pack(side="left", padx=10)

            btn_del = ctk.CTkButton(
                right,
                text="🗑️",
                width=35,
                height=30,
                fg_color="#C0392B",
                hover_color="#E74C3C",
                command=lambda id_=q_id: self.delete_quest(id_),
            )
            btn_del.pack(side="left", padx=5)

    def change_game(self, new_game):
        """Switches the active game tab and refreshes the quest list."""
        self.selected_game = new_game
        self.render_view()

    def toggle_quest(self, q_id, var):
        """Updates a story quest's completion status in the database."""
        new_status = "Done" if var.get() else "To Do"
        self.db.update_story_quest_status(q_id, new_status)
        self.render_view()

    def delete_quest(self, q_id):
        """Deletes a story quest and re-renders the view."""
        self.db.delete_story_quest(q_id)
        self.render_view()