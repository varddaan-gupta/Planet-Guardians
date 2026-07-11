"""Local persistent storage for player profiles and the leaderboard.

Everything is stored as plain JSON files under ~/.sdg_quest/ so progress
survives between runs of the app without needing a database or server.
"""

import json
from datetime import date
from pathlib import Path

DATA_DIR = Path.home() / ".sdg_quest"
PROFILES_DIR = DATA_DIR / "profiles"
LEADERBOARD_FILE = DATA_DIR / "leaderboard.json"

MAX_ACTIVITY_LOG = 30
MAX_XP_HISTORY = 30


def _ensure_dirs():
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def fresh_profile(username):
    return {
        "username": username,
        "full_name": "",
        "email": "",
        "age": "",
        "avatar": "eco",
        "onboarded": False,

        "xp": 0,
        "coins": 0,
        "completed": {},          # goal_id (str) -> {"score": int, "total": int}
        "badges": [],
        "streak": 0,              # current in-quiz correct-answer streak
        "best_streak": 0,
        "had_perfect": False,
        "total_correct": 0,
        "total_attempts": 0,

        "ai_questions_answered": 0,
        "good_reflections": 0,

        "rewards_collected": 0,
        "avatars_unlocked": ["eco"],

        "last_login_date": "",
        "login_streak": 0,

        "activity_log": [],       # list of {"text": str, "ts": iso-date}
        "xp_history": [],         # list of {"date": iso-date, "xp": int}
    }


def load_profile(username):
    _ensure_dirs()
    path = PROFILES_DIR / f"{username}.json"
    if path.exists():
        try:
            data = json.loads(path.read_text())
            # Backfill any keys added in later versions of the app.
            fresh = fresh_profile(username)
            fresh.update(data)
            profile = fresh
        except Exception:
            profile = fresh_profile(username)
    else:
        profile = fresh_profile(username)

    _apply_daily_login(profile)
    return profile


def _apply_daily_login(profile):
    today = date.today().isoformat()
    last = profile.get("last_login_date", "")
    if last == today:
        return  # already counted today
    if last:
        try:
            gap = (date.fromisoformat(today) - date.fromisoformat(last)).days
        except Exception:
            gap = None
        if gap == 1:
            profile["login_streak"] = profile.get("login_streak", 0) + 1
        elif gap != 0:
            profile["login_streak"] = 1
    else:
        profile["login_streak"] = 1
    profile["last_login_date"] = today


def record_activity(profile, text):
    log = profile.setdefault("activity_log", [])
    log.insert(0, {"text": text, "ts": date.today().isoformat()})
    del log[MAX_ACTIVITY_LOG:]


def record_xp_snapshot(profile):
    history = profile.setdefault("xp_history", [])
    today = date.today().isoformat()
    if history and history[-1]["date"] == today:
        history[-1]["xp"] = profile["xp"]
    else:
        history.append({"date": today, "xp": profile["xp"]})
    del history[:-MAX_XP_HISTORY]


def save_profile(profile):
    _ensure_dirs()
    record_xp_snapshot(profile)
    path = PROFILES_DIR / f"{profile['username']}.json"
    path.write_text(json.dumps(profile, indent=2))
    _update_leaderboard(profile)


def _update_leaderboard(profile):
    board = {}
    if LEADERBOARD_FILE.exists():
        try:
            board = json.loads(LEADERBOARD_FILE.read_text())
        except Exception:
            board = {}
    board[profile["username"]] = {
        "username": profile["username"],
        "xp": profile["xp"],
        "badges": len(profile.get("badges", [])),
        "avatar": profile.get("avatar", "eco"),
    }
    LEADERBOARD_FILE.write_text(json.dumps(board, indent=2))


def load_leaderboard(limit=12):
    if not LEADERBOARD_FILE.exists():
        return []
    try:
        board = json.loads(LEADERBOARD_FILE.read_text())
    except Exception:
        return []
    rows = list(board.values())
    rows.sort(key=lambda r: -r.get("xp", 0))
    return rows[:limit]