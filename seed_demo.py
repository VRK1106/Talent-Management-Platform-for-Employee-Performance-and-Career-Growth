"""Seed StudySphere with a ready-to-explore demo (safe to run many times).

Creates:
  * Teacher login  teacher / teach-demo   (admin role)
  * Student login  student / learn-demo   (trainee role)
  * The four sample PDFs in demo/documents, copied to DOCUMENTS_DIR and indexed for search
  * A Week 1 study sprint built from those PDFs, with a Day 5 gateway exam
  * A completed practice quiz with two wrong answers, so weak concepts and review cards show up
  * Five days of Exam Stress Mode check-ins for the student
  * A welcome announcement (no email is sent)

Usage:  python seed_demo.py
"""
from __future__ import annotations

import json
import shutil
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path

from src.config import DOCUMENTS_DIR
from src.users import _DB_PATH, add_user, check_user_exists, init_db

ROOT = Path(__file__).resolve().parent
DEMO_DOCS = ROOT / "demo" / "documents"

TEACHER = ("teacher", "teacher@studysphere.demo", "Ms. Rao (Demo Teacher)", "teach-demo", "admin")
STUDENT = ("student", "student@studysphere.demo", "Aarav (Demo Student)", "learn-demo", "trainee")

PDFS = [
    "8_Advanced_Artificial_Intelligence.pdf",
    "9_Machine_Learning_Fundamentals.pdf",
    "10_Neural_Networks_Deep_Learning.pdf",
    "11_Natural_Language_Processing.pdf",
]

GATEWAY_QUESTIONS = [
    {"question": "Which kind of learning trains a model on labelled examples?", "type": "mcq", "marks": 10,
     "options": ["Supervised learning", "Unsupervised learning", "Reinforcement learning", "Clustering"],
     "correct_answer": "Supervised learning"},
    {"question": "What does overfitting mean for a machine learning model?", "type": "mcq", "marks": 10,
     "options": ["It memorises training data and does poorly on new data", "It trains too fast",
                 "It uses too little memory", "It cannot read numbers"],
     "correct_answer": "It memorises training data and does poorly on new data"},
    {"question": "In a neural network, what does backpropagation update?", "type": "mcq", "marks": 10,
     "options": ["The weights", "The training data", "The number of layers", "The labels"],
     "correct_answer": "The weights"},
    {"question": "What is tokenization in natural language processing?", "type": "mcq", "marks": 10,
     "options": ["Splitting text into smaller units such as words", "Translating text", "Encrypting text",
                 "Counting pages"],
     "correct_answer": "Splitting text into smaller units such as words"},
    {"question": "Which architecture powers most modern large language models?", "type": "mcq", "marks": 10,
     "options": ["Transformers", "Decision trees", "Linear regression", "k-means"],
     "correct_answer": "Transformers"},
]

PRACTICE_QUESTIONS = [
    {"question": "Name one way regularization (L1 or L2) helps a model.", "type": "mcq", "marks": 10,
     "options": ["It reduces overfitting", "It adds more data", "It removes labels", "It speeds up the GPU"],
     "correct_answer": "It reduces overfitting"},
    {"question": "What does a neural network activation function add?", "type": "mcq", "marks": 10,
     "options": ["Non-linearity", "More training data", "Labels", "Storage"],
     "correct_answer": "Non-linearity"},
    {"question": "Supervised learning needs which kind of training data?", "type": "mcq", "marks": 10,
     "options": ["Labelled data", "No data", "Only images", "Only text"],
     "correct_answer": "Labelled data"},
]
# The demo student gets questions 0 and 1 wrong, so "regularization" and "neural networks" show as weak.
PRACTICE_ANSWERS = {0: "It adds more data", 1: "Labels", 2: "Labelled data"}

STRESS_HISTORY = [2, 3, 4, 3, 5]  # oldest to newest; today is left for the visitor to check in


def log(msg: str) -> None:
    print(f"[seed] {msg}", flush=True)


def lock_default_admin() -> None:
    """init_db() creates admin / admin123 on an empty database. That password is widely known,
    so on a seeded demo it is replaced with a random one nobody is told (use the teacher login)."""
    import secrets
    from src.users import get_db_connection, update_user, verify_user
    user = verify_user("admin", "admin123")
    if not user:
        return
    update_user("admin", user["full_name"], user["email"], user.get("domain") or "general", "admin",
                password_plain=secrets.token_urlsafe(24))
    # update_user also keeps a plain-text copy; do not leave the random password readable.
    conn = get_db_connection()
    try:
        conn.execute("UPDATE users SET password_plain = NULL WHERE employee_id = 'admin'")
        conn.commit()
    finally:
        conn.close()
    log("default admin password replaced with a random secret")


def seed_users() -> None:
    for emp_id, email, name, password, role in (TEACHER, STUDENT):
        if check_user_exists(emp_id):
            log(f"user {emp_id} exists")
            continue
        ok, msg = add_user(emp_id, email, name, "general", password, role=role)
        log(f"user {emp_id}: {msg}")
        if not ok:
            raise SystemExit(f"could not create {emp_id}: {msg}")


def seed_documents() -> None:
    from src.embeddings import embed_documents
    from src.ingest import chunk_pages, extract_pages, file_hash
    from src.vectorstore import add_chunks, ingested_hashes

    target = Path(DOCUMENTS_DIR)
    target.mkdir(parents=True, exist_ok=True)
    known = ingested_hashes()
    for name in PDFS:
        src = DEMO_DOCS / name
        data = src.read_bytes()
        dest = target / name
        if not dest.exists():
            shutil.copyfile(src, dest)
        digest = file_hash(data)
        if digest in known:
            log(f"{name} already indexed")
            continue
        chunks = chunk_pages(extract_pages(BytesIO(data)), name)
        texts = [c["text"] for c in chunks]
        vectors = []
        for i in range(0, len(texts), 32):
            vectors.extend(embed_documents(texts[i:i + 32]))
        log(f"{name}: indexed {add_chunks(chunks, vectors, digest)} chunks")


def _exam_id_by_title(title: str) -> int | None:
    from src.exams import get_all_exams
    for e in get_all_exams(include_gateway=True):
        if e.get("title") == title:
            return e["exam_id"]
    return None


def seed_sprint() -> None:
    from src.exams import add_exam_and_get_id
    from src.sprints import get_study_plan, save_study_plan

    title = "Week 1 · Day 5 Gateway Exam: AI Foundations"
    exam_id = _exam_id_by_title(title)
    if exam_id is None:
        exam_id = add_exam_and_get_id(title, "Gateway check for the Week 1 AI Foundations sprint.", 50,
                                      GATEWAY_QUESTIONS, {"is_sprint_gateway": True})
        log(f"gateway exam created ({exam_id})")

    existing = get_study_plan(domain="general", week_number=1)
    if existing and existing.get("title") == "AI Foundations Sprint":
        log("study plan exists")
        return
    tasks = {
        "day1": ["[8_Advanced_Artificial_Intelligence.pdf] What AI systems can do",
                 "Read Section 1 and list three real AI applications you use.",
                 "Write one sentence on how AI differs from normal programs.",
                 "Ask the AI assistant to explain one term you found hard."],
        "day2": ["[9_Machine_Learning_Fundamentals.pdf] How machines learn from data",
                 "Compare supervised and unsupervised learning with one example each.",
                 "Explain overfitting in your own words.",
                 "Do five review cards in Daily Review."],
        "day3": ["[10_Neural_Networks_Deep_Learning.pdf] Inside a neural network",
                 "Sketch a network with an input, hidden and output layer.",
                 "Describe what backpropagation changes.",
                 "Use Explain simpler on any answer that felt too technical."],
        "day4": ["[11_Natural_Language_Processing.pdf] How computers read language",
                 "Tokenize one sentence by hand.",
                 "Find out why transformers changed NLP.",
                 "Summarise the week in five bullet points."],
    }
    save_study_plan("general", 1, "AI Foundations Sprint", json.dumps(tasks), str(exam_id),
                    "Explain to an interviewer how a model learns from data and how you would stop it overfitting.",
                    json.dumps(PDFS))
    log("study plan saved and assigned")


def seed_practice_result() -> None:
    from src.exams import add_exam_and_get_id, assign_exam, get_assignments_for_trainee, submit_exam_answers

    title = "Practice Quiz: Models and Networks"
    exam_id = _exam_id_by_title(title) or add_exam_and_get_id(
        title, "Short practice quiz.", 30, PRACTICE_QUESTIONS, {})
    done = [a for a in get_assignments_for_trainee(STUDENT[0])
            if a.get("exam_id") == exam_id and a.get("status") != "assigned"]
    if done:
        log("practice result exists")
        return
    assign_exam(exam_id, STUDENT[0], (date.today() + timedelta(days=7)).isoformat())
    assignment = next(a for a in get_assignments_for_trainee(STUDENT[0]) if a.get("exam_id") == exam_id)
    breakdown, total = [], 0.0
    for i, q in enumerate(PRACTICE_QUESTIONS):
        right = PRACTICE_ANSWERS[i] == q["correct_answer"]
        score = float(q["marks"]) if right else 0.0
        total += score
        breakdown.append({"index": i, "score": score,
                          "feedback": "Correct." if right else f"Not quite. The answer is: {q['correct_answer']}."})
    feedback = {"overall_comments": f"Completed test with a total score of {total} / 30.", "questions": breakdown}
    submit_exam_answers(assignment["assignment_id"], PRACTICE_ANSWERS, total, json.dumps(feedback))
    log(f"practice quiz graded: {total}/30")


def seed_checkins() -> None:
    from src.wellbeing import save_checkin
    today = date.today()
    for back, level in zip(range(len(STRESS_HISTORY), 0, -1), STRESS_HISTORY):
        save_checkin(STUDENT[0], level, 1, on=today - timedelta(days=back))
    log("stress check-ins saved")


def seed_announcement() -> None:
    from src.exams import add_announcement, get_all_announcements
    title = "Welcome to StudySphere"
    if any(a.get("title") == title for a in get_all_announcements()):
        return
    add_announcement(title, "Your Week 1 AI Foundations sprint is ready. Check in on Exam Stress Mode each "
                            "morning, and use Explain simpler whenever an answer feels too hard.", send_email=False)
    log("announcement added")


def main() -> None:
    from src.chats import init_chats_db
    from src.exams import init_exams_db
    from src.fsrs_scheduler import init_fsrs_db, populate_items_from_exams

    init_db(); init_exams_db(); init_chats_db(); init_fsrs_db()
    seed_users()
    lock_default_admin()
    seed_documents()
    seed_sprint()
    seed_practice_result()
    populate_items_from_exams()
    seed_checkins()
    seed_announcement()
    log(f"done (database: {_DB_PATH})")


if __name__ == "__main__":
    main()
