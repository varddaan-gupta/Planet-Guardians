"""Reusable Flet control builders and style helpers for the full app
rebuild (sidebar shell, dashboard, SDGs, missions, achievements, inventory,
statistics, leaderboard, recent activity, settings)."""

import flet as ft

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
INK = "#F2E9D8"
VOID = "#0B0E1C"
PANEL = "#141936"
PANEL_2 = "#1B2145"
SIDEBAR = "#0E1230"
BORDER_LINE = "#262C4C"
AMBER = "#E8A33D"
TEAL = "#3FA796"
CORAL = "#E1574C"
MUTED = "#9AA1C2"
PURPLE = "#8B7CF6"
BLUE = "#3E9BE8"
DISABLED_BG = "#33384F"
DISABLED_FG = "#767B96"

RARITY_COLORS = {
    "common": MUTED,
    "uncommon": TEAL,
    "rare": BLUE,
    "epic": PURPLE,
    "legendary": AMBER,
}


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
    return ft.Button(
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


def set_option_state(btn, state):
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


def progress_ring(pct, color=AMBER, size=64, track=PANEL_2, label_size=13):
    pct = max(0, min(100, pct))
    return ft.Stack(
        controls=[
            ft.ProgressRing(value=pct / 100, width=size, height=size, color=color,
                             bgcolor=track, stroke_width=max(4, size // 12)),
            ft.Container(
                content=ft.Text(f"{pct}%", size=label_size, weight=ft.FontWeight.BOLD, color=INK),
                alignment=ft.Alignment.CENTER,
                width=size, height=size,
            ),
        ],
        width=size, height=size,
    )


def rank_bar(xp, rank, next_rank, level, width=None):
    span = max(1, (next_rank["min"] if next_rank else rank["min"] + 1) - rank["min"])
    progressed = min(1.0, max(0.0, (xp - rank["min"]) / span))
    sub_text = f"{next_rank['min'] - xp} XP to {next_rank['name']}" if next_rank else "Top rank reached"
    return ft.Column(
        controls=[
            ft.Row(
                controls=[
                    ft.Text(f"Level {level}", size=13, color=MUTED),
                    ft.Text(f"{xp} XP", size=13, color=AMBER),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Text(f"{rank['icon']} {rank['name']}", size=20, weight=ft.FontWeight.BOLD, color=INK),
            ft.ProgressBar(value=progressed, color=AMBER, bgcolor=PANEL_2, bar_height=8, width=width),
            ft.Text(sub_text, size=11.5, color=MUTED),
        ],
        spacing=6,
    )


def avatar_widget(avatar, size=60, ring_color=None):
    return ft.Container(
        content=ft.Text(avatar["emoji"], size=size * 0.5, text_align=ft.TextAlign.CENTER),
        width=size, height=size,
        bgcolor=PANEL_2,
        border=ft.Border.all(2, ring_color or avatar["color"]),
        border_radius=size,
        alignment=ft.Alignment.CENTER,
    )


def stat_card(icon, label, value, sub=None, accent=AMBER, width=None):
    controls = [
        ft.Text(icon, size=20),
        ft.Text(label, size=11.5, color=MUTED),
        ft.Text(str(value), size=22, weight=ft.FontWeight.BOLD, color=accent),
    ]
    if sub:
        controls.append(ft.Text(sub, size=10.5, color=MUTED))
    return card(controls, width=width, spacing=4)


def mission_card(goal, done_info, on_click):
    pct = 0
    if done_info:
        pct = round(done_info["score"] / done_info["total"] * 100)
    status_text = f"\u2713 {done_info['score']}/{done_info['total']} correct" if done_info else "Not started"
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Column(
                    controls=[
                        ft.Text(f"GOAL {goal['id']:02d}", color=goal["color"], size=11,
                                weight=ft.FontWeight.BOLD),
                        ft.Text(goal["emoji"], size=20),
                        ft.Text(goal["name"], size=12, weight=ft.FontWeight.BOLD, color=INK, width=110),
                        ft.Text(status_text, size=9.5, color=TEAL if done_info else MUTED),
                    ],
                    spacing=3,
                    expand=True,
                ),
                progress_ring(pct, color=goal["color"], size=46, label_size=10.5),
            ],
        ),
        bgcolor=PANEL,
        border=ft.Border(
            left=ft.BorderSide(4, goal["color"]),
            top=ft.BorderSide(1, BORDER_LINE), right=ft.BorderSide(1, BORDER_LINE),
            bottom=ft.BorderSide(1, BORDER_LINE),
        ),
        border_radius=14,
        padding=12,
        width=210,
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


def achievement_card(ach, unlocked, progress_text=None):
    return card(
        [
            ft.Row(
                controls=[
                    ft.Text(ach["icon"], size=22),
                    ft.Container(
                        content=ft.Text("Unlocked" if unlocked else "Locked", size=9.5,
                                        color="#0B0E1C" if unlocked else MUTED, weight=ft.FontWeight.BOLD),
                        bgcolor=TEAL if unlocked else PANEL_2,
                        border_radius=8, padding=ft.Padding.symmetric(vertical=3, horizontal=8),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Text(ach["name"], size=13.5, weight=ft.FontWeight.BOLD, color=INK),
            ft.Text(ach["desc"], size=10.5, color=MUTED),
            ft.Text(progress_text, size=9.5, color=AMBER) if progress_text else ft.Container(),
        ],
        width=200,
        border_color=TEAL if unlocked else BORDER_LINE,
        spacing=6,
    )


def inventory_item_card(icon, name, kind_label, rarity, quantity=None):
    rarity_color = RARITY_COLORS.get(rarity.lower(), MUTED)
    return card(
        [
            ft.Row(
                controls=[
                    ft.Text(icon, size=28),
                    ft.Text(f"x{quantity}", size=11, color=MUTED) if quantity else ft.Container(),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.Text(name, size=12.5, weight=ft.FontWeight.BOLD, color=INK),
            ft.Text(kind_label, size=10, color=MUTED),
            ft.Container(
                content=ft.Text(rarity.title(), size=9, color="#0B0E1C", weight=ft.FontWeight.BOLD),
                bgcolor=rarity_color, border_radius=8,
                padding=ft.Padding.symmetric(vertical=3, horizontal=8),
            ),
        ],
        width=170,
        spacing=6,
    )


def activity_row(text, when):
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(text, size=12.5, color=INK, expand=True),
                ft.Text(when, size=10.5, color=MUTED),
            ],
        ),
        bgcolor=PANEL,
        border=ft.Border.all(1, BORDER_LINE),
        border_radius=10,
        padding=ft.Padding.symmetric(vertical=10, horizontal=14),
    )


def sidebar_nav_item(icon, label, selected, on_click):
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(icon, size=16),
                ft.Text(label, size=13, weight=ft.FontWeight.BOLD if selected else ft.FontWeight.NORMAL,
                        color=INK if selected else MUTED),
            ],
            spacing=10,
        ),
        bgcolor=PANEL_2 if selected else None,
        border_radius=10,
        padding=ft.Padding.symmetric(vertical=11, horizontal=14),
        on_click=lambda e: on_click(),
        ink=True,
    )