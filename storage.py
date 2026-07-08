"""Local persistent storage for player profiles and the leaderboard.

Everything is stored as plain JSON files under ~/.sdg_quest/ so progress
survives between runs of the app without needing a database or server.
"""

import json
from pathlib import Path

DATA_DIR = Path.home() / ".sdg_quest"
PROFILES_DIR = DATA_DIR / "profiles"
LEADERBOARD_FILE = DATA_DIR / "leaderboard.json"


def _ensure_dirs():
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)


def fresh_profile(username):
    return {
        "username": username,
        "xp": 0,
        "completed": {},        # goal_id (str) -> {"score": int, "total": int}
        "badges": [],
        "streak": 0,
        "best_streak": 0,
        "had_perfect": False,
        "ai_questions_answered": 0,
        "good_reflections": 0,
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
            return fresh
        except Exception:
            pass
    return fresh_profile(username)


def save_profile(profile):
    _ensure_dirs()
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
