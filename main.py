"""SDG Quest — Flet edition, full rebuild.

Sidebar-navigated app: Login -> Basic Details (onboarding) -> Dashboard, with
SDGs / Missions / Achievements / Inventory / Statistics / Leaderboard /
Recent Activity / Settings pages, an XP + coins + avatar economy, and the
same pluggable Ollama-backed AI framework (ai_service.py) for AI Challenge
and Field Reflection modes.

Run with:
    pip install -r requirements.txt
    flet run main.py
"""

import re
from datetime import date, timedelta

import flet as ft
import flet_charts as fch

import ai_service
import storage
from sdg_data import (
    ACHIEVEMENT_CATEGORIES, ACHIEVEMENTS, AVATARS, RANKS, SDGS,
    avatar_by_id, check_new_badges, level_number, rank_for,
)
from ui_kit import (
    AMBER, BORDER_LINE, CORAL, INK, MUTED, PANEL, PANEL_2, SIDEBAR, TEAL, VOID,
    achievement_card, activity_row, avatar_widget, card, flat_button,
    inventory_item_card, leaderboard_row, mission_card, option_button,
    progress_ring, rank_bar, section_label, set_button_enabled,
    set_option_state, sidebar_nav_item, stat_card,
)

NAV_ITEMS = [
    ("dashboard", "🏠", "Home"),
    ("sdgs", "🌐", "SDGs"),
    ("missions", "🎯", "Missions"),
    ("achievements", "🏆", "Achievements"),
    ("inventory", "🎒", "Inventory"),
    ("statistics", "📈", "Statistics"),
    ("leaderboard", "🥇", "Leaderboard"),
    ("activity", "📄", "Recent Activity"),
    ("settings", "⚙️", "Settings"),
]


def sanitize_username(raw):
    raw = raw.strip().lower()
    return re.sub(r"[^a-z0-9_\-]", "", raw)[:24]


def relative_day(date_str):
    if not date_str:
        return ""
    today = date.today()
    try:
        d = date.fromisoformat(date_str)
    except Exception:
        return date_str
    if d == today:
        return "Today"
    if d == today - timedelta(days=1):
        return "Yesterday"
    return date_str


class SDGQuestApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.profile = None
        self.current_nav = "dashboard"

        self.current_goal = None
        self.quiz_index = 0
        self.quiz_score = 0
        self.answered = False
        self.selected = None
        self.ai_question = None

        page.title = "SDG Quest"
        page.bgcolor = VOID
        page.theme_mode = ft.ThemeMode.DARK
        page.padding = 0
        page.window.width = 1180
        page.window.height = 800
        page.window.min_width = 420
        page.window.min_height = 640
        page.scroll = None

        self.go_login()

    # ---- low-level navigation -------------------------------------------------

    def set_view(self, control):
        self.page.controls.clear()
        self.page.controls.append(control)
        self.page.update()

    def navigate(self, key):
        self.current_nav = key
        {
            "dashboard": self.go_dashboard,
            "sdgs": self.go_sdgs,
            "missions": self.go_missions,
            "achievements": self.go_achievements,
            "inventory": self.go_inventory,
            "statistics": self.go_statistics,
            "leaderboard": self.go_leaderboard,
            "activity": self.go_activity,
            "settings": self.go_settings,
        }[key]()

    # ---- shell: sidebar + header ------------------------------------------

    def _sidebar(self):
        avatar = avatar_by_id(self.profile["avatar"])
        nav_col = ft.Column(
            controls=[
                sidebar_nav_item(icon, label, key == self.current_nav,
                                  lambda k=key: self.navigate(k))
                for key, icon, label in NAV_ITEMS
            ],
            spacing=4,
        )
        current, _ = rank_for(self.profile["xp"])
        mini_profile = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(controls=[avatar_widget(avatar, size=40),
                                      ft.Column(controls=[
                                          ft.Text(f"Level {level_number(self.profile['xp'])}", size=12,
                                                   weight=ft.FontWeight.BOLD, color=INK),
                                          ft.Text(current["name"], size=10, color=MUTED),
                                      ], spacing=0)], spacing=10),
                    ft.ProgressBar(value=min(1.0, self.profile["xp"] / 600), color=AMBER,
                                   bgcolor=PANEL_2, bar_height=6),
                ],
                spacing=8,
            ),
            bgcolor=PANEL, border=ft.Border.all(1, BORDER_LINE), border_radius=12, padding=12,
        )
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(controls=[ft.Text("🧭", size=24), ft.Text("SDG Quest", size=17,
                                     weight=ft.FontWeight.BOLD, color=INK)], spacing=8),
                    ft.Container(height=10),
                    nav_col,
                    ft.Container(expand=True),
                    mini_profile,
                ],
                spacing=6,
                expand=True,
            ),
            width=230,
            bgcolor=SIDEBAR,
            padding=16,
        )

    def _header(self):
        avatar = avatar_by_id(self.profile["avatar"])
        current, _ = rank_for(self.profile["xp"])
        name = self.profile.get("full_name") or self.profile["username"]
        return ft.Container(
            content=ft.Row(
                controls=[
                    avatar_widget(avatar, size=52),
                    ft.Column(
                        controls=[
                            ft.Text(f"Hello, {name}!", size=18, weight=ft.FontWeight.BOLD, color=INK),
                            ft.Container(
                                content=ft.Text(f"Level {level_number(self.profile['xp'])} {current['name']}",
                                                 size=11, color="#0B0E1C", weight=ft.FontWeight.BOLD),
                                bgcolor=TEAL, border_radius=20,
                                padding=ft.Padding.symmetric(vertical=4, horizontal=10),
                            ),
                        ],
                        spacing=4,
                    ),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text("🔔", size=18),
                        bgcolor=PANEL_2, border_radius=10, padding=12,
                        on_click=lambda e: None, ink=True,
                    ),
                    ft.Container(
                        content=ft.Text("⚙️", size=18),
                        bgcolor=PANEL_2, border_radius=10, padding=12,
                        on_click=lambda e: self.navigate("settings"), ink=True,
                    ),
                ],
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(vertical=18, horizontal=26),
        )

    def _shell(self, content):
        body = ft.Column(
            controls=[
                self._header(),
                ft.Container(
                    content=ft.Column(controls=[content], scroll=ft.ScrollMode.AUTO, expand=True),
                    padding=ft.Padding.only(left=26, right=26, bottom=26),
                    expand=True,
                ),
            ],
            spacing=0,
            expand=True,
        )
        layout = ft.Row(
            controls=[self._sidebar(), ft.VerticalDivider(width=1, color=BORDER_LINE), body],
            spacing=0,
            expand=True,
        )
        self.set_view(layout)

    def show_badge_popups(self, achievements):
        if not achievements:
            return
        a = achievements[0]
        rest = achievements[1:]

        def close_and_continue(e):
            self.page.pop_dialog()
            self.show_badge_popups(rest)

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=PANEL,
            content=ft.Container(
                width=300,
                content=ft.Column(
                    controls=[
                        ft.Text(a["icon"], size=40, text_align=ft.TextAlign.CENTER),
                        ft.Text("Badge earned", size=19, weight=ft.FontWeight.BOLD,
                                color=INK, text_align=ft.TextAlign.CENTER),
                        ft.Text(a["name"], color=MUTED, size=13, text_align=ft.TextAlign.CENTER),
                        ft.Text("+50 coins", color=AMBER, size=12.5, text_align=ft.TextAlign.CENTER),
                        flat_button("Nice", on_click=close_and_continue, height=44),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    tight=True,
                ),
            ),
        )
        self.page.show_dialog(dialog)

    def award_and_check_badges(self):
        earned = check_new_badges(self.profile)
        for a in earned:
            self.profile["rewards_collected"] = self.profile.get("rewards_collected", 0) + 1
            storage.record_activity(self.profile, f"Unlocked badge: {a['name']} (+50 coins)")
        storage.save_profile(self.profile)
        self.show_badge_popups(earned)

    def show_error_popup(self, title, message):
        def close(e):
            self.page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True, bgcolor=PANEL, title=ft.Text(title, color=INK),
            content=ft.Container(width=340, content=ft.Text(message, color=INK, size=13)),
            actions=[flat_button("OK", on_click=close, height=40, width=80)],
        )
        self.page.show_dialog(dialog)

    def _back_button(self, on_click):
        return ft.TextButton(
            content=ft.Text("\u2190 Back", color=MUTED, size=12.5),
            on_click=lambda e: on_click(),
        )

    # ---- LOGIN ---------------------------------------------------------------

    def go_login(self):
        username_input = ft.TextField(
            hint_text="e.g. river_walker", bgcolor=PANEL_2, color=INK,
            border_color="#2A3060", cursor_color=AMBER, height=48,
        )
        error_text = ft.Text("", color=CORAL, size=12)

        ai_on = ai_service.ai_available()
        ai_status = ft.Text(
            "AI features: Enabled (Ollama detected)" if ai_on
            else "AI features: Off — start Ollama (ollama serve) to enable AI questions & grading",
            color=TEAL if ai_on else MUTED, size=10.5, text_align=ft.TextAlign.CENTER,
        )

        def do_login(e):
            username = sanitize_username(username_input.value or "")
            if not username:
                error_text.value = "Enter a field name using letters, numbers, - or _."
                self.page.update()
                return
            self.profile = storage.load_profile(username)
            storage.save_profile(self.profile)
            if self.profile.get("onboarded"):
                self.navigate("dashboard")
            else:
                self.go_onboarding()

        username_input.on_submit = do_login

        login_card = card(
            [
                ft.Text("\U0001F9ED", size=38, text_align=ft.TextAlign.CENTER),
                ft.Text("SDG Quest", size=26, weight=ft.FontWeight.BOLD, color=INK,
                        text_align=ft.TextAlign.CENTER),
                ft.Text(
                    "A field log for changemakers. Answer real-world challenges across "
                    "all 17 Global Goals, earn XP, and rank up.",
                    color=MUTED, size=12.5, text_align=ft.TextAlign.CENTER,
                ),
                ft.Text("FIELD NAME", color=MUTED, size=11, weight=ft.FontWeight.BOLD),
                username_input,
                error_text,
                flat_button("Enter the field", on_click=do_login, height=46),
                ai_status,
            ],
            width=420,
        )
        view = ft.Container(content=login_card, alignment=ft.Alignment.CENTER, expand=True,
                             bgcolor=VOID, padding=24)
        self.set_view(view)

    # ---- ONBOARDING: Basic Details -----------------------------------------

    def go_onboarding(self, selected_avatar_id=None):
        selected_avatar_id = selected_avatar_id or self.profile.get("avatar", "eco")

        name_input = ft.TextField(value=self.profile.get("full_name", ""), hint_text="Enter your full name",
                                   bgcolor=PANEL_2, color=INK, border_color="#2A3060", cursor_color=AMBER,
                                   height=48)
        email_input = ft.TextField(value=self.profile.get("email", ""), hint_text="Enter your email address",
                                    bgcolor=PANEL_2, color=INK, border_color="#2A3060", cursor_color=AMBER,
                                    height=48)
        age_dropdown = ft.Dropdown(
            value=self.profile.get("age") or None,
            hint_text="Select your age range",
            options=[ft.dropdown.Option(a) for a in ["Under 13", "13-17", "18-24", "25-34", "35-44", "45+"]],
            bgcolor=PANEL_2, color=INK, border_color="#2A3060", height=48,
        )
        error_text = ft.Text("", color=CORAL, size=12)

        def pick_avatar(avatar_id):
            self.go_onboarding(selected_avatar_id=avatar_id)

        avatar_tiles = []
        for a in AVATARS:
            selected = a["id"] == selected_avatar_id
            avatar_tiles.append(
                ft.Container(
                    content=ft.Column(
                        controls=[avatar_widget(a, size=70), ft.Text(a["name"], size=11, color=INK,
                                                                       text_align=ft.TextAlign.CENTER)],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=8,
                    ),
                    bgcolor=PANEL_2 if selected else PANEL,
                    border=ft.Border.all(2 if selected else 1, AMBER if selected else BORDER_LINE),
                    border_radius=14, padding=14, width=130,
                    on_click=lambda e, aid=a["id"]: pick_avatar(aid), ink=True,
                )
            )

        def do_continue(e):
            full_name = (name_input.value or "").strip()
            if not full_name:
                error_text.value = "Enter your full name to continue."
                self.page.update()
                return
            self.profile["full_name"] = full_name
            self.profile["email"] = (email_input.value or "").strip()
            self.profile["age"] = age_dropdown.value or ""
            self.profile["avatar"] = selected_avatar_id
            self.profile["onboarded"] = True
            storage.save_profile(self.profile)
            self.navigate("dashboard")

        content = ft.Column(
            controls=[
                ft.Text("\U0001F9ED", size=42, text_align=ft.TextAlign.CENTER),
                ft.Text("Basic Details", size=28, weight=ft.FontWeight.BOLD, color=INK,
                        text_align=ft.TextAlign.CENTER),
                ft.Text("Let's begin your journey.", size=13, color=MUTED, text_align=ft.TextAlign.CENTER),
                ft.Container(height=10),
                ft.Text("FULL NAME", color=MUTED, size=11, weight=ft.FontWeight.BOLD),
                name_input,
                ft.Text("EMAIL ADDRESS", color=MUTED, size=11, weight=ft.FontWeight.BOLD),
                email_input,
                ft.Text("AGE", color=MUTED, size=11, weight=ft.FontWeight.BOLD),
                age_dropdown,
                ft.Container(height=6),
                ft.Text("CHOOSE YOUR GUARDIAN AVATAR", color=MUTED, size=11, weight=ft.FontWeight.BOLD,
                        text_align=ft.TextAlign.CENTER),
                ft.Row(controls=avatar_tiles, wrap=True, spacing=12, run_spacing=12,
                       alignment=ft.MainAxisAlignment.CENTER),
                error_text,
                flat_button("Continue \u2192", on_click=do_continue, height=48),
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        wrapper = card([content], width=640, padding=32)
        view = ft.Container(content=ft.Column(controls=[wrapper], scroll=ft.ScrollMode.AUTO,
                                               horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                             alignment=ft.Alignment.CENTER, expand=True, bgcolor=VOID, padding=24)
        self.set_view(view)

    # ---- DASHBOARD -------------------------------------------------------

    def go_dashboard(self):
        current, nxt = rank_for(self.profile["xp"])
        level = level_number(self.profile["xp"])
        rank_card = card([rank_bar(self.profile["xp"], current, nxt, level)])

        all_rows = storage.load_leaderboard(limit=10_000)
        position = next((i + 1 for i, r in enumerate(all_rows) if r["username"] == self.profile["username"]),
                         len(all_rows))
        leaderboard_card = card(
            [
                ft.Text("Your Leaderboard Rank", size=13, color=MUTED),
                ft.Text(f"#{position}", size=30, weight=ft.FontWeight.BOLD, color=AMBER),
                ft.Text("Keep climbing the ranks!", size=11, color=TEAL),
            ],
            width=220,
        )

        incomplete = [g for g in SDGS if str(g["id"]) not in self.profile["completed"]]
        daily_goal = incomplete[0] if incomplete else SDGS[0]
        ai_goal = incomplete[1] if len(incomplete) > 1 else daily_goal

        daily_card = card(
            [
                ft.Text("\U0001F3AF Daily Mission", size=15, weight=ft.FontWeight.BOLD, color=TEAL),
                ft.Text(daily_goal["name"], size=17, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text(f"{daily_goal['emoji']} Complete the Classic Quiz for this goal.",
                        size=11.5, color=MUTED),
                flat_button("Start Mission \u2192", bgcolor=TEAL, color="#06231F",
                            on_click=lambda e: self.open_mission_menu(daily_goal["id"]), height=42),
            ],
            border_color=TEAL,
        )

        ai_on = ai_service.ai_available()
        ai_card = card(
            [
                ft.Text("\U0001F916 AI Recommended Quiz", size=15, weight=ft.FontWeight.BOLD, color="#3E9BE8"),
                ft.Text(ai_goal["name"], size=17, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Your local model has a fresh question ready for this topic.",
                        size=11.5, color=MUTED),
                flat_button("Start AI Quiz \u2192" if ai_on else "Requires Ollama running",
                            bgcolor="#3E9BE8" if ai_on else None, color="#08182B",
                            disabled=not ai_on,
                            on_click=lambda e: self.start_ai_quiz(ai_goal), height=42),
            ],
            border_color="#3E9BE8",
        )

        chips = []
        for goal in SDGS:
            done_info = self.profile["completed"].get(str(goal["id"]))
            pct = round(done_info["score"] / done_info["total"] * 100) if done_info else 0
            chips.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(f"{goal['id']}", size=10, color=goal["color"], weight=ft.FontWeight.BOLD),
                            ft.Text(goal["emoji"], size=16),
                            ft.Text(f"{pct}%", size=11, color=INK, weight=ft.FontWeight.BOLD),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2,
                    ),
                    bgcolor=PANEL, border=ft.Border.all(1, goal["color"]), border_radius=10,
                    padding=8, width=64,
                    on_click=lambda e, gid=goal["id"]: self.open_mission_menu(gid), ink=True,
                )
            )

        content = ft.Column(
            controls=[
                ft.Row(controls=[rank_card, leaderboard_card], spacing=16),
                ft.Row(controls=[daily_card, ai_card], spacing=16, wrap=True),
                section_label("SDG Progress", f"{len(self.profile['completed'])} / 17 goals"),
                ft.Row(controls=chips, wrap=True, spacing=8, run_spacing=8),
            ],
            spacing=16,
        )
        self._shell(content)

    # ---- SDGs PAGE ---------------------------------------------------------

    def go_sdgs(self):
        completed = self.profile["completed"]
        scores = [v["score"] / v["total"] * 100 for v in completed.values()]
        best_goal = None
        best_pct = -1
        for goal in SDGS:
            v = completed.get(str(goal["id"]))
            if v:
                pct = v["score"] / v["total"] * 100
                if pct > best_pct:
                    best_pct = pct
                    best_goal = goal
        overall_pct = round(sum(scores) / 17) if scores else 0
        incomplete = [g for g in SDGS if str(g["id"]) not in completed]
        next_goal = incomplete[0] if incomplete else None

        stats_row = ft.Row(
            controls=[
                stat_card("\u2705", "SDGs Completed", f"{len(completed)} / 17", width=210),
                stat_card("\U0001F3C6", "Best SDG",
                          f"{round(best_pct)}%" if best_goal else "\u2014",
                          sub=best_goal["name"] if best_goal else "Complete a mission first",
                          accent=TEAL, width=210),
                stat_card("\u2728", "Next Recommended",
                          next_goal["name"] if next_goal else "All done!",
                          accent="#3E9BE8", width=210),
                stat_card("\u2600\ufe0f", "Overall Completion", f"{overall_pct}%", accent=AMBER, width=210),
            ],
            spacing=14, wrap=True,
        )

        grid = ft.Row(
            controls=[
                mission_card(goal, completed.get(str(goal["id"])), self.open_mission_menu)
                for goal in SDGS
            ],
            wrap=True, spacing=12, run_spacing=12,
        )

        content = ft.Column(
            controls=[
                ft.Text("Sustainable Development Goals", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Track your progress across all 17 goals.", size=12.5, color=MUTED),
                stats_row,
                section_label("All 17 Goals"),
                grid,
            ],
            spacing=16,
        )
        self._shell(content)

    # ---- MISSIONS PAGE ------------------------------------------------------

    def go_missions(self):
        ai_on = ai_service.ai_available()
        rows = []
        for goal in SDGS:
            done_info = self.profile["completed"].get(str(goal["id"]))
            status = (f"\u2713 {done_info['score']}/{done_info['total']}" if done_info else "Not started")
            rows.append(
                card(
                    [
                        ft.Row(
                            controls=[
                                ft.Text(goal["emoji"], size=20),
                                ft.Column(
                                    controls=[
                                        ft.Text(f"GOAL {goal['id']:02d} \u00b7 {goal['name']}", size=13,
                                                 weight=ft.FontWeight.BOLD, color=INK),
                                        ft.Text(status, size=10.5,
                                                color=TEAL if done_info else MUTED),
                                    ],
                                    spacing=2, expand=True,
                                ),
                                flat_button("Classic", height=38, width=100, size=12,
                                            on_click=lambda e, g=goal: self.start_classic_quiz(g)),
                                flat_button("AI Quiz", bgcolor="#3E9BE8", color="#08182B", height=38,
                                            width=100, size=12, disabled=not ai_on,
                                            on_click=lambda e, g=goal: self.start_ai_quiz(g)),
                                flat_button("Reflect", bgcolor="#8B7CF6", color="#170F33", height=38,
                                            width=100, size=12, disabled=not ai_on,
                                            on_click=lambda e, g=goal: self.start_reflection(g)),
                            ],
                            spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ],
                    border_color=goal["color"],
                )
            )
        content = ft.Column(
            controls=[
                ft.Text("Missions", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Pick a mode for any goal \u2014 Classic works offline, AI Quiz and Reflect need Ollama.",
                        size=12.5, color=MUTED),
                *rows,
            ],
            spacing=12,
        )
        self._shell(content)

    # ---- ACHIEVEMENTS PAGE --------------------------------------------------

    def _achievement_progress_text(self, ach):
        p = self.profile
        pid = ach["id"]
        if pid in ("halfway",):
            return f"{len(p['completed'])}/9 SDGs"
        if pid == "full_world":
            return f"{len(p['completed'])}/17 SDGs"
        if pid == "sdg_explorer":
            return f"{min(len(p['completed']), 5)}/5 SDGs"
        if pid == "mission_expert":
            return f"{min(len(p['completed']), 10)}/10 missions"
        if pid == "streak":
            return f"{p.get('best_streak', 0)}/5 correct streak"
        if pid == "ai_explorer":
            return f"{min(p.get('ai_questions_answered', 0), 1)}/1"
        if pid == "ai_regular":
            return f"{min(p.get('ai_questions_answered', 0), 10)}/10"
        if pid == "reflective_thinker":
            return f"{min(p.get('good_reflections', 0), 3)}/3"
        if pid == "high_scorer":
            return f"{min(p.get('xp', 0), 500)}/500 XP"
        if pid == "quiz_genius":
            return f"{min(p.get('total_correct', 0), 20)}/20 correct"
        if pid == "daily_3":
            return f"{min(p.get('login_streak', 0), 3)}/3 days"
        if pid == "daily_7":
            return f"{min(p.get('login_streak', 0), 7)}/7 days"
        if pid == "collector":
            return f"{min(p.get('rewards_collected', 0), 5)}/5 rewards"
        if pid == "sustainability_master":
            return f"{min(p.get('xp', 0), 600)}/600 XP"
        return None

    def go_achievements(self):
        badges = self.profile["badges"]
        cat_counts = {}
        for cat in ACHIEVEMENT_CATEGORIES:
            total = sum(1 for a in ACHIEVEMENTS if a["category"] == cat)
            unlocked = sum(1 for a in ACHIEVEMENTS if a["category"] == cat and a["id"] in badges)
            cat_counts[cat] = (unlocked, total)

        stats_row = ft.Row(
            controls=[
                stat_card("\U0001F3C5", "Total Achievements", f"{len(badges)} / {len(ACHIEVEMENTS)}", width=210),
                stat_card("\U0001F31F", "Achievement Points", f"{len(badges) * 50}", accent=TEAL, width=210),
                stat_card("\U0001F525", "Login Streak", f"{self.profile.get('login_streak', 0)} days",
                          accent=CORAL, width=210),
            ],
            spacing=14, wrap=True,
        )

        cat_row = ft.Row(
            controls=[
                stat_card("", cat, f"{u}/{t}", width=150, accent=AMBER)
                for cat, (u, t) in cat_counts.items()
            ],
            spacing=10, wrap=True,
        )

        next_ach = next((a for a in ACHIEVEMENTS if a["id"] not in badges), None)
        next_panel = None
        if next_ach:
            next_panel = card(
                [
                    ft.Text("Next Achievement", size=12, color=MUTED),
                    ft.Row(controls=[ft.Text(next_ach["icon"], size=26),
                                      ft.Column(controls=[
                                          ft.Text(next_ach["name"], size=15, weight=ft.FontWeight.BOLD, color=INK),
                                          ft.Text(next_ach["desc"], size=11, color=MUTED),
                                          ft.Text(self._achievement_progress_text(next_ach) or "", size=11,
                                                  color=AMBER),
                                      ], spacing=2)], spacing=12),
                ],
                border_color=AMBER, width=340,
            )

        grid_cards = [
            achievement_card(a, a["id"] in badges, self._achievement_progress_text(a))
            for a in ACHIEVEMENTS
        ]

        content = ft.Column(
            controls=[
                ft.Text("\U0001F3C6 Achievements", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Celebrate your progress and unlock new milestones!", size=12.5, color=MUTED),
                stats_row,
                section_label("Achievement Categories"),
                cat_row,
                ft.Row(controls=[c for c in [next_panel] if c], spacing=14),
                section_label("All Achievements"),
                ft.Row(controls=grid_cards, wrap=True, spacing=12, run_spacing=12),
            ],
            spacing=16,
        )
        self._shell(content)

    # ---- INVENTORY PAGE -----------------------------------------------------

    def go_inventory(self):
        p = self.profile
        unlocked_avatars = [a for i, a in enumerate(AVATARS) if p["xp"] >= RANKS[i]["min"]]

        stats_row = ft.Row(
            controls=[
                stat_card("\U0001F4B0", "Total Coins", p.get("coins", 0), width=200),
                stat_card("\U0001F381", "Rewards Collected", p.get("rewards_collected", 0),
                          accent=TEAL, width=200),
                stat_card("\U0001F3C5", "Badges Unlocked", len(p["badges"]), accent=AMBER, width=200),
                stat_card("\U0001F464", "Avatars Unlocked", f"{len(unlocked_avatars)} / {len(AVATARS)}",
                          accent="#3E9BE8", width=200),
            ],
            spacing=14, wrap=True,
        )

        avatar_items = []
        for i, a in enumerate(AVATARS):
            is_unlocked = a in unlocked_avatars
            rarity = "legendary" if i == len(AVATARS) - 1 else ("epic" if i >= 3 else "rare")
            avatar_items.append(
                inventory_item_card(a["emoji"], a["name"], "Avatar" + ("" if is_unlocked else " (locked)"),
                                    rarity if is_unlocked else "common")
            )

        badge_items = [
            inventory_item_card(a["icon"], a["name"], "Badge", "epic")
            for a in ACHIEVEMENTS if a["id"] in p["badges"]
        ]

        recent = p.get("activity_log", [])[:5]
        recent_rows = [activity_row(item["text"], relative_day(item["ts"])) for item in recent]
        if not recent_rows:
            recent_rows = [ft.Text("Play a mission to start collecting items!", color=MUTED,
                                    italic=True, size=12)]

        content = ft.Column(
            controls=[
                ft.Text("\U0001F392 Inventory", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Your collection of avatars, badges, and rewards.", size=12.5, color=MUTED),
                stats_row,
                section_label("Avatars"),
                ft.Row(controls=avatar_items, wrap=True, spacing=12, run_spacing=12),
                section_label("Badges", f"{len(badge_items)} collected"),
                (ft.Row(controls=badge_items, wrap=True, spacing=12, run_spacing=12) if badge_items
                 else ft.Text("No badges yet \u2014 complete a mission to earn your first.",
                               color=MUTED, italic=True, size=12)),
                section_label("Recently Obtained"),
                *recent_rows,
            ],
            spacing=16,
        )
        self._shell(content)

    # ---- STATISTICS PAGE ----------------------------------------------------

    def go_statistics(self):
        history = self.profile.get("xp_history", [])

        if len(history) >= 2:
            points = [fch.LineChartDataPoint(x=i, y=h["xp"]) for i, h in enumerate(history)]
            series = fch.LineChartData(points=points, curved=True, color=AMBER, stroke_width=3,
                                        below_line_bgcolor="#2A2210")
            max_y = max(h["xp"] for h in history) + 20
            chart = fch.LineChart(data_series=[series], min_y=0, max_y=max_y, min_x=0,
                                   max_x=max(1, len(history) - 1), height=280,
                                   bgcolor=PANEL, border=ft.Border.all(1, BORDER_LINE))
            first_xp = history[0]["xp"]
            last_xp = history[-1]["xp"]
            improvement = round(((last_xp - first_xp) / first_xp) * 100) if first_xp else 0
        else:
            chart = ft.Container(
                content=ft.Text("Play across a few days to see your XP trend here.",
                                 color=MUTED, italic=True, size=13),
                height=280, alignment=ft.Alignment.CENTER,
            )
            improvement = 0

        attempts = self.profile.get("total_attempts", 0)
        correct = self.profile.get("total_correct", 0)
        accuracy = round(correct / attempts * 100) if attempts else 0

        stats_row = ft.Row(
            controls=[
                stat_card("\U0001F4C8", "Overall Improvement", f"{improvement:+d}%",
                          sub="Since your first session", accent=TEAL, width=250),
                stat_card("\U0001F3AF", "Accuracy", f"{accuracy}%",
                          sub=f"{correct} correct of {attempts} answered", accent="#3E9BE8", width=250),
                stat_card("\U0001F525", "Login Streak", f"{self.profile.get('login_streak', 0)} days",
                          accent=CORAL, width=250),
            ],
            spacing=14, wrap=True,
        )

        content = ft.Column(
            controls=[
                ft.Text("\U0001F4C8 Statistics", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Track your learning progress over time.", size=12.5, color=MUTED),
                card([ft.Text("Progress Over Time (XP)", size=14, weight=ft.FontWeight.BOLD, color=INK),
                      chart]),
                stats_row,
            ],
            spacing=16,
        )
        self._shell(content)

    # ---- LEADERBOARD PAGE ---------------------------------------------------

    def go_leaderboard(self):
        rows = storage.load_leaderboard(limit=100)
        widgets = []
        if not rows:
            widgets.append(ft.Text("No scores logged yet \u2014 be the first!", color=MUTED,
                                    italic=True, size=12))
        else:
            for i, row in enumerate(rows):
                you = row["username"] == self.profile["username"]
                widgets.append(leaderboard_row(dict(row, rank_index=i + 1), you))

        content = ft.Column(
            controls=[
                ft.Text("\U0001F947 Leaderboard", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("See how you stack up against other field agents.", size=12.5, color=MUTED),
                *widgets,
            ],
            spacing=10,
        )
        self._shell(content)

    # ---- RECENT ACTIVITY PAGE -----------------------------------------------

    def go_activity(self):
        log = self.profile.get("activity_log", [])
        if log:
            rows = [activity_row(item["text"], relative_day(item["ts"])) for item in log]
        else:
            rows = [ft.Text("Nothing here yet \u2014 go complete a mission!", color=MUTED,
                             italic=True, size=12)]

        content = ft.Column(
            controls=[
                ft.Text("\U0001F4C4 Recent Activity", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("A log of your recent XP, coins, and badges.", size=12.5, color=MUTED),
                *rows,
            ],
            spacing=10,
        )
        self._shell(content)

    # ---- SETTINGS PAGE -------------------------------------------------------

    def go_settings(self, selected_avatar_id=None):
        p = self.profile
        selected_avatar_id = selected_avatar_id or p.get("avatar", "eco")

        name_input = ft.TextField(value=p.get("full_name", ""), bgcolor=PANEL_2, color=INK,
                                   border_color="#2A3060", cursor_color=AMBER, height=46)
        email_input = ft.TextField(value=p.get("email", ""), bgcolor=PANEL_2, color=INK,
                                    border_color="#2A3060", cursor_color=AMBER, height=46)
        saved_text = ft.Text("", color=TEAL, size=12)

        def pick_avatar(avatar_id):
            self.go_settings(selected_avatar_id=avatar_id)

        unlocked_ids = {a["id"] for i, a in enumerate(AVATARS) if p["xp"] >= RANKS[i]["min"]}
        avatar_tiles = []
        for a in AVATARS:
            selected = a["id"] == selected_avatar_id
            is_unlocked = a["id"] in unlocked_ids
            avatar_tiles.append(
                ft.Container(
                    content=ft.Column(
                        controls=[avatar_widget(a, size=60),
                                  ft.Text(a["name"], size=10, color=INK if is_unlocked else MUTED,
                                          text_align=ft.TextAlign.CENTER)],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6,
                    ),
                    bgcolor=PANEL_2 if selected else PANEL,
                    border=ft.Border.all(2 if selected else 1, AMBER if selected else BORDER_LINE),
                    border_radius=12, padding=10, width=110,
                    opacity=1.0 if is_unlocked else 0.4,
                    on_click=(lambda e, aid=a["id"]: pick_avatar(aid)) if is_unlocked else None,
                    ink=is_unlocked,
                )
            )

        def save(e):
            p["full_name"] = (name_input.value or "").strip()
            p["email"] = (email_input.value or "").strip()
            p["avatar"] = selected_avatar_id
            storage.save_profile(p)
            saved_text.value = "Saved!"
            self.page.update()

        def confirm_reset(e):
            def do_reset(e2):
                self.page.pop_dialog()
                username = self.profile["username"]
                fresh = storage.fresh_profile(username)
                fresh["onboarded"] = False
                self.profile = fresh
                storage.save_profile(self.profile)
                self.go_onboarding()

            def cancel(e2):
                self.page.pop_dialog()

            dialog = ft.AlertDialog(
                modal=True, bgcolor=PANEL,
                title=ft.Text("Reset all progress?", color=INK),
                content=ft.Text("This clears your XP, badges, coins, and completed missions. "
                                 "This can't be undone.", color=MUTED, size=12.5),
                actions=[
                    flat_button("Cancel", bgcolor=PANEL_2, color=INK, on_click=cancel, height=40, width=90),
                    flat_button("Reset", bgcolor=CORAL, color="#2B0805", on_click=do_reset,
                                height=40, width=90),
                ],
            )
            self.page.show_dialog(dialog)

        content = ft.Column(
            controls=[
                ft.Text("\u2699\ufe0f Settings", size=22, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Manage your profile and preferences.", size=12.5, color=MUTED),
                card(
                    [
                        ft.Text("FULL NAME", color=MUTED, size=11, weight=ft.FontWeight.BOLD),
                        name_input,
                        ft.Text("EMAIL ADDRESS", color=MUTED, size=11, weight=ft.FontWeight.BOLD),
                        email_input,
                        ft.Text("AVATAR", color=MUTED, size=11, weight=ft.FontWeight.BOLD),
                        ft.Row(controls=avatar_tiles, wrap=True, spacing=10, run_spacing=10),
                        ft.Text("Locked avatars unlock automatically as you gain XP and rank up.",
                                size=10.5, color=MUTED, italic=True),
                        ft.Row(controls=[flat_button("Save changes", on_click=save, height=44, width=160),
                                          saved_text]),
                    ],
                    width=640,
                ),
                card(
                    [
                        ft.Text("Danger zone", size=14, weight=ft.FontWeight.BOLD, color=CORAL),
                        ft.Text("Reset all progress for this field name.", size=12, color=MUTED),
                        flat_button("Reset progress", bgcolor=CORAL, color="#2B0805",
                                    on_click=confirm_reset, height=42, width=160),
                    ],
                    width=640, border_color=CORAL,
                ),
                flat_button("Switch field name", bgcolor=PANEL_2, color=INK, height=44, width=200,
                            on_click=lambda e: self.go_login()),
            ],
            spacing=16,
        )
        self._shell(content)

    # ---- MISSION MENU -------------------------------------------------------

    def open_mission_menu(self, goal_id):
        goal = next(g for g in SDGS if g["id"] == goal_id)
        self.current_goal = goal
        ai_on = ai_service.ai_available()

        def option_panel(title, subtitle, cta, on_click, enabled=True):
            btn = flat_button(cta, on_click=lambda e: on_click(), height=42)
            set_button_enabled(btn, enabled)
            return card([
                ft.Text(title, size=15.5, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text(subtitle, color=MUTED, size=12),
                btn,
            ])

        content = ft.Column(
            controls=[
                self._back_button(lambda: self.navigate(self.current_nav)),
                ft.Text(f"{goal['emoji']}  Goal {goal['id']:02d} \u00b7 {goal['name']}",
                        size=20, weight=ft.FontWeight.BOLD, color=INK),
                ft.Text("Choose how you'd like to tackle this goal.", color=MUTED, size=12.5),
                option_panel(
                    "Classic Quiz",
                    "Three fixed questions from the field guide. Works fully offline.",
                    "Start classic quiz", lambda: self.start_classic_quiz(goal),
                ),
                option_panel(
                    "AI Challenge",
                    "Your local model generates a fresh question on the spot, as many rounds as you like.",
                    "Start AI challenge" if ai_on else "Requires Ollama running",
                    lambda: self.start_ai_quiz(goal), enabled=ai_on,
                ),
                option_panel(
                    "Field Reflection",
                    "Write a short open-ended answer and have your local model grade it for thoughtfulness.",
                    "Start reflection" if ai_on else "Requires Ollama running",
                    lambda: self.start_reflection(goal), enabled=ai_on,
                ),
            ],
            spacing=14,
        )
        self._shell(content)

    # ---- CLASSIC QUIZ ------------------------------------------------------

    def start_classic_quiz(self, goal):
        self.current_goal = goal
        self.quiz_index = 0
        self.quiz_score = 0
        self.answered = False
        self.selected = None
        self.render_classic_quiz()

    def render_classic_quiz(self):
        goal = self.current_goal
        q = goal["questions"][self.quiz_index]
        total = len(goal["questions"])

        feedback_text = ft.Text("", color=MUTED, size=12.5)
        next_btn = flat_button(
            "Next question" if self.quiz_index < total - 1 else "Finish mission",
            height=42, width=170,
        )
        set_button_enabled(next_btn, False)
        next_btn.on_click = lambda e: self.next_classic_question()

        option_buttons = []

        def make_click(idx):
            def handler(e):
                if self.answered:
                    return
                self.answered = True
                self.selected = idx
                correct = idx == q["correct"]
                self.profile["total_attempts"] = self.profile.get("total_attempts", 0) + 1
                if correct:
                    self.quiz_score += 1
                    self.profile["streak"] += 1
                    self.profile["best_streak"] = max(self.profile["best_streak"], self.profile["streak"])
                    self.profile["xp"] += 10
                    self.profile["coins"] = self.profile.get("coins", 0) + 5
                    self.profile["total_correct"] = self.profile.get("total_correct", 0) + 1
                    feedback_text.value = "Correct — +10 XP, +5 coins"
                    feedback_text.color = TEAL
                else:
                    self.profile["streak"] = 0
                    feedback_text.value = "Not quite — the highlighted option was correct."
                    feedback_text.color = CORAL
                for j, b in enumerate(option_buttons):
                    b.disabled = True
                    if j == q["correct"]:
                        set_option_state(b, "correct")
                    elif j == idx:
                        set_option_state(b, "wrong")
                set_button_enabled(next_btn, True)
                self.page.update()
            return handler

        for i, opt in enumerate(q["options"]):
            btn = option_button(opt, on_click=make_click(i))
            option_buttons.append(btn)

        quiz_card = card(
            [
                ft.Row(
                    controls=[
                        ft.Text(f"GOAL {goal['id']:02d} \u00b7 {goal['name']}",
                                color=goal["color"], size=11.5, weight=ft.FontWeight.BOLD),
                        ft.Text(f"Q{self.quiz_index + 1} / {total}", color=MUTED, size=11.5),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Text(q["q"], size=16, weight=ft.FontWeight.BOLD, color=INK),
                *option_buttons,
                feedback_text,
                ft.Row(controls=[ft.Container(expand=True), next_btn]),
            ],
            width=560,
        )

        content = ft.Column(
            controls=[self._back_button(lambda: self.navigate(self.current_nav)), quiz_card],
            spacing=14,
        )
        self._shell(content)

    def next_classic_question(self):
        goal = self.current_goal
        total = len(goal["questions"])
        if self.quiz_index < total - 1:
            self.quiz_index += 1
            self.answered = False
            self.selected = None
            self.render_classic_quiz()
        else:
            perfect = self.quiz_score == total
            if perfect:
                self.profile["xp"] += 15
                self.profile["coins"] = self.profile.get("coins", 0) + 20
                self.profile["had_perfect"] = True
                self.profile["rewards_collected"] = self.profile.get("rewards_collected", 0) + 1
            self.profile["completed"][str(goal["id"])] = {"score": self.quiz_score, "total": total}
            storage.record_activity(
                self.profile,
                f"Completed {goal['name']} quiz: {self.quiz_score}/{total}" + (" (Perfect!)" if perfect else ""),
            )
            self.show_classic_result(perfect, total)

    def show_classic_result(self, perfect, total):
        goal = self.current_goal

        def finish(e):
            self.award_and_check_badges()
            self.navigate(self.current_nav if self.current_nav != "dashboard" else "dashboard")

        result_card = card(
            [
                ft.Text("\U0001F3C5" if perfect else goal["emoji"], size=40, text_align=ft.TextAlign.CENTER),
                ft.Text("Mission logged", size=22, weight=ft.FontWeight.BOLD, color=INK,
                        text_align=ft.TextAlign.CENTER),
                ft.Text(
                    f"You scored {self.quiz_score} / {total} on {goal['name']}."
                    + (" Perfect score — bonus XP & coins awarded!" if perfect else ""),
                    color=MUTED, size=13, text_align=ft.TextAlign.CENTER,
                ),
                flat_button("Return to field log", on_click=finish, height=46),
            ],
            width=420,
        )
        view = ft.Container(content=result_card, alignment=ft.Alignment.CENTER, expand=True,
                             bgcolor=VOID, padding=24)
        self.set_view(view)

    # ---- AI CHALLENGE -------------------------------------------------------

    def start_ai_quiz(self, goal):
        self.current_goal = goal
        self.ai_question = None
        self.answered = False
        self.selected = None
        self.render_ai_quiz()
        self.fetch_ai_question()

    def fetch_ai_question(self):
        ai_service.run_ai_task(
            self.page, "generate_question",
            on_success=self.on_ai_question_ready, on_error=self.on_ai_error,
            goal_id=self.current_goal["id"], goal_name=self.current_goal["name"],
        )

    def on_ai_question_ready(self, data):
        self.ai_question = data
        self.answered = False
        self.selected = None
        self.render_ai_quiz()

    def on_ai_error(self, message):
        self.show_error_popup("AI request failed", message)
        self.navigate(self.current_nav)

    def render_ai_quiz(self):
        goal = self.current_goal
        head = ft.Text(f"AI CHALLENGE \u00b7 GOAL {goal['id']:02d} \u00b7 {goal['name']}",
                        color=goal["color"], size=11.5, weight=ft.FontWeight.BOLD)

        if self.ai_question is None:
            quiz_card = card([
                head,
                ft.Row(controls=[ft.ProgressRing(width=18, height=18, color=AMBER, stroke_width=2),
                                  ft.Text("Your local model is writing a new question\u2026",
                                          color=MUTED, size=13.5)], spacing=10),
            ], width=560)
            content = ft.Column(
                controls=[self._back_button(lambda: self.navigate(self.current_nav)), quiz_card],
                spacing=14,
            )
            self._shell(content)
            return

        q = self.ai_question
        feedback_text = ft.Text("", color=MUTED, size=12)
        again_btn = flat_button("Another AI question", height=42, width=190)
        set_button_enabled(again_btn, False)
        finish_btn = flat_button("Finish AI challenge", bgcolor=PANEL_2, color=INK, height=42, width=170,
                                  on_click=lambda e: self.navigate(self.current_nav))

        option_buttons = []

        def make_click(idx):
            def handler(e):
                if self.answered:
                    return
                self.answered = True
                self.selected = idx
                correct = idx == q["correct_index"]
                self.profile["ai_questions_answered"] = self.profile.get("ai_questions_answered", 0) + 1
                self.profile["total_attempts"] = self.profile.get("total_attempts", 0) + 1
                explanation = q.get("explanation", "")
                if correct:
                    self.profile["xp"] += 10
                    self.profile["coins"] = self.profile.get("coins", 0) + 5
                    self.profile["total_correct"] = self.profile.get("total_correct", 0) + 1
                    feedback_text.value = f"Correct — +10 XP, +5 coins. {explanation}"
                    feedback_text.color = TEAL
                else:
                    feedback_text.value = f"Not quite. {explanation}"
                    feedback_text.color = CORAL
                for j, b in enumerate(option_buttons):
                    b.disabled = True
                    if j == q["correct_index"]:
                        set_option_state(b, "correct")
                    elif j == idx:
                        set_option_state(b, "wrong")
                set_button_enabled(again_btn, True)
                storage.record_activity(self.profile, f"Answered an AI question on {goal['name']}")
                self.page.update()
                self.award_and_check_badges()
            return handler

        for i, opt in enumerate(q["options"]):
            option_buttons.append(option_button(opt, on_click=make_click(i)))

        again_btn.on_click = lambda e: self._reset_ai_question()

        quiz_card = card(
            [
                head,
                ft.Text(q["question"], size=16, weight=ft.FontWeight.BOLD, color=INK),
                *option_buttons,
                feedback_text,
                ft.Row(controls=[finish_btn, ft.Container(expand=True), again_btn]),
            ],
            width=560,
        )
        content = ft.Column(
            controls=[self._back_button(lambda: self.navigate(self.current_nav)), quiz_card],
            spacing=14,
        )
        self._shell(content)

    def _reset_ai_question(self):
        self.ai_question = None
        self.render_ai_quiz()
        self.fetch_ai_question()

    # ---- FIELD REFLECTION ---------------------------------------------------

    def start_reflection(self, goal):
        self.current_goal = goal
        self.render_reflection()

    def render_reflection(self):
        goal = self.current_goal
        prompt_text = (
            f"Describe one concrete action a person or community could take to "
            f"advance progress on \"{goal['name']}\"."
        )

        text_edit = ft.TextField(
            hint_text="Write a few sentences...", multiline=True, min_lines=4, max_lines=6,
            bgcolor=PANEL_2, color=INK, border_color="#2A3060", cursor_color=AMBER,
        )
        result_text = ft.Text("", color=MUTED, size=12.5)

        submit_btn = flat_button("Submit for AI grading", height=44, width=210)
        done_btn = flat_button("Return to field log", bgcolor=PANEL_2, color=INK, height=44, width=180,
                                on_click=lambda e: self.navigate(self.current_nav))
        done_btn.visible = False

        def submit(e):
            answer_text = (text_edit.value or "").strip()
            if not answer_text:
                result_text.value = "Write a short answer first."
                result_text.color = CORAL
                self.page.update()
                return
            set_button_enabled(submit_btn, False)
            submit_btn.content.value = "Grading\u2026"
            self.page.update()
            ai_service.run_ai_task(
                self.page, "grade_reflection",
                on_success=on_graded, on_error=self.on_ai_error,
                goal_id=goal["id"], goal_name=goal["name"],
                prompt_text=prompt_text, user_answer=answer_text,
            )

        def on_graded(data):
            score = data.get("score", 0)
            verdict = data.get("verdict", "partial")
            feedback = data.get("feedback", "")
            xp_gain = round(score / 100 * 20)
            coin_gain = xp_gain * 2
            self.profile["xp"] += xp_gain
            self.profile["coins"] = self.profile.get("coins", 0) + coin_gain
            if score >= 60:
                self.profile["good_reflections"] = self.profile.get("good_reflections", 0) + 1
            storage.record_activity(self.profile, f"Field Reflection on {goal['name']}: {verdict} ({score}/100)")
            result_text.value = f"{verdict.upper()} ({score}/100) \u2014 {feedback}  +{xp_gain} XP, +{coin_gain} coins"
            result_text.color = TEAL if verdict == "strong" else (AMBER if verdict == "partial" else CORAL)
            submit_btn.visible = False
            done_btn.visible = True
            self.page.update()
            self.award_and_check_badges()

        submit_btn.on_click = submit

        reflection_card = card(
            [
                ft.Text(f"FIELD REFLECTION \u00b7 GOAL {goal['id']:02d} \u00b7 {goal['name']}",
                        color=goal["color"], size=11.5, weight=ft.FontWeight.BOLD),
                ft.Text(prompt_text, size=15, weight=ft.FontWeight.BOLD, color=INK),
                text_edit,
                result_text,
                ft.Row(controls=[submit_btn, done_btn]),
            ],
            width=560,
        )
        content = ft.Column(
            controls=[self._back_button(lambda: self.navigate(self.current_nav)), reflection_card],
            spacing=14,
        )
        self._shell(content)


def main(page: ft.Page):
    SDGQuestApp(page)


if __name__ == "__main__":
    ft.run(main)