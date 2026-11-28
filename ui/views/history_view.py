"""
Archived event history view.
Lists expired events for active games and allows bulk clearing of past records.
"""

import os
import customtkinter as ctk


class HistoryView(ctk.CTkFrame):
    """View displaying past/expired events with bulk deletion support."""

    def __init__(self, parent, db_manager, open_details_fn):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self.open_details_fn = open_details_fn

        self.font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        self.main_font_bold = ctk.CTkFont(family=self.font_family, size=14, weight="bold")

        btn_clear = ctk.CTkButton(
            self,
            text="Clear All Ended Events 🗑️",
            fg_color="#E74C3C",
            hover_color="#C0392B",
            font=self.main_font_bold,
            command=self.clear_all,
        )
        btn_clear.pack(pady=(0, 10), anchor="ne", padx=15)

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="#1E1E1E", corner_radius=15)
        self.scroll.pack(fill="both", expand=True, padx=15, pady=(0, 15))

    def render_view(self):
        """Populates the scrollable list with archived events."""
        for widget in self.scroll.winfo_children():
            widget.destroy()

        events = self.db.get_history_events()
        if not events:
            ctk.CTkLabel(
                self.scroll,
                text="History is clean. No expired events found!",
                font=ctk.CTkFont(family=self.font_family, size=14, slant="italic"),
                text_color="gray50",
            ).pack(pady=100)
            return

        for ev in events:
            ev_id, game_name, event_name, start_date, end_date, status, priority = ev
            card = ctk.CTkFrame(self.scroll, fg_color="#262626", corner_radius=8)
            card.pack(fill="x", padx=15, pady=6)

            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(side="left", fill="both", expand=True, padx=15, pady=10)

            p_label = f" [{priority} Priority]" if priority == "High" else ""
            ctk.CTkLabel(
                info,
                text=game_name.upper() + p_label,
                font=ctk.CTkFont(family=self.font_family, size=10, weight="bold"),
                text_color="gray60",
            ).pack(anchor="w")
            ctk.CTkLabel(
                info,
                text=event_name,
                font=ctk.CTkFont(family=self.font_family, size=15, weight="bold"),
                text_color="gray85",
            ).pack(anchor="w", pady=2)
            ctk.CTkLabel(
                info,
                text=f"Ran from {start_date} to {end_date} • Status: {status}",
                font=ctk.CTkFont(family=self.font_family, size=12),
                text_color="gray50",
            ).pack(anchor="w")

            btn = ctk.CTkButton(
                card,
                text="Details",
                font=self.main_font_bold,
                width=80,
                height=30,
                fg_color="#3D3D3D",
                hover_color="#4D4D4D",
                command=lambda data=ev: self.open_details_fn(data),
            )
            btn.pack(side="right", padx=15, pady=10)

    def clear_all(self):
        """Triggers bulk deletion of all expired events and refreshes the list."""
        if self.db.clear_history():
            self.render_view()