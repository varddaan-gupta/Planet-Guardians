"""SDG Quest — Flet edition.

Same game as the Kivy/PySide6 desktop versions -- login, 17 SDG missions,
XP, ranks, badges, a local leaderboard, an AI Challenge mode, and an
AI-graded Field Reflection mode -- rebuilt with Flet, and using the same
pluggable AI provider framework (ai_service.py) backed by a local Ollama
model instead of a hosted API.

Run with:
    pip install -r requirements.txt
    flet run main.py          (recommended -- hot reload during development)
    python main.py             (works too)
"""

import re

import flet as ft

import ai_service
import storage
from sdg_data import ACHIEVEMENTS, SDGS, check_new_badges, rank_for
from ui_kit import (
    AMBER, CORAL, INK, MUTED, PANEL, PANEL_2, TEAL, VOID,
    card, flat_button, leaderboard_row, mission_card, option_button,
    rank_bar, section_label, set_button_enabled, set_option_state,
)


def sanitize_username(raw):
    raw = raw.strip().lower()
    return re.sub(r"[^a-z0-9_\-]", "", raw)[:24]


class SDGQuestApp:
    """Owns all session state and screen-building for one connected client."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.profile = None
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
        page.window.width = 900
        page.window.height = 780
        page.window.min_width = 380
        page.window.min_height = 600
        page.scroll = None

        self.go_login()

    # ---- navigation helper -------------------------------------------------

    def set_view(self, control):
        self.page.controls.clear()
        self.page.controls.append(control)
        self.page.update()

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
                        flat_button("Nice", on_click=close_and_continue, height=44),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                    tight=True,
                ),
            ),
        )
        self.page.show_dialog(dialog)

    def award_and_check_badges(self):
        earned = check_new_badges(self.profile)
        storage.save_profile(self.profile)
        self.show_badge_popups(earned)

    def show_error_popup(self, title, message):
        def close(e):
            self.page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True,
            bgcolor=PANEL,
            title=ft.Text(title, color=INK),
            content=ft.Container(width=340, content=ft.Text(message, color=INK, size=13)),
            actions=[flat_button("OK", on_click=close, height=40, width=80)],
        )
        self.page.show_dialog(dialog)

    def _back_button(self, on_click):
        return ft.TextButton(
            content=ft.Text("\u2190 Back to field log", color=MUTED, size=12.5),
            on_click=lambda e: on_click(),
        )

    def _scrollable(self, controls, padding=24):
        return ft.Column(
            controls=controls,
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
            expand=True,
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
            self.go_dashboard()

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

        view = ft.Container(
            content=login_card,
            alignment=ft.Alignment.CENTER,
            expand=True,
            bgcolor=VOID,
            padding=24,
        )
        self.set_view(view)

    # ---- DASHBOARD -------------------------------------------------------

    def go_dashboard(self):
        # top bar
        topbar = ft.Row(
            controls=[
                ft.Column(
                    controls=[
                        ft.Text("\U0001F9ED  SDG Quest", size=18, weight=ft.FontWeight.BOLD, color=INK),
                        ft.Text(f"{self.profile['username']}'s field log", color=MUTED, size=11.5),
                    ],
                    spacing=2,
                ),
                flat_button("Switch field name", bgcolor=PANEL_2, color=INK,
                            on_click=lambda e: self.go_login(), height=40, width=160, size=11.5),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        # rank row
        current, nxt = rank_for(self.profile["xp"])
        rank_card = card([rank_bar(self.profile["xp"], current, nxt, width=None)])

        # badges
        badge_section = [section_label("Badges", f"{len(self.profile['badges'])} / {len(ACHIEVEMENTS)}")]
        if self.profile["badges"]:
            chips = []
            for bid in self.profile["badges"]:
                ach = next((a for a in ACHIEVEMENTS if a["id"] == bid), None)
                if not ach:
                    continue
                chips.append(
                    ft.Column(
                        controls=[
                            ft.Text(ach["icon"], size=20, text_align=ft.TextAlign.CENTER),
                            ft.Text(ach["name"], size=8.5, color=MUTED, text_align=ft.TextAlign.CENTER,
                                    width=64),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=4,
                    )
                )
            badge_section.append(ft.Row(controls=chips, wrap=True, spacing=14, run_spacing=10))
        else:
            badge_section.append(
                ft.Text("No badges stamped yet — complete a mission to earn your first.",
                        color=MUTED, italic=True, size=12)
            )

        # missions grid
        mission_section = [section_label("Missions", f"{len(self.profile['completed'])} / 17 goals")]
        cards = [
            mission_card(goal, self.profile["completed"].get(str(goal["id"])), self.open_mission_menu)
            for goal in SDGS
        ]
        mission_section.append(ft.Row(controls=cards, wrap=True, spacing=10, run_spacing=10))

        # leaderboard
        lb_section = [section_label("Leaderboard")]
        rows = storage.load_leaderboard()
        if not rows:
            lb_section.append(ft.Text("No scores logged yet — be the first!", color=MUTED,
                                       italic=True, size=12))
        else:
            for i, row in enumerate(rows):
                you = row["username"] == self.profile["username"]
                row_with_rank = dict(row, rank_index=i + 1)
                lb_section.append(leaderboard_row(row_with_rank, you))

        content = ft.Column(
            controls=[topbar, rank_card, *badge_section, *mission_section, *lb_section],
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        view = ft.Container(content=content, padding=24, expand=True, bgcolor=VOID)
        self.set_view(view)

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
                self._back_button(self.go_dashboard),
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
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        self.set_view(ft.Container(content=content, padding=24, expand=True, bgcolor=VOID))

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
                if correct:
                    self.quiz_score += 1
                    self.profile["streak"] += 1
                    self.profile["best_streak"] = max(self.profile["best_streak"], self.profile["streak"])
                    self.profile["xp"] += 10
                    feedback_text.value = "Correct — +10 XP"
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
            controls=[self._back_button(self.go_dashboard), quiz_card],
            spacing=14, scroll=ft.ScrollMode.AUTO, expand=True,
        )
        self.set_view(ft.Container(content=content, padding=24, expand=True, bgcolor=VOID))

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
                self.profile["had_perfect"] = True
            self.profile["completed"][str(goal["id"])] = {"score": self.quiz_score, "total": total}
            self.show_classic_result(perfect, total)

    def show_classic_result(self, perfect, total):
        goal = self.current_goal

        def finish(e):
            self.award_and_check_badges()
            self.go_dashboard()

        result_card = card(
            [
                ft.Text("\U0001F3C5" if perfect else goal["emoji"], size=40, text_align=ft.TextAlign.CENTER),
                ft.Text("Mission logged", size=22, weight=ft.FontWeight.BOLD, color=INK,
                        text_align=ft.TextAlign.CENTER),
                ft.Text(
                    f"You scored {self.quiz_score} / {total} on {goal['name']}."
                    + (" Perfect score — bonus XP awarded!" if perfect else ""),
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
        self.go_dashboard()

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
                controls=[self._back_button(self.go_dashboard), quiz_card],
                spacing=14, scroll=ft.ScrollMode.AUTO, expand=True,
            )
            self.set_view(ft.Container(content=content, padding=24, expand=True, bgcolor=VOID))
            return

        q = self.ai_question
        feedback_text = ft.Text("", color=MUTED, size=12)
        again_btn = flat_button("Another AI question", height=42, width=190)
        set_button_enabled(again_btn, False)
        finish_btn = flat_button("Finish AI challenge", bgcolor=PANEL_2, color=INK, height=42, width=170,
                                  on_click=lambda e: self.go_dashboard())

        option_buttons = []

        def make_click(idx):
            def handler(e):
                if self.answered:
                    return
                self.answered = True
                self.selected = idx
                correct = idx == q["correct_index"]
                self.profile["ai_questions_answered"] = self.profile.get("ai_questions_answered", 0) + 1
                explanation = q.get("explanation", "")
                if correct:
                    self.profile["xp"] += 10
                    feedback_text.value = f"Correct — +10 XP. {explanation}"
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
            controls=[self._back_button(self.go_dashboard), quiz_card],
            spacing=14, scroll=ft.ScrollMode.AUTO, expand=True,
        )
        self.set_view(ft.Container(content=content, padding=24, expand=True, bgcolor=VOID))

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
                                on_click=lambda e: self.go_dashboard())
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
            self.profile["xp"] += xp_gain
            if score >= 60:
                self.profile["good_reflections"] = self.profile.get("good_reflections", 0) + 1
            result_text.value = f"{verdict.upper()} ({score}/100) \u2014 {feedback}  +{xp_gain} XP"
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
            controls=[self._back_button(self.go_dashboard), reflection_card],
            spacing=14, scroll=ft.ScrollMode.AUTO, expand=True,
        )
        self.set_view(ft.Container(content=content, padding=24, expand=True, bgcolor=VOID))


def main(page: ft.Page):
    SDGQuestApp(page)


if __name__ == "__main__":
    ft.run(main)
