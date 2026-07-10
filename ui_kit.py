"""Small reusable Flet control builders and style helpers, kept separate
from the screen-building logic in main.py."""

import flet as ft

# ---------------------------------------------------------------------------
# Palette (mirrors the web/PySide6/Kivy versions so every edition feels like
# the same product)
# ---------------------------------------------------------------------------
INK = "#F2E9D8"
VOID = "#0E1224"
PANEL = "#161B34"
PANEL_2 = "#1D2444"
BORDER_LINE = "#262C4C"
AMBER = "#E8A33D"
TEAL = "#3FA796"
CORAL = "#E1574C"
MUTED = "#9AA1C2"
DISABLED_BG = "#33384F"
DISABLED_FG = "#767B96"


def card(controls, width=None, height=None, border_color=None, padding=20,
         orientation="vertical", spacing=10, **kwargs):
    inner = (
        ft.Column(controls, spacing=spacing, tight=True)
        if orientation == "vertical"
        else ft.Row(controls, spacing=spacing, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER)
    )
    return ft.Container(
        content=inner,
        bgcolor=PANEL,
        border=ft.Border.all(1, border_color or BORDER_LINE),
        border_radius=16,
        padding=padding,
        width=width,
        height=height,
        **kwargs,
    )


def flat_button(label, bgcolor=AMBER, color="#231603", on_click=None, disabled=False,
                width=None, height=46, size=14):
    btn = ft.Button(
        content=ft.Text(label, color=color, size=size, weight=ft.FontWeight.BOLD),
        bgcolor=bgcolor,
        on_click=on_click,
        disabled=disabled,
        width=width,
        height=height,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
    )
    btn._enabled_bgcolor = bgcolor
    btn._enabled_color = color
    return btn


def set_button_enabled(btn, enabled):
    btn.disabled = not enabled
    if enabled:
        btn.bgcolor = getattr(btn, "_enabled_bgcolor", AMBER)
        btn.content.color = getattr(btn, "_enabled_color", "#231603")
    else:
        btn.bgcolor = DISABLED_BG
        btn.content.color = DISABLED_FG


def option_button(label, on_click=None):
    btn = ft.Button(
        content=ft.Text(label, color=INK, size=13.5),
        bgcolor=PANEL_2,
        on_click=on_click,
        style=ft.ButtonStyle(
            shape=ft.RoundedRectangleBorder(radius=10),
            alignment=ft.Alignment.CENTER_LEFT,
            padding=16,
        ),
        width=520,
        height=48,
    )
    return btn


def set_option_state(btn, state):
    """state is one of 'default', 'correct', 'wrong'."""
    if state == "correct":
        btn.bgcolor = "#1E3A36"
        btn.content.color = TEAL
    elif state == "wrong":
        btn.bgcolor = "#3A2224"
        btn.content.color = CORAL
    else:
        btn.bgcolor = PANEL_2
        btn.content.color = INK


def section_label(text, right_text=""):
    return ft.Row(
        controls=[
            ft.Text(text.upper(), color=MUTED, size=11, weight=ft.FontWeight.BOLD),
            ft.Text(right_text, color=MUTED, size=11),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )


def rank_bar(xp, rank, next_rank, width=520):
    span = max(1, (next_rank["min"] if next_rank else rank["min"] + 1) - rank["min"])
    progressed = min(1.0, max(0.0, (xp - rank["min"]) / span))
    sub_text = f"{next_rank['min'] - xp} XP to {next_rank['name']}" if next_rank else "Top rank reached"
    return ft.Column(
        controls=[
            ft.Row(
                controls=[
                    ft.Text(f"{rank['icon']} {rank['name']}", size=20, weight=ft.FontWeight.BOLD, color=INK),
                    ft.Text(f"{xp} XP", size=13, color=AMBER),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.ProgressBar(value=progressed, color=AMBER, bgcolor=PANEL_2, bar_height=8, width=width),
            ft.Text(sub_text, size=11.5, color=MUTED),
        ],
        spacing=6,
    )


def mission_card(goal, done_info, on_click):
    status_text = (
        f"\u2713 {done_info['score']}/{done_info['total']} correct" if done_info else "Not started"
    )
    return ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(f"GOAL {goal['id']:02d}", color=goal["color"], size=11, weight=ft.FontWeight.BOLD),
                ft.Text(goal["emoji"], size=22),
                ft.Text(goal["name"], size=12.5, weight=ft.FontWeight.BOLD, color=INK),
                ft.Container(expand=True),
                ft.Text(status_text, size=10, color=TEAL if done_info else MUTED),
            ],
            spacing=4,
            tight=True,
        ),
        bgcolor=PANEL,
        border=ft.Border(
            left=ft.BorderSide(4, goal["color"]),
            top=ft.BorderSide(1, BORDER_LINE),
            right=ft.BorderSide(1, BORDER_LINE),
            bottom=ft.BorderSide(1, BORDER_LINE),
        ),
        border_radius=14,
        padding=14,
        width=176,
        height=124,
        on_click=lambda e, gid=goal["id"]: on_click(gid),
        ink=True,
    )


def leaderboard_row(row, is_you):
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(f"#{row['rank_index']}", color=MUTED, size=12, width=28),
                ft.Text(row["username"] + (" (you)" if is_you else ""), weight=ft.FontWeight.BOLD,
                        color=INK, size=13, expand=True),
                ft.Text(f"{row['xp']} XP \u00b7 {row['badges']} badges", color=AMBER, size=12),
            ],
        ),
        bgcolor=PANEL,
        border=ft.Border.all(1, AMBER if is_you else BORDER_LINE),
        border_radius=12,
        padding=ft.Padding.symmetric(vertical=10, horizontal=14),
    )
