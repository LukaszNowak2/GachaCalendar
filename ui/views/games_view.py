"""
Custom game management view.
Allows adding new gacha games with custom icons, toggling active visibility,
or permanently deleting a game and its associated records.
"""

import os
from tkinter import filedialog
import customtkinter as ctk


class GamesView(ctk.CTkFrame):
    """View for adding, toggling, and deleting tracked gacha games."""

    def __init__(self, parent, db_manager, reload_app_cb, ctk_icons):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self.reload_app_cb = reload_app_cb
        self.ctk_icons = ctk_icons

        self.font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        self.main_font_bold = ctk.CTkFont(family=self.font_family, size=14, weight="bold")
        self.selected_icon_path = ""

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="#1E1E1E", corner_radius=15)
        self.scroll.pack(fill="both", expand=True, padx=15, pady=15)

    def render_view(self):
        """Renders the 'Add New Game' form and the list of managed games."""
        for widget in self.scroll.winfo_children():
            widget.destroy()

        # Section 1: Add New Gacha Game
        add_card = ctk.CTkFrame(self.scroll, fg_color="#262626", corner_radius=12)
        add_card.pack(fill="x", padx=20, pady=(15, 25))

        ctk.CTkLabel(
            add_card,
            text="➕ Add New Gacha Game",
            font=ctk.CTkFont(family=self.font_family, size=16, weight="bold"),
            text_color="#5DADE2",
        ).pack(anchor="w", padx=20, pady=(15, 10))

        form_frame = ctk.CTkFrame(add_card, fg_color="transparent")
        form_frame.pack(fill="x", padx=20, pady=(0, 15))

        self.entry_name = ctk.CTkEntry(form_frame, placeholder_text="Game Name (e.g. Fate/Grand Order)", width=260)
        self.entry_name.pack(side="left", padx=(0, 15))

        self.btn_icon = ctk.CTkButton(
            form_frame,
            text="Select Icon Image 🖼️",
            fg_color="#34495E",
            hover_color="#2C3E50",
            font=self.main_font_bold,
            command=self.pick_icon,
        )
        self.btn_icon.pack(side="left", padx=(0, 15))

        self.lbl_icon_status = ctk.CTkLabel(
            form_frame,
            text="No image selected",
            font=ctk.CTkFont(family=self.font_family, size=11, slant="italic"),
            text_color="gray60",
        )
        self.lbl_icon_status.pack(side="left", padx=(0, 15))

        btn_save = ctk.CTkButton(
            form_frame,
            text="Add Game",
            fg_color="#27AE60",
            hover_color="#2ECC71",
            font=self.main_font_bold,
            width=120,
            command=self.save_game,
        )
        btn_save.pack(side="right")

        # Section 2: Managed Games List
        ctk.CTkLabel(
            self.scroll,
            text="🎮 Managed Games List",
            font=ctk.CTkFont(family=self.font_family, size=16, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(0, 10))

        games = self.db.get_all_games()
        if not games:
            ctk.CTkLabel(
                self.scroll,
                text="No games found.",
                font=ctk.CTkFont(family=self.font_family, size=13, slant="italic"),
                text_color="gray",
            ).pack(pady=30)
            return

        for game_name, icon_path, is_active, theme_color in games:
            card = ctk.CTkFrame(self.scroll, fg_color="#242424", corner_radius=10)
            card.pack(fill="x", padx=20, pady=5)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", padx=15, pady=10)

            if game_name in self.ctk_icons:
                ctk.CTkLabel(left, image=self.ctk_icons[game_name], text="").pack(side="left", padx=(0, 15))

            ctk.CTkLabel(
                left,
                text=game_name,
                font=self.main_font_bold,
                text_color="white" if is_active else "gray50",
            ).pack(side="left")

            right = ctk.CTkFrame(card, fg_color="transparent")
            right.pack(side="right", padx=20)

            # Permanent delete button
            btn_delete = ctk.CTkButton(
                right,
                text="🗑️",
                width=36,
                height=32,
                fg_color="#C0392B",
                hover_color="#E74C3C",
                command=lambda g=game_name: self.delete_game(g),
            )
            btn_delete.pack(side="right", padx=(15, 0))

            # Active / Disabled toggle switch
            switch_var = ctk.BooleanVar(value=(is_active == 1))
            sw = ctk.CTkSwitch(
                right,
                text="Active" if is_active else "Disabled",
                font=self.main_font_bold,
                variable=switch_var,
                command=lambda g=game_name, v=switch_var: self.toggle_game(g, v),
            )
            sw.pack(side="right")

    def pick_icon(self):
        """Opens a file dialog to choose a game icon image."""
        file_path = filedialog.askopenfilename(
            title="Select Game Icon",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp")],
        )
        if file_path:
            self.selected_icon_path = file_path
            filename = os.path.basename(file_path)
            self.lbl_icon_status.configure(text=filename, text_color="#2ECC71")

    def save_game(self):
        """Saves the new custom game and triggers a full UI reload."""
        name = self.entry_name.get()
        if self.db.add_custom_game(name, self.selected_icon_path):
            self.selected_icon_path = ""
            self.reload_app_cb()

    def toggle_game(self, game_name, var):
        """Toggles a game's active flag and refreshes sidebar/views."""
        self.db.toggle_game_active(game_name, var.get())
        self.reload_app_cb()

    def delete_game(self, game_name):
        """Permanently removes a game after confirmation and reloads the UI."""
        if self.db.delete_gacha_game(game_name):
            self.reload_app_cb()