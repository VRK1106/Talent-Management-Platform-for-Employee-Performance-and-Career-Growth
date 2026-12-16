"""Exam Stress Mode: daily stress check-ins and a lighter, step-by-step study day.

The weekly study plan is shared by every student in a domain, so this module
never changes it. The lighter day is computed per student at render time from
that student's latest check-in.
"""
import re
from datetime import date, timedelta

from src.users import _DB_PATH, get_db_connection

LEVELS = {
    1: ("😌", "Calm"),
    2: ("🙂", "Okay"),
    3: ("😐", "A bit tense"),
    4: ("😟", "Stressed"),
    5: ("😫", "Overwhelmed"),
}

_DOC_REF = re.compile(r"\[[^\]]+\.pdf\]", re.IGNORECASE)


def save_checkin(user_id: str, level: int, sprint_day: int | None = None, on: date | None = None) -> None:
    """Record today's stress level for a student; a second check-in the same day replaces the first."""
    if level not in LEVELS:
        raise ValueError("level must be an integer from 1 to 5")
    day = (on or date.today()).isoformat()
    conn = get_db_connection(_DB_PATH)
    try:
        conn.execute(
            """
            INSERT INTO stress_checkins (user_id, checkin_date, sprint_day, level)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, checkin_date)
            DO UPDATE SET level = excluded.level, sprint_day = excluded.sprint_day, created_at = CURRENT_TIMESTAMP
            """,
            (user_id, day, sprint_day, level),
        )
        conn.commit()
    finally:
        conn.close()


def get_recent_checkins(user_id: str, days: int = 7, today: date | None = None) -> list[dict]:
    """Return one entry per calendar day for the last `days` days, oldest first; level is None when skipped."""
    today = today or date.today()
    start = today - timedelta(days=days - 1)
    conn = get_db_connection(_DB_PATH)
    try:
        rows = conn.execute(
            "SELECT checkin_date, level FROM stress_checkins WHERE user_id = ? AND checkin_date >= ?",
            (user_id, start.isoformat()),
        ).fetchall()
    finally:
        conn.close()
    by_day = {r[0]: r[1] for r in rows}
    out = []
    for i in range(days):
        d = start + timedelta(days=i)
        lvl = by_day.get(d.isoformat())
        out.append({
            "date": d.isoformat(),
            "label": d.strftime("%a"),
            "level": lvl,
            "emoji": LEVELS[lvl][0] if lvl else "·",
        })
    return out


def plan_day(day_tasks, level: int | None, current_day: int, due_reviews: int = 0) -> dict:
    """Shape today's study load to the student's stress level.

    Days 1-4 are learning days: at level 4-5 only half of the extra study lines stay
    (the line naming the day's reference PDF always stays), the rest become optional.
    Days 5-6 (gateway exam, voice interview) keep their content and only change pacing.
    """
    items = day_tasks if isinstance(day_tasks, list) else ([day_tasks] if day_tasks else [])
    items = [str(t).strip() for t in items if str(t).strip()]
    heavy = level is not None and level >= 4

    if level is None or level <= 2:
        focus, rest, blocks = 25, 5, 4
    elif level == 3:
        focus, rest, blocks = 25, 5, 3
    else:
        focus, rest, blocks = 15, 10, 2

    keep, optional = list(items), []
    if heavy and 1 <= current_day <= 4:
        anchors = [t for t in items if _DOC_REF.search(t)]
        others = [t for t in items if not _DOC_REF.search(t)]
        n_keep = len(others) // 2
        keep = anchors + others[:n_keep]
        optional = others[n_keep:]

    review_cap = min(due_reviews, 10) if heavy else due_reviews

    if level is None:
        message = "Check in to shape today's plan to how you feel."
    elif heavy:
        message = (
            f"Lighter day: {blocks} short focus blocks of {focus} min with {rest} min breaks. "
            "Only the essentials stay on today's list. Small steps still count."
        )
    elif level == 3:
        message = f"Steady pace: {blocks} focus blocks of {focus} min. Take every break."
    else:
        message = f"Full plan: {blocks} focus blocks of {focus} min with {rest} min breaks."

    return {
        "level": level,
        "emoji": LEVELS[level][0] if level else None,
        "label": LEVELS[level][1] if level else None,
        "is_light": heavy,
        "focus_minutes": focus,
        "break_minutes": rest,
        "blocks": blocks,
        "total_minutes": blocks * focus,
        "steps": keep,
        "optional_steps": optional,
        "due_reviews": due_reviews,
        "review_cap": review_cap,
        "message": message,
        "is_learning_day": 1 <= current_day <= 4,
    }


def light_minutes_saved(normal: dict, today: dict) -> int:
    """Minutes of planned focus time removed versus a normal day (for the banner)."""
    return max(0, normal["total_minutes"] - today["total_minutes"])


def levels_for_template() -> list[dict]:
    return [{"value": k, "emoji": e, "label": l} for k, (e, l) in LEVELS.items()]

