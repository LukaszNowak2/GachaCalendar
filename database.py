"""
SQLite database layer for Gacha Event Tracker.
Handles persistence for events, daily check-ins, streak tracking, story backlog,
custom game management, and JSON backup import/export.
"""

import json
import os
import shutil
import sqlite3
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox

from config import DB_NAME, DEMO_GAMES, GAME_THEME_COLORS, ICON_MAPPING


class DatabaseManager:
    """Manages all SQLite database connections, schema migrations, and CRUD operations."""

    def __init__(self, db_name=DB_NAME):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        """Creates and returns a new SQLite connection."""
        return sqlite3.connect(self.db_name)

    def init_db(self):
        """Initializes database tables and seeds default games if the database is empty."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    game_name TEXT NOT NULL,
                    event_name TEXT NOT NULL,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    status TEXT NOT NULL,
                    priority TEXT DEFAULT 'Medium'
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dailies (
                    game_name TEXT PRIMARY KEY,
                    checked INTEGER,
                    last_checked_date TEXT
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS streak_stats (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS story_quests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    game_name TEXT NOT NULL,
                    quest_name TEXT NOT NULL,
                    est_time_minutes INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'To Do'
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS gacha_games (
                    game_name TEXT PRIMARY KEY,
                    icon_path TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    theme_color TEXT DEFAULT '#5DADE2'
                )
            """)

            # Initialize default streak counters
            cursor.execute("INSERT OR IGNORE INTO streak_stats (key, value) VALUES ('current_streak', '0')")
            cursor.execute("INSERT OR IGNORE INTO streak_stats (key, value) VALUES ('last_full_clear_date', '')")

            # Seed default games if the gacha_games table is empty
            cursor.execute("SELECT COUNT(*) FROM gacha_games")
            if cursor.fetchone()[0] == 0:
                for game in DEMO_GAMES:
                    icon = ICON_MAPPING.get(game, "assets/app_icon.ico")
                    color = GAME_THEME_COLORS.get(game, "#5DADE2")
                    cursor.execute(
                        "INSERT INTO gacha_games (game_name, icon_path, is_active, theme_color) VALUES (?, ?, 1, ?)",
                        (game, icon, color),
                    )

            # Ensure daily tracking rows exist for default games
            for game in DEMO_GAMES:
                cursor.execute(
                    "INSERT OR IGNORE INTO dailies (game_name, checked, last_checked_date) VALUES (?, 0, '')",
                    (game,),
                )

            conn.commit()

    # =========================================================================
    # GAME MANAGEMENT
    # =========================================================================

    def get_all_games(self):
        """Returns all registered games (both active and disabled) sorted alphabetically."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT game_name, icon_path, is_active, theme_color FROM gacha_games ORDER BY game_name ASC"
            )
            return cursor.fetchall()

    def get_active_games(self):
        """Returns only games currently marked as active."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT game_name, icon_path, is_active, theme_color FROM gacha_games "
                "WHERE is_active = 1 ORDER BY game_name ASC"
            )
            return cursor.fetchall()

    def get_active_game_names(self):
        """Returns a list of active game names."""
        return [g[0] for g in self.get_active_games()]

    def add_custom_game(self, game_name, src_icon_path, theme_color="#5DADE2"):
        """Copies the selected icon into the assets folder and registers a new game."""
        game_name = game_name.strip()
        if not game_name:
            messagebox.showerror("Error", "Game name cannot be empty!")
            return False

        if not src_icon_path or not os.path.exists(src_icon_path):
            messagebox.showerror("Error", "Please select a valid icon image!")
            return False

        os.makedirs("assets", exist_ok=True)
        ext = os.path.splitext(src_icon_path)[1]
        safe_filename = "".join(c for c in game_name if c.isalnum()).lower() + ext
        dest_icon_path = os.path.join("assets", safe_filename)

        try:
            shutil.copy(src_icon_path, dest_icon_path)
        except Exception:
            dest_icon_path = src_icon_path

        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO gacha_games (game_name, icon_path, is_active, theme_color) VALUES (?, ?, 1, ?)",
                    (game_name, dest_icon_path, theme_color),
                )
                cursor.execute(
                    "INSERT OR IGNORE INTO dailies (game_name, checked, last_checked_date) VALUES (?, 0, '')",
                    (game_name,),
                )
                conn.commit()
                return True
            except sqlite3.IntegrityError:
                messagebox.showerror("Error", f"A game named '{game_name}' already exists!")
                return False

    def toggle_game_active(self, game_name, is_active_bool):
        """Enables or disables a game across timelines and trackers without deleting its data."""
        val = 1 if is_active_bool else 0
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE gacha_games SET is_active = ? WHERE game_name = ?", (val, game_name))
            conn.commit()

    def delete_gacha_game(self, game_name):
        """Permanently deletes a game along with all its events, dailies, and story quests."""
        if not messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to PERMANENTLY delete '{game_name}'?\n\n"
            f"All associated events, daily quests, and story quests for this game will be permanently removed!",
        ):
            return False

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM gacha_games WHERE game_name = ?", (game_name,))
            cursor.execute("DELETE FROM dailies WHERE game_name = ?", (game_name,))
            cursor.execute("DELETE FROM events WHERE game_name = ?", (game_name,))
            cursor.execute("DELETE FROM story_quests WHERE game_name = ?", (game_name,))
            conn.commit()
        return True

    # =========================================================================
    # EVENTS & TIMELINE
    # =========================================================================

    def get_active_events(self, game_filter=None, today_str=None):
        """Fetches active (non-expired) events, optionally filtered by a specific game."""
        if today_str is None:
            today_str = datetime.now().strftime("%Y-%m-%d")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            if game_filter:
                cursor.execute(
                    "SELECT id, game_name, event_name, start_date, end_date, status, priority "
                    "FROM events WHERE game_name = ? AND end_date >= ? ORDER BY end_date ASC",
                    (game_filter, today_str),
                )
            else:
                active_games = self.get_active_game_names()
                if not active_games:
                    return []
                placeholders = ",".join("?" for _ in active_games)
                query = (
                    f"SELECT id, game_name, event_name, start_date, end_date, status, priority "
                    f"FROM events WHERE end_date >= ? AND game_name IN ({placeholders}) ORDER BY end_date ASC"
                )
                cursor.execute(query, [today_str] + active_games)
            return cursor.fetchall()

    def add_event(self, game, name, start, end, priority="Medium"):
        """Validates dates and inserts a new event into the database."""
        try:
            datetime.strptime(start, "%Y-%m-%d")
            datetime.strptime(end, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Error", "Incorrect date format! Use YYYY-MM-DD.")
            return False

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO events (game_name, event_name, start_date, end_date, status, priority) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (game, name, start, end, "To Do", priority),
            )
            conn.commit()
        return True

    def update_event(self, event_id, game, name, start, end, priority):
        """Updates an existing event's details after validating date formats."""
        try:
            datetime.strptime(start, "%Y-%m-%d")
            datetime.strptime(end, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Error", "Incorrect date format! Use YYYY-MM-DD.")
            return False

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE events
                SET game_name = ?, event_name = ?, start_date = ?, end_date = ?, priority = ?
                WHERE id = ?
                """,
                (game, name, start, end, priority, event_id),
            )
            conn.commit()
        return True

    def delete_event(self, event_id):
        """Deletes a single event by ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
            conn.commit()

    def cycle_event_status(self, event_id, current_status):
        """Cycles event status through: To Do -> In Progress -> Done -> To Do."""
        status_flow = {"To Do": "In Progress", "In Progress": "Done", "Done": "To Do"}
        next_status = status_flow.get(current_status, "To Do")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE events SET status = ? WHERE id = ?", (next_status, event_id))
            conn.commit()

    def get_history_events(self):
        """Fetches expired events for active games ordered by most recently ended."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        active_games = self.get_active_game_names()
        if not active_games:
            return []

        placeholders = ",".join("?" for _ in active_games)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"SELECT id, game_name, event_name, start_date, end_date, status, priority "
                f"FROM events WHERE end_date < ? AND game_name IN ({placeholders}) ORDER BY end_date DESC",
                [today_str] + active_games,
            )
            return cursor.fetchall()

    def clear_history(self):
        """Deletes all expired events after user confirmation."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM events WHERE end_date < ?", (today_str,))
            count = cursor.fetchone()[0]
            if count == 0:
                messagebox.showinfo("Info", "There are no ended events to delete.")
                return False
            if messagebox.askyesno("Confirm Bulk Delete", f"Permanently delete ALL {count} ended events from history?"):
                cursor.execute("DELETE FROM events WHERE end_date < ?", (today_str,))
                conn.commit()
                return True
        return False

    # =========================================================================
    # STORY QUESTS BACKLOG
    # =========================================================================

    def get_remaining_story_minutes(self, game_name):
        """Calculates total estimated minutes remaining for unfinished story quests of a game."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT SUM(est_time_minutes) FROM story_quests WHERE game_name = ? AND status != 'Done'",
                (game_name,),
            )
            res = cursor.fetchone()[0]
            return res if res else 0

    def format_minutes(self, minutes):
        """Formats a minute duration into a human-readable 'Xh Ym' string."""
        if minutes <= 0:
            return "0m"
        hours = minutes // 60
        mins = minutes % 60
        if hours > 0 and mins > 0:
            return f"{hours}h {mins}m"
        if hours > 0:
            return f"{hours}h"
        return f"{mins}m"

    def get_story_quests(self, game_name):
        """Fetches all story quests for a given game."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, quest_name, est_time_minutes, status FROM story_quests WHERE game_name = ? ORDER BY id DESC",
                (game_name,),
            )
            return cursor.fetchall()

    def add_story_quest(self, game, name, est_minutes):
        """Adds a new story quest to the backlog."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO story_quests (game_name, quest_name, est_time_minutes, status) VALUES (?, ?, ?, 'To Do')",
                (game, name, est_minutes),
            )
            conn.commit()

    def update_story_quest_status(self, quest_id, new_status):
        """Updates the completion status of a story quest."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE story_quests SET status = ? WHERE id = ?", (new_status, quest_id))
            conn.commit()

    def delete_story_quest(self, quest_id):
        """Deletes a story quest by ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM story_quests WHERE id = ?", (quest_id,))
            conn.commit()

    # =========================================================================
    # DAILIES & STREAK TRACKING
    # =========================================================================

    def check_and_reset_daily_streak(self):
        """Resets daily checkmarks for a new day and resets the streak if yesterday was missed."""
        today = datetime.now().date()
        today_str = today.strftime("%Y-%m-%d")
        yesterday_str = (today - timedelta(days=1)).strftime("%Y-%m-%d")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM streak_stats WHERE key = 'last_full_clear_date'")
            res_date = cursor.fetchone()
            last_full_clear_date = res_date[0] if res_date else ""

            if last_full_clear_date and last_full_clear_date not in (today_str, yesterday_str):
                cursor.execute("UPDATE streak_stats SET value = '0' WHERE key = 'current_streak'")
                cursor.execute("UPDATE streak_stats SET value = '' WHERE key = 'last_full_clear_date'")

            cursor.execute(
                "UPDATE dailies SET checked = 0 WHERE last_checked_date != ? OR last_checked_date IS NULL",
                (today_str,),
            )
            conn.commit()

    def get_current_streak(self):
        """Returns the current consecutive daily completion streak."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM streak_stats WHERE key = 'current_streak'")
            res = cursor.fetchone()
            return int(res[0]) if res else 0

    def get_dailies(self):
        """Returns daily completion status for all active games."""
        active_games = self.get_active_game_names()
        if not active_games:
            return []

        placeholders = ",".join("?" for _ in active_games)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"SELECT game_name, checked, last_checked_date FROM dailies WHERE game_name IN ({placeholders})",
                active_games,
            )
            return cursor.fetchall()

    def toggle_daily_game(self, game_name, is_checked_bool):
        """Updates daily completion for a game and recalculates the global daily streak."""
        is_checked = 1 if is_checked_bool else 0
        today_str = datetime.now().strftime("%Y-%m-%d")
        yesterday_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        active_games = self.get_active_game_names()

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE dailies SET checked = ?, last_checked_date = ? WHERE game_name = ?",
                (is_checked, today_str, game_name),
            )

            total_games = len(active_games)
            if total_games > 0:
                placeholders = ",".join("?" for _ in active_games)
                cursor.execute(
                    f"SELECT COUNT(*) FROM dailies WHERE checked = 1 AND last_checked_date = ? "
                    f"AND game_name IN ({placeholders})",
                    [today_str] + active_games,
                )
                checked_today = cursor.fetchone()[0]
            else:
                checked_today = 0

            cursor.execute("SELECT value FROM streak_stats WHERE key = 'current_streak'")
            current_streak = int(cursor.fetchone()[0])
            cursor.execute("SELECT value FROM streak_stats WHERE key = 'last_full_clear_date'")
            last_full_clear_date = cursor.fetchone()[0]

            if total_games > 0 and checked_today == total_games:
                if last_full_clear_date != today_str:
                    current_streak = current_streak + 1 if last_full_clear_date == yesterday_str else 1
                    cursor.execute("UPDATE streak_stats SET value = ? WHERE key = 'current_streak'", (str(current_streak),))
                    cursor.execute("UPDATE streak_stats SET value = ? WHERE key = 'last_full_clear_date'", (today_str,))
            else:
                if last_full_clear_date == today_str:
                    current_streak = max(0, current_streak - 1)
                    last_full_clear_date = yesterday_str if current_streak > 0 else ""
                    cursor.execute("UPDATE streak_stats SET value = ? WHERE key = 'current_streak'", (str(current_streak),))
                    cursor.execute(
                        "UPDATE streak_stats SET value = ? WHERE key = 'last_full_clear_date'",
                        (last_full_clear_date,),
                    )

            conn.commit()
            return current_streak

    # =========================================================================
    # STATISTICS & JSON BACKUP
    # =========================================================================

    def get_stats_summary(self):
        """Returns a tuple of (completed_events, missed_events, current_streak)."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM events WHERE status = 'Done'")
            done_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM events WHERE end_date < ? AND status != 'Done'", (today_str,))
            missed_count = cursor.fetchone()[0]
            cursor.execute("SELECT value FROM streak_stats WHERE key = 'current_streak'")
            current_streak = cursor.fetchone()[0]
            return done_count, missed_count, current_streak

    def export_backup(self):
        """Exports all database tables into a formatted JSON backup file."""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json")],
            title="Save Backup File",
        )
        if not file_path:
            return

        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute("SELECT game_name, event_name, start_date, end_date, status, priority FROM events")
                events = [
                    {
                        "game_name": r[0],
                        "event_name": r[1],
                        "start_date": r[2],
                        "end_date": r[3],
                        "status": r[4],
                        "priority": r[5],
                    }
                    for r in cursor.fetchall()
                ]

                cursor.execute("SELECT game_name, checked, last_checked_date FROM dailies")
                dailies = [{"game_name": r[0], "checked": r[1], "last_checked_date": r[2]} for r in cursor.fetchall()]

                cursor.execute("SELECT key, value FROM streak_stats")
                streak_stats = {r[0]: r[1] for r in cursor.fetchall()}

                cursor.execute("SELECT game_name, quest_name, est_time_minutes, status FROM story_quests")
                story_quests = [
                    {"game_name": r[0], "quest_name": r[1], "est_time_minutes": r[2], "status": r[3]}
                    for r in cursor.fetchall()
                ]

                cursor.execute("SELECT game_name, icon_path, is_active, theme_color FROM gacha_games")
                gacha_games = [
                    {"game_name": r[0], "icon_path": r[1], "is_active": r[2], "theme_color": r[3]}
                    for r in cursor.fetchall()
                ]

            backup_data = {
                "events": events,
                "dailies": dailies,
                "streak_stats": streak_stats,
                "story_quests": story_quests,
                "gacha_games": gacha_games,
                "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(backup_data, f, indent=4, ensure_ascii=False)
            messagebox.showinfo("Success", "Backup exported successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export backup: {e}")

    def import_backup(self):
        """Restores all database tables from a selected JSON backup file."""
        if not messagebox.askyesno(
            "Confirm Overwrite",
            "Importing backup data will overwrite current progress. Continue?",
        ):
            return

        file_path = filedialog.askopenfilename(
            filetypes=[("JSON Files", "*.json")],
            title="Select Backup File",
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                backup_data = json.load(f)

            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM events")
                cursor.execute("DELETE FROM dailies")
                cursor.execute("DELETE FROM streak_stats")
                cursor.execute("DELETE FROM story_quests")
                cursor.execute("DELETE FROM gacha_games")

                for g in backup_data.get("gacha_games", []):
                    cursor.execute(
                        "INSERT INTO gacha_games (game_name, icon_path, is_active, theme_color) VALUES (?, ?, ?, ?)",
                        (g["game_name"], g["icon_path"], g["is_active"], g.get("theme_color", "#5DADE2")),
                    )

                for ev in backup_data.get("events", []):
                    cursor.execute(
                        "INSERT INTO events (game_name, event_name, start_date, end_date, status, priority) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            ev["game_name"],
                            ev["event_name"],
                            ev["start_date"],
                            ev["end_date"],
                            ev["status"],
                            ev.get("priority", "Medium"),
                        ),
                    )

                for d in backup_data.get("dailies", []):
                    cursor.execute(
                        "INSERT INTO dailies (game_name, checked, last_checked_date) VALUES (?, ?, ?)",
                        (d["game_name"], d["checked"], d["last_checked_date"]),
                    )

                for k, v in backup_data.get("streak_stats", {}).items():
                    cursor.execute("INSERT INTO streak_stats (key, value) VALUES (?, ?)", (k, v))

                for sq in backup_data.get("story_quests", []):
                    cursor.execute(
                        "INSERT INTO story_quests (game_name, quest_name, est_time_minutes, status) VALUES (?, ?, ?, ?)",
                        (sq["game_name"], sq["quest_name"], sq["est_time_minutes"], sq.get("status", "To Do")),
                    )

                conn.commit()
            messagebox.showinfo("Success", "Backup imported successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Import error: {e}")