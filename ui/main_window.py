"""
Main application window and navigation controller for Gacha Event Tracker.
Manages the sidebar navigation, active game filters, live clock, and view switching.
"""

import os
from datetime import datetime
import customtkinter as ctk

from config import APP_GEOMETRY, APP_TITLE
from ui.dialogs.event_dialogs import EventDialogs
from ui.dialogs.story_dialogs import StoryDialogs
from ui.views.dailies_view import DailiesView
from ui.views.games_view import GamesView
from ui.views.history_view import HistoryView
from ui.views.stats_view import StatsView
from ui.views.story_view import StoryView
from ui.views.timeline_view import TimelineView
from utils.image_loader import load_circular_icons
from utils.system_tray import minimize_to_tray, setup_tray


class MainWindow(ctk.CTk):
    """Root application window housing the navigation sidebar and active view container."""

    def __init__(self, db_manager):
        super().__init__()

        self.db = db_manager
        self.title(APP_TITLE)
        self.geometry(APP_GEOMETRY)

        # Apply custom window icon if available
        if os.path.exists("assets/app_icon.ico"):
            try:
                self.iconbitmap("assets/app_icon.ico")
            except Exception:
                pass

        self.font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        self.main_font_bold = ctk.CTkFont(family=self.font_family, size=14, weight="bold")
        self.main_font_normal = ctk.CTkFont(family=self.font_family, size=12)

        # Dialog controllers
        self.event_dialogs = EventDialogs(self, self.db, self.refresh_active_view)
        self.story_dialogs = StoryDialogs(self, self.db, self.refresh_active_view)

        # Main grid layout
        self.grid_columnconfigure(0, weight=0, minsize=270)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left navigation sidebar
        self.nav_frame = ctk.CTkFrame(self, corner_radius=12)
        self.nav_frame.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")

        self.btn_add_event = ctk.CTkButton(
            self.nav_frame,
            text="Add Event (+)",
            font=self.main_font_bold,
            height=40,
            command=self.event_dialogs.open_add_event,
        )
        self.btn_add_event.pack(pady=(20, 15), padx=20, fill="x")

        self.btn_all_games = ctk.CTkButton(
            self.nav_frame,
            text="🏠 Live Timeline",
            font=self.main_font_bold,
            fg_color="#2B2B2B",
            hover_color="#3D3D3D",
            border_width=1,
            border_color="#555555",
            command=self.show_main_timeline,
        )
        self.btn_all_games.pack(pady=(0, 6), padx=20, fill="x")

        self.btn_story = ctk.CTkButton(
            self.nav_frame,
            text="📖 Story Quests",
            font=self.main_font_bold,
            fg_color="#2B2B2B",
            hover_color="#3D3D3D",
            border_width=1,
            border_color="#555555",
            command=lambda: self.switch_view("story"),
        )
        self.btn_story.pack(pady=(0, 6), padx=20, fill="x")

        self.btn_dailies = ctk.CTkButton(
            self.nav_frame,
            text="📅 Daily Quests",
            font=self.main_font_bold,
            fg_color="#2B2B2B",
            hover_color="#3D3D3D",
            border_width=1,
            border_color="#555555",
            command=lambda: self.switch_view("dailies"),
        )
        self.btn_dailies.pack(pady=(0, 6), padx=20, fill="x")

        self.btn_stats = ctk.CTkButton(
            self.nav_frame,
            text="📊 User Statistics",
            font=self.main_font_bold,
            fg_color="#2B2B2B",
            hover_color="#3D3D3D",
            border_width=1,
            border_color="#555555",
            command=lambda: self.switch_view("stats"),
        )
        self.btn_stats.pack(pady=(0, 6), padx=20, fill="x")

        self.btn_history = ctk.CTkButton(
            self.nav_frame,
            text="📜 Archived History",
            font=self.main_font_bold,
            fg_color="#2B2B2B",
            hover_color="#3D3D3D",
            border_width=1,
            border_color="#555555",
            command=lambda: self.switch_view("history"),
        )
        self.btn_history.pack(pady=(0, 6), padx=20, fill="x")

        self.btn_games_mgr = ctk.CTkButton(
            self.nav_frame,
            text="🎮 Manage Games",
            font=self.main_font_bold,
            fg_color="#2B2B2B",
            hover_color="#3D3D3D",
            border_width=1,
            border_color="#555555",
            command=lambda: self.switch_view("games"),
        )
        self.btn_games_mgr.pack(pady=(0, 15), padx=20, fill="x")

        # Scrollable game filter buttons
        self.games_list_frame = ctk.CTkScrollableFrame(self.nav_frame, label_text="Filter Timeline by Game")
        self.games_list_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # Live digital clock at the bottom of the sidebar
        self.clock_label = ctk.CTkLabel(
            self.nav_frame,
            text="",
            font=ctk.CTkFont(family="Consolas", size=13),
            text_color="#5DADE2",
        )
        self.clock_label.pack(side="bottom", pady=15)
        self.update_clock()

        # Main right-hand view container
        self.main_container = ctk.CTkFrame(self, corner_radius=12, fg_color="transparent")
        self.main_container.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")

        # Load game icons and initialize all sub-views
        self.reload_games_and_views()

        self.current_view_name = "timeline"
        self.views["timeline"].pack(fill="both", expand=True)

        # System tray setup
        self.protocol("WM_DELETE_WINDOW", lambda: minimize_to_tray(self))
        setup_tray(self)

    def reload_games_and_views(self):
        """Reloads game icons, rebuilds sidebar filter buttons, and re-initializes views."""
        db_games = self.db.get_all_games()
        icon_mapping = {g[0]: g[1] for g in db_games}

        self.canvas_icons, self.ctk_icons = load_circular_icons(icon_mapping)

        # Rebuild sidebar filter buttons for active games only
        for widget in self.games_list_frame.winfo_children():
            widget.destroy()

        active_games = self.db.get_active_game_names()
        for game in active_games:
            img = self.ctk_icons.get(game)
            btn = ctk.CTkButton(
                self.games_list_frame,
                text=f"  {game}",
                image=img,
                compound="left",
                anchor="w",
                font=self.main_font_bold,
                fg_color="#2B2B2B",
                hover_color="#3D3D3D",
                height=45,
                corner_radius=8,
                command=lambda g=game: self.filter_timeline_by_game(g),
            )
            btn.pack(pady=4, padx=5, fill="x")

        story_default_game = active_games[0] if active_games else ""

        if not hasattr(self, "views"):
            self.views = {}

        for view in self.views.values():
            view.pack_forget()

        self.views = {
            "timeline": TimelineView(
                self.main_container,
                self.db,
                self.canvas_icons,
                self.db.get_remaining_story_minutes,
                self.event_dialogs.open_details,
            ),
            "story": StoryView(
                self.main_container,
                self.db,
                lambda: self.story_dialogs.open_add_quest(
                    self.views["story"].selected_game
                    if hasattr(self.views.get("story"), "selected_game")
                    else story_default_game
                ),
            ),
            "dailies": DailiesView(self.main_container, self.db, self.ctk_icons),
            "stats": StatsView(self.main_container, self.db),
            "history": HistoryView(self.main_container, self.db, self.event_dialogs.open_details),
            "games": GamesView(self.main_container, self.db, self.reload_games_and_views, self.ctk_icons),
        }

        if hasattr(self, "current_view_name") and self.current_view_name in self.views:
            self.views[self.current_view_name].pack(fill="both", expand=True)
            if hasattr(self.views[self.current_view_name], "render_view"):
                self.views[self.current_view_name].render_view()

    def show_main_timeline(self):
        """Switches to the timeline view and clears any active game filter."""
        self.switch_view("timeline")
        self.views["timeline"].current_filter = None
        self.views["timeline"].lbl_title.configure(text="Live Timeline - All Active Events")
        self.views["timeline"].draw_timeline()

    def switch_view(self, view_name):
        """Hides all views and displays the requested view by key."""
        for view in self.views.values():
            view.pack_forget()

        self.current_view_name = view_name
        active_view = self.views[view_name]
        active_view.pack(fill="both", expand=True)

        if hasattr(active_view, "render_view"):
            active_view.render_view()
        elif hasattr(active_view, "draw_timeline"):
            active_view.draw_timeline()

    def filter_timeline_by_game(self, game_name):
        """Switches to the timeline view filtered to a specific game."""
        self.switch_view("timeline")
        self.views["timeline"].current_filter = game_name
        self.views["timeline"].lbl_title.configure(text=f"{game_name} - Active Timeline")
        self.views["timeline"].draw_timeline()

    def refresh_active_view(self):
        """Triggers a re-render of the currently visible view."""
        active_view = self.views[self.current_view_name]
        if hasattr(active_view, "render_view"):
            active_view.render_view()
        elif hasattr(active_view, "draw_timeline"):
            active_view.draw_timeline()

    def show_from_tray(self):
        """Restores and focuses the main window from the system tray."""
        self.after(0, self.deiconify)
        self.after(0, self.focus)

    def exit_from_tray(self):
        """Stops the tray icon thread and destroys the application."""
        if hasattr(self, "tray_icon"):
            self.tray_icon.stop()
        self.after(0, self.destroy)

    def update_clock(self):
        """Updates the sidebar clock label every second."""
        current_time = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        self.clock_label.configure(text=f"📅 {current_time}")
        self.after(1000, self.update_clock)