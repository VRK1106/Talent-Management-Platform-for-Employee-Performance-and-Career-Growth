from src.wellbeing import plan_day, light_minutes_saved

DAY = [
    "[11_Natural_Language_Processing.pdf] Core Specification Module",
    "NLP studies how computers understand and generate human language.",
]


def test_no_checkin_keeps_full_plan():
    p = plan_day(DAY, None, 1)
    assert p["steps"] == DAY and p["optional_steps"] == []
    assert (p["focus_minutes"], p["blocks"], p["is_light"]) == (25, 4, False)


def test_calm_keeps_full_plan():
    p = plan_day(DAY, 1, 2)
    assert p["steps"] == DAY and not p["is_light"]


def test_high_stress_lightens_learning_day_but_keeps_reference_pdf():
    p = plan_day(DAY, 5, 1, due_reviews=25)
    assert p["is_light"]
    assert p["steps"] == [DAY[0]]  # the PDF line always stays
    assert p["optional_steps"] == [DAY[1]]
    assert (p["focus_minutes"], p["break_minutes"], p["blocks"]) == (15, 10, 2)
    assert p["review_cap"] == 10
    assert light_minutes_saved(plan_day(DAY, None, 1), p) == 70


def test_exam_and_interview_days_keep_content():
    for day in (5, 6):
        p = plan_day(DAY, 5, day)
        assert p["steps"] == DAY and p["optional_steps"] == []
        assert not p["is_learning_day"]


def test_handles_string_and_empty_tasks():
    assert plan_day("[a.pdf] Read", 4, 1)["steps"] == ["[a.pdf] Read"]
    assert plan_day([], 4, 1)["steps"] == []
    assert plan_day(None, 3, 1)["blocks"] == 3
