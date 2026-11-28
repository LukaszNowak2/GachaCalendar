"""
Modal dialog windows for creating, inspecting, editing, and deleting events.
"""

from datetime import datetime
from tkinter import messagebox
import customtkinter as ctk


class EventDialogs:
    """Controller managing event-related Toplevel modal dialogs."""

    def __init__(self, parent_app, db_manager, refresh_callback):
        self.app = parent_app
        self.db = db_manager
        self.refresh_cb = refresh_callback
        self.font_family = parent_app.font_family
        self.main_font_bold = parent_app.main_font_bold
        self.main_font_normal = parent_app.main_font_normal

        self.details_window = None
        self.add_window = None
        self.edit_window = None

    def open_add_event(self):
        """Opens the modal dialog to create a new event, pre-selecting the active game filter."""
        if self.add_window and self.add_window.winfo_exists():
            self.add_window.focus()
            return

        active_games = self.db.get_active_game_names()
        if not active_games:
            messagebox.showwarning("Warning", "No active games found! Please add or enable a game in Manage Games.")
            return

        # Pre-select the game if a specific game timeline or story tab is active
        default_game = active_games[0]
        timeline_view = self.app.views.get("timeline")
        if timeline_view and getattr(timeline_view, "current_filter", None) in active_games:
            default_game = timeline_view.current_filter
        elif getattr(self.app, "current_view_name", None) == "story":
            story_view = self.app.views.get("story")
            if story_view and getattr(story_view, "selected_game", None) in active_games:
                default_game = story_view.selected_game

        self.add_window = ctk.CTkToplevel(self.app)
        self.add_window.title("Add New Event")
        self.add_window.geometry("400x530")
        self.add_window.grab_set()

        ctk.CTkLabel(
            self.add_window,
            text="Event Details",
            font=ctk.CTkFont(family=self.font_family, size=18, weight="bold"),
        ).pack(pady=15)

        combo_game = ctk.CTkComboBox(self.add_window, values=active_games, width=320)
        combo_game.pack(pady=5)
        combo_game.set(default_game)

        entry_name = ctk.CTkEntry(self.add_window, placeholder_text="Event / Banner Name", width=320)
        entry_name.pack(pady=5)

        combo_priority = ctk.CTkComboBox(self.add_window, values=["High", "Medium", "Low"], width=320)
        combo_priority.pack(pady=5)
        combo_priority.set("Medium")

        entry_start = ctk.CTkEntry(self.add_window, width=320)
        entry_start.insert(0, datetime.now().strftime("%Y-%m-%d"))
        entry_start.pack(pady=5)

        entry_end = ctk.CTkEntry(self.add_window, placeholder_text="End Date (YYYY-MM-DD)", width=320)
        entry_end.pack(pady=5)

        btn = ctk.CTkButton(
            self.add_window,
            text="Save Event",
            fg_color="#2ECC71",
            hover_color="#27AE60",
            font=self.main_font_bold,
            command=lambda: self._save_new(
                combo_game.get(),
                entry_name.get(),
                entry_start.get(),
                entry_end.get(),
                combo_priority.get(),
            ),
        )
        btn.pack(pady=20)

    def _save_new(self, game, name, start, end, priority):
        """Validates and saves a newly created event."""
        if self.db.add_event(game, name, start, end, priority):
            self.add_window.destroy()
            self.refresh_cb()

    def open_details(self, event_data):
        """Opens an overview dialog for an existing event with status, edit, and delete actions."""
        if self.details_window and self.details_window.winfo_exists():
            self.details_window.destroy()

        ev_id, game, name, start, end, status, priority = event_data
        self.details_window = ctk.CTkToplevel(self.app)
        self.details_window.title("Event Overview")
        self.details_window.geometry("360x380")
        self.details_window.grab_set()

        ctk.CTkLabel(
            self.details_window,
            text=game.upper(),
            font=ctk.CTkFont(family=self.font_family, size=12, weight="bold"),
            text_color="#5DADE2",
        ).pack(pady=(20, 2))
        ctk.CTkLabel(
            self.details_window,
            text=name,
            font=ctk.CTkFont(family=self.font_family, size=18, weight="bold"),
            wraplength=300,
        ).pack(pady=5)
        ctk.CTkLabel(
            self.details_window,
            text=f"Timeline: {start} to {end}",
            font=self.main_font_normal,
            text_color="gray60",
        ).pack(pady=5)

        btn_toggle = ctk.CTkButton(
            self.details_window,
            text="Cycle Status 🔄",
            font=self.main_font_bold,
            command=lambda: self._cycle(ev_id, status),
        )
        btn_toggle.pack(pady=5)

        btn_edit = ctk.CTkButton(
            self.details_window,
            text="Edit Event ✏️",
            font=self.main_font_bold,
            fg_color="#2980B9",
            hover_color="#3498DB",
            command=lambda: self.open_edit_event(event_data),
        )
        btn_edit.pack(pady=5)

        btn_del = ctk.CTkButton(
            self.details_window,
            text="Delete Event ❌",
            font=self.main_font_bold,
            fg_color="#E74C3C",
            hover_color="#C0392B",
            command=lambda: self._delete(ev_id),
        )
        btn_del.pack(pady=(15, 0))

    def _cycle(self, ev_id, current_status):
        """Cycles the event status and refreshes the parent view."""
        self.db.cycle_event_status(ev_id, current_status)
        self.details_window.destroy()
        self.refresh_cb()

    def _delete(self, ev_id):
        """Deletes the event after confirmation."""
        if messagebox.askyesno("Confirm", "Delete this event?", parent=self.details_window):
            self.db.delete_event(ev_id)
            self.details_window.destroy()
            self.refresh_cb()

    def open_edit_event(self, event_data):
        """Opens the modal dialog to edit an existing event's fields."""
        ev_id, game, name, start, end, status, priority = event_data
        if self.details_window and self.details_window.winfo_exists():
            self.details_window.destroy()

        active_games = self.db.get_active_game_names()
        if game not in active_games:
            active_games.append(game)

        self.edit_window = ctk.CTkToplevel(self.app)
        self.edit_window.title("Edit Event")
        self.edit_window.geometry("400x530")
        self.edit_window.grab_set()

        combo_game = ctk.CTkComboBox(self.edit_window, values=active_games, width=320)
        combo_game.pack(pady=5)
        combo_game.set(game)

        entry_name = ctk.CTkEntry(self.edit_window, width=320)
        entry_name.pack(pady=5)
        entry_name.insert(0, name)

        combo_priority = ctk.CTkComboBox(self.edit_window, values=["High", "Medium", "Low"], width=320)
        combo_priority.pack(pady=5)
        combo_priority.set(priority)

        entry_start = ctk.CTkEntry(self.edit_window, width=320)
        entry_start.pack(pady=5)
        entry_start.insert(0, start)

        entry_end = ctk.CTkEntry(self.edit_window, width=320)
        entry_end.pack(pady=5)
        entry_end.insert(0, end)

        btn = ctk.CTkButton(
            self.edit_window,
            text="Save Changes",
            fg_color="#3498DB",
            hover_color="#2980B9",
            font=self.main_font_bold,
            command=lambda: self._save_edit(
                ev_id,
                combo_game.get(),
                entry_name.get(),
                entry_start.get(),
                entry_end.get(),
                combo_priority.get(),
            ),
        )
        btn.pack(pady=20)

    def _save_edit(self, ev_id, game, name, start, end, priority):
        """Persists updated event fields to the database."""
        if self.db.update_event(ev_id, game, name, start, end, priority):
            self.edit_window.destroy()
            self.refresh_cb()