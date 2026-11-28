"""
Interactive horizontal timeline view for active gacha events.
Features timeframe filtering (7/30/60 days), 3-day deadline alert banners,
grouped day nodes with game icons, and expandable event cards.
"""

import os
from datetime import datetime
from tkinter import Canvas
import customtkinter as ctk
from config import GAME_THEME_COLORS


class TimelineView(ctk.CTkFrame):
    """Canvas-based interactive timeline displaying upcoming event deadlines."""

    def __init__(self, parent, db_manager, canvas_icons, get_story_time_fn, open_details_fn):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self.canvas_icons = canvas_icons
        self.get_story_time_fn = get_story_time_fn
        self.open_details_fn = open_details_fn

        self.font_family = "Segoe UI" if os.name == "nt" else "Helvetica"
        self.current_filter = None
        self.active_day = None

        # Header labels
        self.lbl_title = ctk.CTkLabel(
            self,
            text="Live Timeline - All Active Events",
            font=ctk.CTkFont(family=self.font_family, size=20, weight="bold"),
        )
        self.lbl_title.pack(pady=(5, 2))

        self.lbl_desc = ctk.CTkLabel(
            self,
            text="Events grouped by due date. Click a node on the timeline to expand the event list.",
            font=ctk.CTkFont(family=self.font_family, size=12),
            text_color="gray60",
        )
        self.lbl_desc.pack(pady=(0, 8))

        # Time range selector (7 / 30 / 60 Days)
        self.time_range_var = ctk.StringVar(value="30 Days")
        self.segmented_button = ctk.CTkSegmentedButton(
            self,
            values=["7 Days", "30 Days", "60 Days"],
            font=ctk.CTkFont(family=self.font_family, size=13, weight="bold"),
            variable=self.time_range_var,
            command=lambda v: self.draw_timeline(),
        )
        self.segmented_button.pack(pady=(0, 8))

        # 3-Day Deadline Alert Box (automatically hidden when no urgent events exist)
        self.alert_frame = ctk.CTkFrame(
            self, fg_color="#2C1A1A", border_width=1, border_color="#E74C3C", corner_radius=10
        )

        # Main drawing canvas
        self.canvas = Canvas(self, bg="#1E1E1E", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=10)
        self.canvas.bind("<Configure>", lambda e: self.draw_timeline())

    def get_game_code(self, game_name):
        """Returns a short 2-3 letter fallback abbreviation when a game icon is missing."""
        mapping = {
            "Genshin Impact": "GI",
            "Honkai: Star Rail": "HSR",
            "Zenless Zone Zero": "ZZZ",
            "Wuthering Waves": "WW",
            "NIKKE": "NK",
            "NTE": "NTE",
        }
        return mapping.get(game_name, game_name[:3].upper())

    def close_popup(self):
        """Closes any currently expanded day popup card."""
        if self.active_day is not None:
            self.active_day = None
            self.draw_timeline()

    def update_alerts_banner(self, events, today):
        """Displays a warning banner for incomplete events ending within 3 days."""
        for widget in self.alert_frame.winfo_children():
            widget.destroy()

        urgent_events = []
        for ev in events:
            ev_id, game_name, event_name, start_date, end_date, status, priority = ev
            if status == "Done":
                continue
            try:
                end_dt = datetime.strptime(end_date, "%Y-%m-%d").date()
                days_left = (end_dt - today).days
                if 0 <= days_left <= 3:
                    urgent_events.append((days_left, ev))
            except ValueError:
                continue

        if not urgent_events:
            self.alert_frame.pack_forget()
            return

        urgent_events.sort(key=lambda x: x[0])

        # Pack the alert box directly above the canvas
        self.alert_frame.pack(fill="x", padx=10, pady=(2, 4), before=self.canvas)

        header = ctk.CTkLabel(
            self.alert_frame,
            text=f"⚠️ DEADLINE ALERT — {len(urgent_events)} event(s) ending within 3 days:",
            font=ctk.CTkFont(family=self.font_family, size=12, weight="bold"),
            text_color="#FF6B6B",
        )
        header.pack(anchor="w", padx=12, pady=(6, 2))

        items_row = ctk.CTkFrame(self.alert_frame, fg_color="transparent")
        items_row.pack(fill="x", padx=10, pady=(0, 6))

        for days_left, ev in urgent_events[:5]:
            ev_id, game_name, event_name, start_date, end_date, status, priority = ev
            due_label = "Ends Today!" if days_left == 0 else f"{days_left}d left"
            badge_text = f"[{game_name}] {event_name} ({due_label})"

            btn_alert = ctk.CTkButton(
                items_row,
                text=badge_text,
                font=ctk.CTkFont(family=self.font_family, size=11, weight="bold"),
                fg_color="#3D2222",
                hover_color="#592E2E",
                border_width=1,
                border_color="#E74C3C",
                height=26,
                corner_radius=6,
                command=lambda data=ev: self.open_details_fn(data),
            )
            btn_alert.pack(side="left", padx=(0, 6), pady=2)

    def draw_timeline(self):
        """Clears and redraws the timeline axis, grouped event nodes, and active popups."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        today = datetime.now().date()
        events = self.db.get_active_events(self.current_filter, today_str)

        self.update_alerts_banner(events, today)

        self.canvas.delete("all")
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        if canvas_width < 10 or canvas_height < 10:
            return

        # Background layer (closes popup when clicking empty space)
        bg_id = self.canvas.create_rectangle(0, 0, canvas_width, canvas_height, fill="#1E1E1E", outline="")
        self.canvas.tag_bind(bg_id, "<Button-1>", lambda e: self.close_popup())

        mid_y = canvas_height // 2
        margin_x = 80

        # Main horizontal axis line
        self.canvas.create_line(margin_x, mid_y, canvas_width - margin_x, mid_y, fill="#444444", width=4)

        range_str = self.time_range_var.get()
        total_days_range = 7 if range_str == "7 Days" else 60 if range_str == "60 Days" else 30

        # Start and end markers
        self.canvas.create_text(
            margin_x, mid_y + 22, text="TODAY", fill="#5DADE2", font=(self.font_family, 10, "bold")
        )
        self.canvas.create_oval(margin_x - 5, mid_y - 5, margin_x + 5, mid_y + 5, fill="#5DADE2", outline="")

        self.canvas.create_text(
            canvas_width - margin_x,
            mid_y + 22,
            text=f"+{total_days_range} Days",
            fill="gray50",
            font=(self.font_family, 10, "bold"),
        )
        self.canvas.create_oval(
            canvas_width - margin_x - 5, mid_y - 5, canvas_width - margin_x + 5, mid_y + 5, fill="gray40", outline=""
        )

        if not events:
            self.canvas.create_text(
                canvas_width // 2,
                mid_y - 40,
                text="No active events in the selected view.",
                fill="gray",
                font=(self.font_family, 13, "italic"),
            )
            return

        usable_width = canvas_width - (2 * margin_x)

        # Group events by remaining days
        grouped_events = {}
        for ev in events:
            try:
                end_dt = datetime.strptime(ev[4], "%Y-%m-%d").date()
                days_from_today = (end_dt - today).days
                if 0 <= days_from_today <= total_days_range:
                    grouped_events.setdefault(days_from_today, []).append(ev)
            except ValueError:
                continue

        if not grouped_events:
            self.canvas.create_text(
                canvas_width // 2,
                mid_y - 40,
                text="No events ending within this timeframe.",
                fill="gray",
                font=(self.font_family, 13, "italic"),
            )
            return

        sorted_days = sorted(grouped_events.keys())
        badge_h = 46
        min_y_limit = (badge_h // 2) + 12
        max_y_limit = canvas_height - (badge_h // 2) - 12

        # Draw grouped day nodes alternating above and below the axis
        for idx, days_from_today in enumerate(sorted_days):
            day_evs = grouped_events[days_from_today]
            x_pos = margin_x + int((days_from_today / total_days_range) * usable_width)

            direction_up = idx % 2 == 0
            stem_len = 65

            raw_node_y = mid_y - stem_len if direction_up else mid_y + stem_len
            node_y = max(min_y_limit, min(max_y_limit, raw_node_y))

            by1 = node_y - (badge_h // 2)
            by2 = node_y + (badge_h // 2)

            event_count = len(day_evs)
            has_high_priority = any(ev[6] == "High" for ev in day_evs)
            unique_games = list(dict.fromkeys(ev[1] for ev in day_evs))
            has_multiple_games = len(unique_games) > 1

            badge_w = 175 if has_multiple_games else 150

            # Horizontal clamping within canvas bounds
            bx1 = x_pos - (badge_w // 2)
            if bx1 < 12:
                bx1 = 12
            elif bx1 + badge_w > canvas_width - 12:
                bx1 = canvas_width - 12 - badge_w
            bx2 = bx1 + badge_w

            # Connecting stem line and axis dot
            stem_target_y = by2 if direction_up else by1
            self.canvas.create_line(x_pos, mid_y, x_pos, stem_target_y, fill="#555555", width=2)
            self.canvas.create_oval(x_pos - 4, mid_y - 4, x_pos + 4, mid_y + 4, fill="#E67E22", outline="")

            primary_game = unique_games[0]
            badge_border = "#F1C40F" if has_high_priority else GAME_THEME_COLORS.get(primary_game, "#5DADE2")

            tag_node = f"day_node_{days_from_today}"
            bg_color = "#3E505B" if self.active_day == days_from_today else "#2A2A2A"

            self.canvas.create_rectangle(
                bx1, by1, bx2, by2, fill=bg_color, outline=badge_border, width=2, tags=tag_node
            )

            # Game icon(s) inside the node badge
            if has_multiple_games:
                icon_1_x = bx1 + 24
                icon_2_x = bx1 + 46

                g1 = unique_games[0]
                if g1 in self.canvas_icons:
                    self.canvas.create_image(icon_1_x, node_y, image=self.canvas_icons[g1], tags=tag_node)
                else:
                    self.canvas.create_text(
                        icon_1_x,
                        node_y,
                        text=self.get_game_code(g1),
                        fill="white",
                        font=(self.font_family, 9, "bold"),
                        tags=tag_node,
                    )

                self.canvas.create_oval(
                    icon_2_x - 19, node_y - 19, icon_2_x + 19, node_y + 19, fill=bg_color, outline="", tags=tag_node
                )

                g2 = unique_games[1]
                if g2 in self.canvas_icons:
                    self.canvas.create_image(icon_2_x, node_y, image=self.canvas_icons[g2], tags=tag_node)
                else:
                    self.canvas.create_text(
                        icon_2_x,
                        node_y,
                        text=self.get_game_code(g2),
                        fill="white",
                        font=(self.font_family, 9, "bold"),
                        tags=tag_node,
                    )

                text_x = bx1 + 72
            else:
                icon_x = bx1 + 26
                g_name = unique_games[0]
                if g_name in self.canvas_icons:
                    self.canvas.create_image(icon_x, node_y, image=self.canvas_icons[g_name], tags=tag_node)
                else:
                    self.canvas.create_text(
                        icon_x,
                        node_y,
                        text=self.get_game_code(g_name),
                        fill="white",
                        font=(self.font_family, 9, "bold"),
                        tags=tag_node,
                    )
                text_x = bx1 + 52

            # Pill text labels
            days_text = "Today" if days_from_today == 0 else f"{days_from_today}d left"
            count_text = f"{event_count} Event" if event_count == 1 else f"{event_count} Events"
            if has_high_priority:
                count_text += " ⭐"

            self.canvas.create_text(
                text_x,
                node_y - 9,
                text=count_text,
                fill="white",
                font=(self.font_family, 10, "bold"),
                anchor="w",
                tags=tag_node,
            )
            self.canvas.create_text(
                text_x,
                node_y + 10,
                text=days_text,
                fill="#AAB7B8",
                font=(self.font_family, 9, "italic"),
                anchor="w",
                tags=tag_node,
            )

            self.canvas.tag_bind(tag_node, "<Button-1>", lambda e, d=days_from_today: self.toggle_day_popup(d))

        # Render expanded day card if a node is active
        if self.active_day is not None and self.active_day in grouped_events:
            d = self.active_day
            evs = grouped_events[d]
            idx = sorted_days.index(d) if d in sorted_days else 0
            x_pos = margin_x + int((d / total_days_range) * usable_width)
            up = idx % 2 == 0

            raw_node_y = mid_y - 65 if up else mid_y + 65
            node_y = max(min_y_limit, min(max_y_limit, raw_node_y))

            has_mult = len(list(dict.fromkeys(ev[1] for ev in evs))) > 1
            bw = 175 if has_mult else 150
            self.render_popup_card(d, evs, x_pos, node_y, up, bw, badge_h)

    def toggle_day_popup(self, day):
        """Toggles the expanded event list card for a clicked timeline day."""
        self.active_day = None if self.active_day == day else day
        self.draw_timeline()

    def render_popup_card(self, day, events, x_pos, node_y, direction_up, badge_w, badge_h):
        """Draws a floating card listing all events expiring on the selected day."""
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()

        card_w = 280
        row_h = 40
        header_h = 36
        card_h = header_h + (len(events) * row_h) + 12

        # Horizontal positioning with margins
        cx1 = x_pos - (card_w // 2)
        if cx1 < 12:
            cx1 = 12
        if cx1 + card_w > canvas_w - 12:
            cx1 = canvas_w - card_w - 12

        # Vertical positioning outside the node pill
        padding_from_badge = 12
        if direction_up:
            cy2 = node_y - (badge_h // 2) - padding_from_badge
            cy1 = cy2 - card_h
            if cy1 < 10:
                cy1 = node_y + (badge_h // 2) + padding_from_badge
                cy2 = cy1 + card_h
        else:
            cy1 = node_y + (badge_h // 2) + padding_from_badge
            cy2 = cy1 + card_h
            if cy2 > canvas_h - 10:
                cy2 = node_y - (badge_h // 2) - padding_from_badge
                cy1 = cy2 - card_h

        cx2 = cx1 + card_w

        # Card background and header
        self.canvas.create_rectangle(cx1, cy1, cx2, cy2, fill="#181818", outline="#5DADE2", width=2, tags="popup_card")
        self.canvas.create_rectangle(
            cx1, cy1, cx2, cy1 + header_h, fill="#252525", outline="#333333", width=1, tags="popup_card"
        )

        day_str = "TODAY" if day == 0 else f"In {day}d"
        self.canvas.create_text(
            cx1 + 12,
            cy1 + (header_h // 2),
            text=f"📅 Events ({day_str}) - {len(events)}",
            fill="#5DADE2",
            font=(self.font_family, 11, "bold"),
            anchor="w",
            tags="popup_card",
        )

        # Close button [✖]
        close_tag = "popup_close_btn"
        self.canvas.create_text(
            cx2 - 15,
            cy1 + (header_h // 2),
            text="✖",
            fill="#E74C3C",
            font=(self.font_family, 12, "bold"),
            tags=(close_tag, "popup_card"),
        )
        self.canvas.tag_bind(close_tag, "<Button-1>", lambda e: self.toggle_day_popup(day))

        # Individual event rows
        status_cols = {"To Do": "#7F8C8D", "In Progress": "#E67E22", "Done": "#2ECC71"}
        for i, ev in enumerate(events):
            ev_id, game_name, event_name, start_date, end_date, status, priority = ev
            ry1 = cy1 + header_h + (i * row_h) + 6
            ry2 = ry1 + row_h - 4

            row_tag = f"ev_row_{ev_id}"
            self.canvas.create_rectangle(
                cx1 + 6, ry1, cx2 - 6, ry2, fill="#242424", outline="#3A3A3A", width=1, tags=(row_tag, "popup_card")
            )

            rx = cx1 + 24
            if game_name in self.canvas_icons:
                self.canvas.create_image(rx, ry1 + 17, image=self.canvas_icons[game_name], tags=(row_tag, "popup_card"))
            else:
                game_col = GAME_THEME_COLORS.get(game_name, "#5DADE2")
                self.canvas.create_oval(
                    rx - 8, ry1 + 9, rx + 8, ry1 + 25, fill=game_col, outline="", tags=(row_tag, "popup_card")
                )

            title_disp = event_name if len(event_name) <= 16 else event_name[:14] + "..."
            if priority == "High":
                title_disp = "⭐ " + title_disp

            self.canvas.create_text(
                cx1 + 46,
                ry1 + 11,
                text=title_disp,
                fill="white",
                font=(self.font_family, 10, "bold"),
                anchor="w",
                tags=(row_tag, "popup_card"),
            )

            s_col = status_cols.get(status, "#7F8C8D")
            self.canvas.create_text(
                cx1 + 46,
                ry1 + 26,
                text=f"{game_name} • {status}",
                fill=s_col,
                font=(self.font_family, 8),
                anchor="w",
                tags=(row_tag, "popup_card"),
            )

            self.canvas.create_text(
                cx2 - 18,
                ry1 + 17,
                text="➔",
                fill="#3498DB",
                font=(self.font_family, 12, "bold"),
                tags=(row_tag, "popup_card"),
            )
            self.canvas.tag_bind(row_tag, "<Button-1>", lambda e, data=ev: self.open_details_fn(data))