"""
Account statistics and JSON backup management view.
Displays overall event completion metrics, missed events, current daily streak,
and controls for exporting or importing database backups.
"""

import os
import customtkinter as ctk


class StatsView(ctk.CTkFrame):
    """View presenting lifetime user efficiency stats and backup actions."""

    def __init__(self, parent, db_manager):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager

        self.font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        self.main_font_bold = ctk.CTkFont(family=self.font_family, size=14, weight="bold")

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="#1E1E1E", corner_radius=15)
        self.scroll.pack(fill="both", expand=True, padx=15, pady=15)

    def render_view(self):
        """Rebuilds the statistics cards and backup action buttons."""
        for widget in self.scroll.winfo_children():
            widget.destroy()

        done_count, missed_count, current_streak = self.db.get_stats_summary()

        ctk.CTkLabel(
            self.scroll,
            text="Account Efficiency Audit",
            font=ctk.CTkFont(family=self.font_family, size=18, weight="bold"),
        ).pack(pady=(20, 15))

        self._create_card("🏆 TOTAL COMPLETED EVENTS", str(done_count), "#27AE60")
        self._create_card("❌ TOTAL MISSED / EXPIRED EVENTS", str(missed_count), "#C0392B")
        self._create_card("🔥 ACTIVE DAILY CHECK-IN STREAK", f"{current_streak} Days In a Row", "#D35400")

        ctk.CTkLabel(
            self.scroll,
            text="Data Backup & Management",
            font=ctk.CTkFont(family=self.font_family, size=15, weight="bold"),
        ).pack(pady=(30, 10))

        backup_frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        backup_frame.pack(pady=5)

        btn_export = ctk.CTkButton(
            backup_frame,
            text="Export Backup 📤",
            font=self.main_font_bold,
            fg_color="#2980B9",
            hover_color="#3498DB",
            width=160,
            height=35,
            command=self.db.export_backup,
        )
        btn_export.pack(side="left", padx=15)

        btn_import = ctk.CTkButton(
            backup_frame,
            text="Import Backup 📥",
            font=self.main_font_bold,
            fg_color="#8E44AD",
            hover_color="#9B59B6",
            width=160,
            height=35,
            command=self.db.import_backup,
        )
        btn_import.pack(side="left", padx=15)

    def _create_card(self, title, val, color):
        """Helper method to render a colored summary metric card."""
        card = ctk.CTkFrame(self.scroll, fg_color=color, corner_radius=12)
        card.pack(fill="x", padx=60, pady=10)
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(family=self.font_family, size=11, weight="bold"),
            text_color="white",
        ).pack(pady=(12, 2))
        ctk.CTkLabel(
            card,
            text=val,
            font=ctk.CTkFont(family=self.font_family, size=28, weight="bold"),
            text_color="white",
        ).pack(pady=(0, 12))