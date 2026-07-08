"""SDG Quest — a desktop field log for changemakers, built with PySide6.

Run with:
    pip install -r requirements.txt
    python main.py

AI features (fresh AI-generated questions, AI-graded reflections, AI hints)
turn on automatically once ANTHROPIC_API_KEY is set in your environment.
Without a key, the classic built-in question bank still works fully offline.
"""

import re
import sys

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QFont, QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QStackedWidget, QWidget, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QFrame, QScrollArea,
    QTextEdit, QDialog, QSizePolicy, QMessageBox,
)

import ai_service
import storage
from sdg_data import SDGS, RANKS, ACHIEVEMENTS, rank_for, check_new_badges

# ----------------------------------------------------------------------------
# Palette (mirrors the web version so the two feel like the same product)
# ----------------------------------------------------------------------------
INK = "#F2E9D8"
VOID = "#0E1224"
PANEL = "#161B34"
PANEL_2 = "#1D2444"
LINE = "rgba(242,233,216,0.14)"
AMBER = "#E8A33D"
TEAL = "#3FA796"
CORAL = "#E1574C"
MUTED = "#9AA1C2"

STYLE_SHEET = f"""
QWidget {{ background-color: {VOID}; color: {INK}; font-family: 'Segoe UI', Arial; font-size: 13px; }}
QLabel#title {{ font-size: 26px; font-weight: 700; }}
QLabel#brand {{ font-size: 18px; font-weight: 700; }}
QLabel#sectionLabel {{ font-size: 11px; color: {MUTED}; letter-spacing: 1px; text-transform: uppercase; }}
QPushButton {{ background-color: {AMBER}; color: #231603; border: none; border-radius: 9px;
               padding: 11px 20px; font-weight: 600; }}
QPushButton:hover {{ background-color: #f0b35c; }}
QPushButton:disabled {{ background-color: #33384f; color: #767b96; }}
QPushButton#secondary {{ background-color: transparent; border: 1px solid {LINE}; color: {INK}; font-weight:500;}}
QPushButton#secondary:hover {{ border: 1px solid {TEAL}; color: {TEAL}; }}
QPushButton#option {{ background-color: {PANEL_2}; color: {INK}; text-align: left; border: 1px solid {LINE};
                       font-weight: 500; padding: 13px 16px; }}
QPushButton#option:hover {{ border: 1px solid {AMBER}; }}
QPushButton#optionCorrect {{ background-color: rgba(63,167,150,0.18); color: {TEAL};
                             border: 1px solid {TEAL}; text-align:left; padding: 13px 16px; font-weight:500;}}
QPushButton#optionWrong {{ background-color: rgba(225,87,76,0.18); color: {CORAL};
                           border: 1px solid {CORAL}; text-align:left; padding: 13px 16px; font-weight:500;}}
QLineEdit, QTextEdit {{ background-color: {PANEL}; border: 1px solid {LINE}; border-radius: 9px;
                        padding: 10px; color: {INK}; }}
QLineEdit:focus, QTextEdit:focus {{ border: 1px solid {AMBER}; }}
QFrame#card {{ background-color: {PANEL}; border: 1px solid {LINE}; border-radius: 16px; }}
QFrame#missionCard {{ background-color: {PANEL}; border: 1px solid {LINE}; border-radius: 14px; }}
QFrame#missionCard:hover {{ border: 1px solid {AMBER}; }}
QScrollArea {{ border: none; }}
"""


def sanitize_username(raw):
    raw = raw.strip().lower()
    return re.sub(r"[^a-z0-9_\-]", "", raw)[:24]


# ----------------------------------------------------------------------------
# Small reusable widgets
# ----------------------------------------------------------------------------

class RankDial(QWidget):
    """A ring gauge showing progress toward the next rank, XP in the middle."""

    def __init__(self, xp, rank_min, next_min):
        super().__init__()
        self.xp = xp
        self.rank_min = rank_min
        self.next_min = next_min
        self.setFixedSize(104, 104)

    def paintEvent(self, event):  # noqa: N802 - Qt naming
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(8, 8, 88, 88)

        bg_pen = QPen(QColor(PANEL_2), 9)
        bg_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(bg_pen)
        painter.drawArc(rect, 0, 360 * 16)

        span = max(1, (self.next_min or (self.rank_min + 1)) - self.rank_min)
        progressed = min(1.0, max(0.0, (self.xp - self.rank_min) / span))
        fg_pen = QPen(QColor(AMBER), 9)
        fg_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(fg_pen)
        painter.drawArc(rect, 90 * 16, -int(progressed * 360 * 16))

        painter.setPen(QColor(INK))
        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
        painter.drawText(self.rect(), Qt.AlignCenter, f"{self.xp}\nXP")


class MissionCard(QFrame):
    """One clickable tile in the missions grid."""

    def __init__(self, goal, done_info, on_click):
        super().__init__()
        self.setObjectName("missionCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet(f"QFrame#missionCard {{ border-left: 5px solid {goal['color']}; }}")
        self._goal_id = goal["id"]
        self._on_click = on_click

        layout = QVBoxLayout(self)
        layout.setSpacing(4)

        num = QLabel(f"GOAL {goal['id']:02d}")
        num.setStyleSheet(f"color:{goal['color']}; font-size:11px; font-weight:600;")
        emoji = QLabel(goal["emoji"])
        emoji.setStyleSheet("font-size:24px;")
        name = QLabel(goal["name"])
        name.setWordWrap(True)
        name.setStyleSheet("font-weight:600; font-size:13px;")

        status_text = f"✓ {done_info['score']}/{done_info['total']} correct" if done_info else "Not started"
        status = QLabel(status_text)
        status.setStyleSheet(f"color: {TEAL if done_info else MUTED}; font-size:10.5px;")

        layout.addWidget(num)
        layout.addWidget(emoji)
        layout.addWidget(name)
        layout.addStretch()
        layout.addWidget(status)

    def mousePressEvent(self, event):  # noqa: N802 - Qt naming
        super().mousePressEvent(event)
        self._on_click(self._goal_id)


class BadgeDialog(QDialog):
    """Modal popup shown when a new achievement is earned."""

    def __init__(self, achievement, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Badge earned")
        self.setFixedSize(340, 300)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        icon = QLabel(achievement["icon"])
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"""
            font-size: 34px; background-color: {PANEL_2}; border: 3px dashed {AMBER};
            border-radius: 41px; min-width: 82px; max-width: 82px;
            min-height: 82px; max-height: 82px;
        """)

        title = QLabel("Badge earned")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 19px; font-weight: 700; margin-top: 14px;")

        name = QLabel(achievement["name"])
        name.setAlignment(Qt.AlignCenter)
        name.setStyleSheet(f"color:{MUTED}; margin-top: 6px;")

        ok_btn = QPushButton("Nice")
        ok_btn.clicked.connect(self.accept)

        icon_wrap = QHBoxLayout()
        icon_wrap.setAlignment(Qt.AlignCenter)
        icon_wrap.addWidget(icon)

        layout.addLayout(icon_wrap)
        layout.addWidget(title)
        layout.addWidget(name)
        layout.addSpacing(16)
        layout.addWidget(ok_btn)


# ----------------------------------------------------------------------------
# Main window
# ----------------------------------------------------------------------------

class SDGQuestWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SDG Quest")
        self.resize(960, 760)
        self.setMinimumSize(720, 600)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # ---- player/session state ----
        self.profile = None
        self.current_goal = None
        self.quiz_index = 0
        self.quiz_score = 0
        self.answered = False
        self.selected = None
        self.ai_question = None
        self.reflection_result = None
        self.hint_text = ""
        self._worker = None  # keep a reference so QThread isn't garbage-collected

        self.go_login()

    # ---- navigation helper --------------------------------------------------

    def set_page(self, widget):
        while self.stack.count():
            old = self.stack.widget(0)
            self.stack.removeWidget(old)
            old.deleteLater()
        self.stack.addWidget(widget)
        self.stack.setCurrentWidget(widget)

    def award_and_check_badges(self):
        earned = check_new_badges(self.profile)
        storage.save_profile(self.profile)
        for a in earned:
            BadgeDialog(a, self).exec()

    # ---- LOGIN ---------------------------------------------------------------

    def go_login(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setObjectName("card")
        card.setFixedWidth(420)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(38, 40, 38, 34)
        card_layout.setSpacing(6)

        compass = QLabel("🧭")
        compass.setAlignment(Qt.AlignCenter)
        compass.setStyleSheet("font-size: 38px;")

        title = QLabel("SDG Quest")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel(
            "A field log for changemakers. Answer real-world challenges across "
            "all 17 Global Goals, earn XP, and rank up."
        )
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet(f"color:{MUTED}; margin-bottom: 10px;")

        field_label = QLabel("FIELD NAME")
        field_label.setObjectName("sectionLabel")

        username_input = QLineEdit()
        username_input.setPlaceholderText("e.g. river_walker")

        error_label = QLabel("")
        error_label.setStyleSheet(f"color:{CORAL}; font-size:12px;")
        error_label.setWordWrap(True)

        enter_btn = QPushButton("Enter the field")

        ai_status = QLabel(
            "AI features: Enabled ✓" if ai_service.ai_available()
            else "AI features: Off — set ANTHROPIC_API_KEY to enable AI questions & grading"
        )
        ai_status.setAlignment(Qt.AlignCenter)
        ai_status.setWordWrap(True)
        ai_status.setStyleSheet(
            f"color:{TEAL if ai_service.ai_available() else MUTED}; font-size:11px; margin-top:14px;"
        )

        def do_login():
            username = sanitize_username(username_input.text())
            if not username:
                error_label.setText("Enter a field name using letters, numbers, - or _.")
                return
            self.profile = storage.load_profile(username)
            storage.save_profile(self.profile)
            self.go_dashboard()

        username_input.returnPressed.connect(do_login)
        enter_btn.clicked.connect(do_login)

        card_layout.addWidget(compass)
        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addWidget(field_label)
        card_layout.addWidget(username_input)
        card_layout.addWidget(error_label)
        card_layout.addWidget(enter_btn)
        card_layout.addWidget(ai_status)

        outer.addWidget(card, alignment=Qt.AlignCenter)
        self.set_page(page)
        username_input.setFocus()

    # ---- DASHBOARD -------------------------------------------------------

    def go_dashboard(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 32)
        layout.setSpacing(10)

        # top bar
        topbar = QHBoxLayout()
        brand_box = QVBoxLayout()
        brand = QLabel(f"🧭  SDG Quest")
        brand.setObjectName("brand")
        sub = QLabel(f"{self.profile['username']}'s field log")
        sub.setStyleSheet(f"color:{MUTED}; font-size:12px;")
        brand_box.addWidget(brand)
        brand_box.addWidget(sub)
        switch_btn = QPushButton("Switch field name")
        switch_btn.setObjectName("secondary")
        switch_btn.clicked.connect(self.go_login)
        topbar.addLayout(brand_box)
        topbar.addStretch()
        topbar.addWidget(switch_btn)
        layout.addLayout(topbar)
        layout.addSpacing(10)

        # rank row
        rank_card = QFrame()
        rank_card.setObjectName("card")
        rank_layout = QHBoxLayout(rank_card)
        rank_layout.setContentsMargins(26, 22, 26, 22)
        rank_layout.setSpacing(22)

        current, nxt = rank_for(self.profile["xp"])
        dial = RankDial(self.profile["xp"], current["min"], nxt["min"] if nxt else None)

        info_box = QVBoxLayout()
        rank_name = QLabel(f"{current['icon']} {current['name']}")
        rank_name.setStyleSheet("font-size: 22px; font-weight: 700;")
        rank_next = QLabel(
            f"{nxt['min'] - self.profile['xp']} XP to {nxt['name']}" if nxt else "Top rank reached"
        )
        rank_next.setStyleSheet(f"color:{MUTED}; font-size:12px;")
        info_box.addWidget(rank_name)
        info_box.addWidget(rank_next)
        info_box.addStretch()

        rank_layout.addWidget(dial)
        rank_layout.addLayout(info_box)
        rank_layout.addStretch()
        layout.addWidget(rank_card)

        # badges
        layout.addWidget(self._section_label(
            "Badges", f"{len(self.profile['badges'])} / {len(ACHIEVEMENTS)}"))
        if self.profile["badges"]:
            shelf = QHBoxLayout()
            shelf.setSpacing(12)
            for bid in self.profile["badges"]:
                ach = next((a for a in ACHIEVEMENTS if a["id"] == bid), None)
                if not ach:
                    continue
                chip = QVBoxLayout()
                icon = QLabel(ach["icon"])
                icon.setAlignment(Qt.AlignCenter)
                icon.setFixedSize(52, 52)
                icon.setStyleSheet(
                    f"font-size:20px; background-color:{PANEL_2}; border:2px dashed {AMBER}; "
                    f"border-radius:26px;"
                )
                label = QLabel(ach["name"])
                label.setAlignment(Qt.AlignCenter)
                label.setWordWrap(True)
                label.setFixedWidth(64)
                label.setStyleSheet(f"color:{MUTED}; font-size:9.5px;")
                chip.addWidget(icon, alignment=Qt.AlignCenter)
                chip.addWidget(label)
                wrap = QWidget()
                wrap.setLayout(chip)
                shelf.addWidget(wrap)
            shelf.addStretch()
            layout.addLayout(shelf)
        else:
            empty = QLabel("No badges stamped yet — complete a mission to earn your first.")
            empty.setStyleSheet(f"color:{MUTED}; font-style: italic; font-size: 12.5px;")
            layout.addWidget(empty)

        # missions grid
        layout.addWidget(self._section_label(
            "Missions", f"{len(self.profile['completed'])} / 17 goals"))
        grid = QGridLayout()
        grid.setSpacing(10)
        cols = 4
        for i, goal in enumerate(SDGS):
            done_info = self.profile["completed"].get(str(goal["id"]))
            card = MissionCard(goal, done_info, self.open_mission_menu)
            card.setMinimumHeight(120)
            grid.addWidget(card, i // cols, i % cols)
        layout.addLayout(grid)

        # leaderboard
        layout.addWidget(self._section_label("Leaderboard", ""))
        rows = storage.load_leaderboard()
        if not rows:
            layout.addWidget(self._muted_label("No scores logged yet — be the first!"))
        else:
            for i, row in enumerate(rows):
                you = row["username"] == self.profile["username"]
                lb_row = QFrame()
                lb_row.setObjectName("card")
                if you:
                    lb_row.setStyleSheet(f"QFrame#card {{ border: 1px solid {AMBER}; }}")
                lb_layout = QHBoxLayout(lb_row)
                lb_layout.setContentsMargins(14, 10, 14, 10)
                rank_lbl = QLabel(f"#{i + 1}")
                rank_lbl.setStyleSheet(f"color:{MUTED}; font-size:12px;")
                rank_lbl.setFixedWidth(28)
                name_lbl = QLabel(row["username"] + (" (you)" if you else ""))
                name_lbl.setStyleSheet("font-weight:600;")
                xp_lbl = QLabel(f"{row['xp']} XP · {row['badges']} badges")
                xp_lbl.setStyleSheet(f"color:{AMBER}; font-size:12.5px;")
                lb_layout.addWidget(rank_lbl)
                lb_layout.addWidget(name_lbl)
                lb_layout.addStretch()
                lb_layout.addWidget(xp_lbl)
                layout.addWidget(lb_row)

        scroll.setWidget(content)
        root.addWidget(scroll)
        self.set_page(page)

    def _section_label(self, text, right_text):
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 14, 0, 4)
        left = QLabel(text.upper())
        left.setObjectName("sectionLabel")
        right = QLabel(right_text)
        right.setStyleSheet(f"color:{MUTED}; font-size:11px;")
        h.addWidget(left)
        h.addStretch()
        h.addWidget(right)
        return row

    def _muted_label(self, text):
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color:{MUTED}; font-style: italic; font-size:12.5px;")
        return lbl

    # ---- MISSION MENU (choose Classic / AI / Reflection) ------------------

    def open_mission_menu(self, goal_id):
        goal = next(g for g in SDGS if g["id"] == goal_id)
        self.current_goal = goal

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setAlignment(Qt.AlignTop)

        back = QPushButton("← Back to field log")
        back.setObjectName("secondary")
        back.setFixedWidth(180)
        back.clicked.connect(self.go_dashboard)
        layout.addWidget(back)
        layout.addSpacing(14)

        header = QLabel(f"{goal['emoji']}  Goal {goal['id']:02d} · {goal['name']}")
        header.setStyleSheet("font-size: 22px; font-weight: 700;")
        layout.addWidget(header)
        layout.addSpacing(4)

        desc = QLabel("Choose how you'd like to tackle this goal.")
        desc.setStyleSheet(f"color:{MUTED};")
        layout.addWidget(desc)
        layout.addSpacing(18)

        def option_card(title, subtitle, cta, on_click, enabled=True):
            card = QFrame()
            card.setObjectName("card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(22, 18, 22, 18)
            t = QLabel(title)
            t.setStyleSheet("font-size:16px; font-weight:700;")
            s = QLabel(subtitle)
            s.setWordWrap(True)
            s.setStyleSheet(f"color:{MUTED}; font-size:12.5px; margin:6px 0 12px;")
            btn = QPushButton(cta)
            btn.setEnabled(enabled)
            btn.clicked.connect(on_click)
            card_layout.addWidget(t)
            card_layout.addWidget(s)
            card_layout.addWidget(btn)
            return card

        layout.addWidget(option_card(
            "📖 Classic Quiz",
            "Three fixed questions from the field guide. Works fully offline.",
            "Start classic quiz",
            lambda: self.start_classic_quiz(goal),
        ))

        layout.addWidget(option_card(
            "🤖 AI Challenge",
            "Claude generates a fresh question on the spot, as many rounds as you like.",
            "Start AI challenge" if ai_service.ai_available() else "Requires ANTHROPIC_API_KEY",
            lambda: self.start_ai_quiz(goal),
            enabled=ai_service.ai_available(),
        ))

        layout.addWidget(option_card(
            "🪞 Field Reflection",
            "Write a short open-ended answer and have Claude grade it for thoughtfulness.",
            "Start reflection" if ai_service.ai_available() else "Requires ANTHROPIC_API_KEY",
            lambda: self.start_reflection(goal),
            enabled=ai_service.ai_available(),
        ))

        layout.addStretch()
        self.set_page(page)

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

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)

        back = QPushButton("← Back to field log")
        back.setObjectName("secondary")
        back.setFixedWidth(180)
        back.clicked.connect(self.go_dashboard)
        layout.addWidget(back)
        layout.addSpacing(10)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 26, 30, 26)

        head = QHBoxLayout()
        goal_lbl = QLabel(f"GOAL {goal['id']:02d} · {goal['name']}")
        goal_lbl.setStyleSheet(f"color:{goal['color']}; font-size:12px; font-weight:700;")
        progress_lbl = QLabel(f"Q{self.quiz_index + 1} / {total}")
        progress_lbl.setStyleSheet(f"color:{MUTED}; font-size:12px;")
        head.addWidget(goal_lbl)
        head.addStretch()
        head.addWidget(progress_lbl)
        card_layout.addLayout(head)
        card_layout.addSpacing(10)

        question_lbl = QLabel(q["q"])
        question_lbl.setWordWrap(True)
        question_lbl.setStyleSheet("font-size: 17px; font-weight: 600;")
        card_layout.addWidget(question_lbl)
        card_layout.addSpacing(16)

        feedback_lbl = QLabel("")
        feedback_lbl.setWordWrap(True)
        feedback_lbl.setStyleSheet(f"color:{MUTED}; font-size:13px;")

        next_btn = QPushButton("Next question" if self.quiz_index < total - 1 else "Finish mission")
        next_btn.setEnabled(False)
        next_btn.setFixedWidth(180)

        def make_click(idx, btn):
            def handler():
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
                    feedback_lbl.setText("Correct — +10 XP")
                    feedback_lbl.setStyleSheet(f"color:{TEAL}; font-size:13px;")
                else:
                    self.profile["streak"] = 0
                    feedback_lbl.setText("Not quite — the highlighted option was correct.")
                    feedback_lbl.setStyleSheet(f"color:{CORAL}; font-size:13px;")
                for j, b in enumerate(option_buttons):
                    b.setEnabled(False)
                    if j == q["correct"]:
                        b.setObjectName("optionCorrect")
                    elif j == idx:
                        b.setObjectName("optionWrong")
                    b.setStyleSheet("")  # force objectName-based QSS to re-apply
                next_btn.setEnabled(True)
            return handler

        option_buttons = []
        for i, opt in enumerate(q["options"]):
            btn = QPushButton(opt)
            btn.setObjectName("option")
            btn.setMinimumHeight(44)
            option_buttons.append(btn)
            card_layout.addWidget(btn)
        for i, btn in enumerate(option_buttons):
            btn.clicked.connect(make_click(i, btn))

        card_layout.addWidget(feedback_lbl)

        next_row = QHBoxLayout()
        next_row.addStretch()
        next_row.addWidget(next_btn)
        card_layout.addLayout(next_row)

        next_btn.clicked.connect(self.next_classic_question)

        layout.addWidget(card)
        layout.addStretch()
        self.set_page(page)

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
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setObjectName("card")
        card.setFixedWidth(420)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(38, 40, 38, 34)
        card_layout.setAlignment(Qt.AlignCenter)

        icon = QLabel("🏅" if perfect else goal["emoji"])
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size: 40px;")

        title = QLabel("Mission logged")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)

        msg = QLabel(
            f"You scored {self.quiz_score} / {total} on {goal['name']}."
            + (" Perfect score — bonus XP awarded!" if perfect else "")
        )
        msg.setWordWrap(True)
        msg.setAlignment(Qt.AlignCenter)
        msg.setStyleSheet(f"color:{MUTED}; margin: 10px 0 20px;")

        continue_btn = QPushButton("Return to field log")

        def finish():
            self.award_and_check_badges()
            self.go_dashboard()

        continue_btn.clicked.connect(finish)

        card_layout.addWidget(icon)
        card_layout.addWidget(title)
        card_layout.addWidget(msg)
        card_layout.addWidget(continue_btn)
        outer.addWidget(card, alignment=Qt.AlignCenter)
        self.set_page(page)

    # ---- AI CHALLENGE -------------------------------------------------------

    def start_ai_quiz(self, goal):
        self.current_goal = goal
        self.ai_question = None
        self.answered = False
        self.selected = None
        self.render_ai_quiz()
        self.fetch_ai_question()

    def fetch_ai_question(self):
        worker = ai_service.AIWorker(
            "generate_question", goal_id=self.current_goal["id"], goal_name=self.current_goal["name"]
        )
        worker.finished_ok.connect(self.on_ai_question_ready)
        worker.finished_err.connect(self.on_ai_error)
        self._worker = worker
        worker.start()

    def on_ai_question_ready(self, data):
        self.ai_question = data
        self.answered = False
        self.selected = None
        self.render_ai_quiz()

    def on_ai_error(self, message):
        QMessageBox.warning(self, "AI request failed", message)
        self.go_dashboard()

    def render_ai_quiz(self):
        goal = self.current_goal
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)

        back = QPushButton("← Back to field log")
        back.setObjectName("secondary")
        back.setFixedWidth(180)
        back.clicked.connect(self.go_dashboard)
        layout.addWidget(back)
        layout.addSpacing(10)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 26, 30, 26)

        head = QLabel(f"🤖  AI CHALLENGE · GOAL {goal['id']:02d} · {goal['name']}")
        head.setStyleSheet(f"color:{goal['color']}; font-size:12px; font-weight:700;")
        card_layout.addWidget(head)
        card_layout.addSpacing(10)

        if self.ai_question is None:
            loading = QLabel("Claude is writing a new question…")
            loading.setStyleSheet(f"color:{MUTED}; font-size:14px; padding: 30px 0;")
            card_layout.addWidget(loading)
            layout.addWidget(card)
            layout.addStretch()
            self.set_page(page)
            return

        q = self.ai_question
        question_lbl = QLabel(q["question"])
        question_lbl.setWordWrap(True)
        question_lbl.setStyleSheet("font-size: 17px; font-weight: 600;")
        card_layout.addWidget(question_lbl)
        card_layout.addSpacing(16)

        feedback_lbl = QLabel("")
        feedback_lbl.setWordWrap(True)
        feedback_lbl.setStyleSheet(f"color:{MUTED}; font-size:13px;")

        again_btn = QPushButton("Another AI question")
        again_btn.setEnabled(False)
        finish_btn = QPushButton("Finish AI challenge")
        finish_btn.setObjectName("secondary")

        def make_click(idx):
            def handler():
                if self.answered:
                    return
                self.answered = True
                self.selected = idx
                correct = idx == q["correct_index"]
                self.profile["ai_questions_answered"] = self.profile.get("ai_questions_answered", 0) + 1
                if correct:
                    self.profile["xp"] += 10
                    feedback_lbl.setText(f"Correct — +10 XP. {q.get('explanation', '')}")
                    feedback_lbl.setStyleSheet(f"color:{TEAL}; font-size:13px;")
                else:
                    feedback_lbl.setText(f"Not quite. {q.get('explanation', '')}")
                    feedback_lbl.setStyleSheet(f"color:{CORAL}; font-size:13px;")
                for j, b in enumerate(option_buttons):
                    b.setEnabled(False)
                    if j == q["correct_index"]:
                        b.setObjectName("optionCorrect")
                    elif j == idx:
                        b.setObjectName("optionWrong")
                    b.setStyleSheet("")
                again_btn.setEnabled(True)
                self.award_and_check_badges()
            return handler

        option_buttons = []
        for i, opt in enumerate(q["options"]):
            btn = QPushButton(opt)
            btn.setObjectName("option")
            btn.setMinimumHeight(44)
            option_buttons.append(btn)
            card_layout.addWidget(btn)
        for i, btn in enumerate(option_buttons):
            btn.clicked.connect(make_click(i))

        card_layout.addWidget(feedback_lbl)

        actions = QHBoxLayout()
        actions.addWidget(finish_btn)
        actions.addStretch()
        actions.addWidget(again_btn)
        card_layout.addLayout(actions)

        finish_btn.clicked.connect(self.go_dashboard)
        again_btn.clicked.connect(lambda: (self._reset_ai_question(), self.fetch_ai_question()))

        layout.addWidget(card)
        layout.addStretch()
        self.set_page(page)

    def _reset_ai_question(self):
        self.ai_question = None
        self.render_ai_quiz()

    # ---- FIELD REFLECTION ---------------------------------------------------

    def start_reflection(self, goal):
        self.current_goal = goal
        self.reflection_result = None
        self.render_reflection()

    def render_reflection(self):
        goal = self.current_goal
        prompt_text = (
            f"Describe one concrete action a person or community could take to "
            f"advance progress on \"{goal['name']}\"."
        )

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 24, 28, 24)

        back = QPushButton("← Back to field log")
        back.setObjectName("secondary")
        back.setFixedWidth(180)
        back.clicked.connect(self.go_dashboard)
        layout.addWidget(back)
        layout.addSpacing(10)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 26, 30, 26)

        head = QLabel(f"🪞  FIELD REFLECTION · GOAL {goal['id']:02d} · {goal['name']}")
        head.setStyleSheet(f"color:{goal['color']}; font-size:12px; font-weight:700;")
        card_layout.addWidget(head)
        card_layout.addSpacing(10)

        prompt_lbl = QLabel(prompt_text)
        prompt_lbl.setWordWrap(True)
        prompt_lbl.setStyleSheet("font-size: 16px; font-weight: 600;")
        card_layout.addWidget(prompt_lbl)
        card_layout.addSpacing(12)

        text_edit = QTextEdit()
        text_edit.setPlaceholderText("Write a few sentences...")
        text_edit.setFixedHeight(120)
        card_layout.addWidget(text_edit)
        card_layout.addSpacing(10)

        result_lbl = QLabel("")
        result_lbl.setWordWrap(True)
        result_lbl.setStyleSheet(f"color:{MUTED}; font-size:13px;")

        submit_btn = QPushButton("Submit for AI grading")
        done_btn = QPushButton("Return to field log")
        done_btn.setObjectName("secondary")
        done_btn.setVisible(False)

        def submit():
            answer_text = text_edit.toPlainText().strip()
            if not answer_text:
                result_lbl.setText("Write a short answer first.")
                result_lbl.setStyleSheet(f"color:{CORAL}; font-size:13px;")
                return
            submit_btn.setEnabled(False)
            submit_btn.setText("Grading…")
            worker = ai_service.AIWorker(
                "grade_reflection", goal_id=goal["id"], goal_name=goal["name"],
                prompt_text=prompt_text, user_answer=answer_text,
            )
            worker.finished_ok.connect(lambda data: on_graded(data))
            worker.finished_err.connect(self.on_ai_error)
            self._worker = worker
            worker.start()

        def on_graded(data):
            score = data.get("score", 0)
            verdict = data.get("verdict", "partial")
            feedback = data.get("feedback", "")
            xp_gain = round(score / 100 * 20)
            self.profile["xp"] += xp_gain
            if score >= 60:
                self.profile["good_reflections"] = self.profile.get("good_reflections", 0) + 1
            result_lbl.setText(f"{verdict.upper()} ({score}/100) — {feedback}  +{xp_gain} XP")
            color = TEAL if verdict == "strong" else (AMBER if verdict == "partial" else CORAL)
            result_lbl.setStyleSheet(f"color:{color}; font-size:13px;")
            submit_btn.setVisible(False)
            done_btn.setVisible(True)
            self.award_and_check_badges()

        submit_btn.clicked.connect(submit)
        done_btn.clicked.connect(self.go_dashboard)

        card_layout.addWidget(result_lbl)
        actions = QHBoxLayout()
        actions.addWidget(submit_btn)
        actions.addWidget(done_btn)
        actions.addStretch()
        card_layout.addLayout(actions)

        layout.addWidget(card)
        layout.addStretch()
        self.set_page(page)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE_SHEET)
    window = SDGQuestWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
