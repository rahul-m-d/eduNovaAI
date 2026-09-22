from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from datetime import datetime
from pathlib import Path
from functools import lru_cache
import json
import os
import re
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("EDUNOVA_SECRET_KEY") or os.environ.get("FLASK_SECRET_KEY") or "dev-secret-key-change-me"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "edunova.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT
        )
        """
    )

    schema_sql = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='student_profiles'"
    ).fetchone()
    needs_rebuild = False
    if schema_sql:
        table_sql = str(schema_sql[0] or "").lower()
        if "check (id = 1)" in table_sql or "create table student_profiles (" in table_sql and "user_id" in table_sql and "unique" not in table_sql:
            needs_rebuild = True

    if needs_rebuild:
        conn.execute("ALTER TABLE student_profiles RENAME TO student_profiles_old")
        conn.execute(
            """
            CREATE TABLE student_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE,
                education TEXT,
                marks REAL,
                course TEXT,
                location TEXT,
                budget REAL,
                interests TEXT,
                category TEXT DEFAULT 'General',
                scholarship_interest TEXT,
                exam_focus TEXT,
                assessment_result TEXT,
                updated_at TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO student_profiles (
                id, user_id, education, marks, course, location, budget, interests,
                category, scholarship_interest, exam_focus, assessment_result, updated_at
            )
            SELECT id, user_id, education, marks, course, location, budget, interests,
                   category, scholarship_interest, exam_focus, assessment_result, updated_at
            FROM student_profiles_old
            """
        )
        conn.execute("DROP TABLE student_profiles_old")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS student_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE,
            education TEXT,
            marks REAL,
            course TEXT,
            location TEXT,
            budget REAL,
            interests TEXT,
            category TEXT DEFAULT 'General',
            gender TEXT,
            scholarship_interest TEXT,
            exam_focus TEXT,
            assessment_result TEXT,
            updated_at TEXT
        )
        """
    )

    columns = [row[1] for row in conn.execute("PRAGMA table_info(student_profiles)").fetchall()]
    if "assessment_result" not in columns:
        conn.execute("ALTER TABLE student_profiles ADD COLUMN assessment_result TEXT")
    if "user_id" not in columns:
        conn.execute("ALTER TABLE student_profiles ADD COLUMN user_id INTEGER")
    if "gender" not in columns:
        conn.execute("ALTER TABLE student_profiles ADD COLUMN gender TEXT")

    try:
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_student_profiles_user_id ON student_profiles(user_id)")
    except sqlite3.IntegrityError:
        conn.rollback()
        conn.execute("DELETE FROM student_profiles WHERE rowid NOT IN (SELECT MIN(rowid) FROM student_profiles GROUP BY user_id)")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_student_profiles_user_id ON student_profiles(user_id)")

    conn.commit()
    conn.close()


def get_db_connection():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None

    conn = get_db_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return row


def load_student_profile_from_db(user_id=None):
    conn = get_db_connection()
    if user_id is None:
        row = conn.execute("SELECT * FROM student_profiles ORDER BY id LIMIT 1").fetchone()
    else:
        row = conn.execute("SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if not row:
        return {}

    keys = set(row.keys())
    assessment_result = row["assessment_result"] if "assessment_result" in keys else None
    if assessment_result:
        try:
            assessment_result = json.loads(assessment_result)
        except (TypeError, ValueError):
            assessment_result = None

    return {
        "education": row["education"],
        "marks": row["marks"],
        "course": row["course"],
        "location": row["location"],
        "budget": row["budget"],
        "interests": row["interests"],
        "category": row["category"],
        "gender": row["gender"] if "gender" in keys else "",
        "scholarship_interest": row["scholarship_interest"] if "scholarship_interest" in keys else "",
        "exam_focus": row["exam_focus"] if "exam_focus" in keys else "",
        "assessment_result": assessment_result,
        "updated_at": row["updated_at"],
    }


def persist_student_profile(profile, user_id=None):
    conn = get_db_connection()
    assessment_payload = profile.get("assessment_result")
    assessment_text = json.dumps(assessment_payload) if assessment_payload else None

    if user_id is None:
        existing = conn.execute("SELECT id FROM student_profiles ORDER BY id LIMIT 1").fetchone()
        if existing:
            conn.execute(
                """
                UPDATE student_profiles
                SET education = ?, marks = ?, course = ?, location = ?, budget = ?, interests = ?,
                    category = ?, gender = ?, scholarship_interest = ?, exam_focus = ?, assessment_result = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    profile.get("education", ""),
                    profile.get("marks", 0),
                    profile.get("course", ""),
                    profile.get("location", ""),
                    profile.get("budget", 0),
                    profile.get("interests", ""),
                    profile.get("category", "General"),
                    profile.get("gender", ""),
                    profile.get("scholarship_interest", ""),
                    profile.get("exam_focus", ""),
                    assessment_text,
                    profile.get("updated_at", datetime.now().isoformat()),
                    existing["id"],
                )
            )
        else:
            conn.execute(
                """
                INSERT INTO student_profiles (
                    education, marks, course, location, budget, interests,
                    category, gender, scholarship_interest, exam_focus, assessment_result, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile.get("education", ""),
                    profile.get("marks", 0),
                    profile.get("course", ""),
                    profile.get("location", ""),
                    profile.get("budget", 0),
                    profile.get("interests", ""),
                    profile.get("category", "General"),
                    profile.get("gender", ""),
                    profile.get("scholarship_interest", ""),
                    profile.get("exam_focus", ""),
                    assessment_text,
                    profile.get("updated_at", datetime.now().isoformat()),
                )
            )
    else:
        conn.execute(
            """
            INSERT INTO student_profiles (
                user_id, education, marks, course, location, budget, interests,
                category, gender, scholarship_interest, exam_focus, assessment_result, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                education = excluded.education,
                marks = excluded.marks,
                course = excluded.course,
                location = excluded.location,
                budget = excluded.budget,
                interests = excluded.interests,
                category = excluded.category,
                gender = excluded.gender,
                scholarship_interest = excluded.scholarship_interest,
                exam_focus = excluded.exam_focus,
                assessment_result = excluded.assessment_result,
                updated_at = excluded.updated_at
            """,
            (
                user_id,
                profile.get("education", ""),
                profile.get("marks", 0),
                profile.get("course", ""),
                profile.get("location", ""),
                profile.get("budget", 0),
                profile.get("interests", ""),
                profile.get("category", "General"),
                profile.get("gender", ""),
                profile.get("scholarship_interest", ""),
                profile.get("exam_focus", ""),
                assessment_text,
                profile.get("updated_at", datetime.now().isoformat()),
            )
        )
    conn.commit()
    conn.close()


init_db()


def normalize_text(value):
    return str(value or "").strip().lower()


def parse_fee(value):
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value or "").lower()
    if not text:
        return 0.0

    numbers = re.findall(r"\d+\.?\d*", text)
    if not numbers:
        return 0.0

    number = float(numbers[0])
    if "lakh" in text or "lac" in text:
        return number * 100000
    if "crore" in text or "cr" in text:
        return number * 10000000
    if "thousand" in text or "k" in text:
        return number * 1000
    return number


@lru_cache(maxsize=None)
def load_json(path):
    path = str(path)
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


# =========================================================
# DEMO EDUCATION DATABASE
# =========================================================
# Later we can replace this with your real college database.

FALLBACK_COLLEGES = [
    {
        "name": "Christ University",
        "location": "Bangalore",
        "courses": ["BCA", "BBA", "B.Com", "BA"],
        "fees": 95000,
        "type": "University",
        "eligibility": 50,
        "entrance": "University admission process",
        "website": "https://christuniversity.in"
    },
    {
        "name": "Kristu Jayanti College",
        "location": "Bangalore",
        "courses": ["BCA", "BBA", "B.Com"],
        "fees": 85000,
        "type": "Autonomous College",
        "eligibility": 45,
        "entrance": "College admission process",
        "website": "https://kristujayanti.edu.in"
    },
    {
        "name": "Presidency University",
        "location": "Bangalore",
        "courses": ["BCA", "B.Tech", "BBA", "B.Com"],
        "fees": 110000,
        "type": "University",
        "eligibility": 50,
        "entrance": "University admission process",
        "website": "https://presidencyuniversity.in"
    },
    {
        "name": "Acharya Institute of Technology",
        "location": "Bangalore",
        "courses": ["BCA", "B.Tech", "BBA"],
        "fees": 90000,
        "type": "Engineering College",
        "eligibility": 45,
        "entrance": "KCET / COMEDK / Management",
        "website": "https://www.acharya.ac.in"
    },
    {
        "name": "Jain University",
        "location": "Bangalore",
        "courses": ["BCA", "BBA", "B.Com", "B.Tech"],
        "fees": 125000,
        "type": "University",
        "eligibility": 50,
        "entrance": "University admission process",
        "website": "https://www.jainuniversity.ac.in"
    },
    {
        "name": "REVA University",
        "location": "Bangalore",
        "courses": ["BCA", "B.Tech", "BBA", "B.Com"],
        "fees": 105000,
        "type": "University",
        "eligibility": 50,
        "entrance": "University admission process",
        "website": "https://www.reva.edu.in"
    },
    {
        "name": "Bangalore University",
        "location": "Bangalore",
        "courses": ["BCA", "B.Com", "BA", "BBA"],
        "fees": 45000,
        "type": "Public University",
        "eligibility": 45,
        "entrance": "Merit based",
        "website": "https://www.bangaloreuniversity.ac.in"
    },
    {
        "name": "Mount Carmel College",
        "location": "Bangalore",
        "courses": ["BCA", "BBA", "B.Com", "BA"],
        "fees": 75000,
        "type": "Autonomous College",
        "eligibility": 50,
        "entrance": "College admission process",
        "website": "https://mccblr.edu.in"
    },
    {
        "name": "RV College of Engineering",
        "location": "Bangalore",
        "courses": ["B.Tech", "Computer Science", "AI"],
        "fees": 180000,
        "type": "Autonomous Engineering College",
        "eligibility": 45,
        "entrance": "KCET / COMEDK",
        "website": "https://rvce.edu.in"
    },
    {
        "name": "BMS College of Engineering",
        "location": "Bangalore",
        "courses": ["B.Tech", "Computer Science", "Mechanical", "Electronics"],
        "fees": 170000,
        "type": "Engineering College",
        "eligibility": 45,
        "entrance": "KCET / COMEDK",
        "website": "https://bmsce.ac.in"
    },
    {
        "name": "NITK Surathkal",
        "location": "Mangaluru",
        "courses": ["B.Tech", "Computer Science", "Mechanical", "Civil"],
        "fees": 150000,
        "type": "Government Engineering Institute",
        "eligibility": 60,
        "entrance": "JEE Main / State quota",
        "website": "https://nitk.ac.in"
    },
    {
        "name": "VIT Vellore",
        "location": "Vellore",
        "courses": ["B.Tech", "BCA", "MBA", "B.Des"],
        "fees": 220000,
        "type": "Private University",
        "eligibility": 60,
        "entrance": "VITEEE",
        "website": "https://vit.ac.in"
    }
]


def load_colleges():
    json_data = load_json(DATA_DIR / "colleges.json")
    if json_data:
        colleges = []
        for item in json_data:
            if not isinstance(item, dict):
                continue
            colleges.append({
                "name": item.get("name", "Unknown College"),
                "location": item.get("location", "India"),
                "courses": [
                    c.strip() for c in str(item.get("course", "")).split("/") if c.strip()
                ] or ["General"],
                "fees": parse_fee(item.get("fees", 0)),
                "type": item.get("category", "College"),
                "eligibility": 50,
                "entrance": "Institution process",
                "website": item.get("official_website") or item.get("website") or ""
            })
        if colleges:
            return colleges
    return FALLBACK_COLLEGES


COLLEGES = load_colleges()

ASSESSMENT_QUESTIONS = [
    {
        "id": "logic",
        "text": "I enjoy solving logic, coding, and analytical problems.",
        "weights": {
            "strongly_agree": {"technology": 3, "science": 2},
            "agree": {"technology": 2, "science": 1},
            "neutral": {"technology": 1, "science": 1, "business": 1},
            "disagree": {"business": 1, "law": 1}
        }
    },
    {
        "id": "people",
        "text": "I like working with people, leadership, and communication.",
        "weights": {
            "strongly_agree": {"business": 3, "law": 2},
            "agree": {"business": 2, "law": 1},
            "neutral": {"business": 1, "law": 1, "technology": 1},
            "disagree": {"technology": 1, "science": 1}
        }
    },
    {
        "id": "creativity",
        "text": "I enjoy creative, visual, and design-based work.",
        "weights": {
            "strongly_agree": {"design": 3},
            "agree": {"design": 2, "business": 1},
            "neutral": {"design": 1, "technology": 1},
            "disagree": {"technology": 1, "science": 1, "law": 1}
        }
    },
    {
        "id": "healthcare",
        "text": "I am interested in healthcare, biology, and helping people medically.",
        "weights": {
            "strongly_agree": {"medical": 3, "science": 2},
            "agree": {"medical": 2, "science": 1},
            "neutral": {"science": 1, "technology": 1},
            "disagree": {"technology": 1, "business": 1}
        }
    },
    {
        "id": "structure",
        "text": "I prefer structured, rule-based systems and practical problem solving.",
        "weights": {
            "strongly_agree": {"technology": 2, "law": 2},
            "agree": {"technology": 1, "law": 1, "science": 1},
            "neutral": {"business": 1, "design": 1},
            "disagree": {"design": 1, "medical": 1}
        }
    }
]

COURSE_LIBRARY = load_json(DATA_DIR / "courses.json")
COURSE_KEYWORDS = {
    "bca": ["bca", "bachelor of computer applications", "computer applications", "computer application"],
    "btech": ["b.tech", "btech", "engineering", "computer science", "computer engineering", "technology", "cs"],
    "bba": ["bba", "bachelor of business administration", "business administration", "management", "business"],
    "bcom": ["b.com", "bcom", "commerce", "accounting", "finance", "business studies"],
    "ba": ["ba", "bachelor of arts", "arts", "economics", "social sciences"],
    "bsc": ["bsc", "bachelor of science", "science", "mathematics", "physics", "chemistry"],
    "bdes": ["b.des", "bdes", "design", "fashion design", "visual design", "industrial design"],
    "mba": ["mba", "master of business administration", "business management"],
    "mca": ["mca", "master of computer applications"],
    "law": ["llb", "law", "legal studies"],
    "mbbs": ["mbbs", "medicine", "medical"],
}


def get_course_keywords(course_name):
    text = normalize_text(course_name)
    for canonical, aliases in COURSE_KEYWORDS.items():
        if text in canonical or any(alias in text for alias in aliases):
            return canonical, aliases
    return "other", [text]


def score_course_fit(preferred_course, college_courses):
    if not preferred_course:
        return 0, []

    preferred_tokens = set(re.findall(r"[a-z]+", preferred_course))
    if not preferred_tokens:
        return 0, []

    best_score = 0
    matched_reason = []

    for course in college_courses:
        course_text = normalize_text(course)
        canonical, aliases = get_course_keywords(course_text)
        if preferred_course in course_text or course_text in preferred_course:
            best_score = max(best_score, 35)
            matched_reason.append(f"Strong course match: {course}")
        elif any(token in course_text for token in preferred_tokens if len(token) > 2):
            best_score = max(best_score, 20)
            matched_reason.append(f"Related course area: {course}")
        elif canonical in get_course_keywords(preferred_course)[0]:
            best_score = max(best_score, 18)
            matched_reason.append(f"Aligned study stream: {course}")

    return best_score, matched_reason


# =========================================================
# IN-MEMORY STUDENT PROFILE
# =========================================================
# For now the profile is stored while Flask is running.
#
# Later:
# SQLite / MySQL / PostgreSQL
# =========================================================

student_profile = load_student_profile_from_db()


def filter_scholarships(profile):
    scholarship_data = load_json(DATA_DIR / "scholarships.json")
    if not scholarship_data:
        return []

    interest = normalize_text(profile.get("scholarship_interest") or profile.get("interests") or "")
    course = normalize_text(profile.get("course") or "")
    interests = normalize_text(profile.get("interests") or "")
    relevant = []

    for item in scholarship_data:
        text = " ".join([
            str(item.get("name", "")),
            str(item.get("category", "")),
            str(item.get("eligibility", "")),
            str(item.get("description", "")),
            str(item.get("target_group", ""))
        ]).lower()

        if not interest or interest == "any":
            if course and course in text:
                relevant.append(item)
            elif any(word in text for word in re.findall(r"[a-z]+", interests)):
                relevant.append(item)
            else:
                relevant.append(item)
        elif interest in text or any(word in text for word in re.findall(r"[a-z]+", interest)):
            relevant.append(item)

    return relevant[:3]


def filter_exams(profile):
    exam_data = load_json(DATA_DIR / "exams.json")
    if not exam_data:
        return []

    focus = normalize_text(profile.get("exam_focus") or "")
    course = normalize_text(profile.get("course") or "")
    relevant = []

    for item in exam_data:
        name = normalize_text(item.get("name", ""))
        category = normalize_text(item.get("category", ""))
        text = f"{name} {category}".lower()

        if not focus or focus == "no preference" or focus == "any":
            if course and (course in text or any(keyword in text for keyword in re.findall(r"[a-z]+", course))):
                relevant.append(item)
            else:
                relevant.append(item)
        elif focus in text or any(word in text for word in re.findall(r"[a-z]+", focus)):
            relevant.append(item)

    return relevant[:3]


def build_explanation(college, profile, score, reasons):
    course_text = str(profile.get("course") or "your selected course").strip() or "your selected course"
    location_text = str(profile.get("location") or "your preferred area").strip() or "your preferred area"
    budget_text = format_fee(float(profile.get("budget", 0) or 0)) if profile.get("budget") else "your budget"

    reason_summary = reasons[:3]
    if not reason_summary:
        reason_summary = ["This option is a promising educational fit for your profile."]

    extra = []
    if profile.get("scholarship_interest"):
        extra.append("scholarship options")
    if profile.get("exam_focus") and str(profile.get("exam_focus")).lower() not in ["", "any", "no preference"]:
        extra.append("exam preparation guidance")

    if extra:
        extra_text = " and ".join(extra)
        return (
            f"This college is a strong match for {course_text} because it aligns with your marks, budget ({budget_text}), "
            f"and location preference in {location_text}. "
            f"It also supports your profile goals with {extra_text}. "
            f"Top reasons: {'; '.join(reason_summary)}."
        )

    return (
        f"This college is a strong match for {course_text} because it aligns with your marks, budget ({budget_text}), "
        f"and location preference in {location_text}. Top reasons: {'; '.join(reason_summary)}."
    )


def get_course_recommendation_from_assessment(answers):
    category_scores = {
        "technology": 0,
        "business": 0,
        "design": 0,
        "science": 0,
        "medical": 0,
        "law": 0
    }

    if isinstance(answers, dict):
        answer_map = answers
    else:
        answer_map = {}
        for index, item in enumerate(answers or []):
            if isinstance(item, dict):
                answer_map[item.get("id")] = item.get("answer")
            elif isinstance(item, (list, tuple)) and len(item) > 1:
                answer_map[item[0]] = item[1]

    for question in ASSESSMENT_QUESTIONS:
        question_id = question["id"]
        answer = str(answer_map.get(question_id, "neutral")).strip().lower()
        weights = question["weights"].get(answer, {})
        for key, value in weights.items():
            category_scores[key] = category_scores.get(key, 0) + value

    if not any(category_scores.values()):
        return {
            "score": 0,
            "level": "Beginner",
            "recommended_course": "BCA",
            "motivation": "Start by exploring careers that match your interests and keep your options open while you learn more.",
            "details": {
                "technology": 0,
                "business": 0,
                "design": 0,
                "science": 0,
                "medical": 0,
                "law": 0
            }
        }

    recommended_track = max(category_scores, key=category_scores.get)
    mapping = {
        "technology": "BCA",
        "business": "BBA",
        "design": "B.Des",
        "science": "B.Sc",
        "medical": "MBBS",
        "law": "LLB"
    }
    score_total = sum(category_scores.values())
    level = "Advanced" if score_total >= 18 else "Intermediate" if score_total >= 10 else "Beginner"

    motivational_by_track = {
        "technology": "Your answers show a strong problem-solving mindset. A technology-focused path like BCA can help you build a future in software, data, and digital innovation.",
        "business": "You seem naturally drawn to strategy, communication, and people. A business-oriented course like BBA can help you grow in management, finance, and leadership.",
        "design": "Your creative instincts and visual thinking point toward design. A creative course such as B.Des can turn your imagination into a real career path.",
        "science": "Your responses suggest curiosity and analytical thinking. A science-oriented course such as B.Sc can open the door to research, analytics, and applied labs.",
        "medical": "You are showing a strong interest in healthcare and helping others. A medical pathway like MBBS may be a meaningful fit if you want a patient-centered and science-based career.",
        "law": "Your answers suggest a preference for structure, argument, and public service. A legal path like LLB can support a career in advocacy, governance, and justice."
    }

    return {
        "score": score_total,
        "level": level,
        "recommended_course": mapping.get(recommended_track, "BCA"),
        "motivation": motivational_by_track.get(recommended_track, "Keep exploring options and compare your strengths with the course that feels most aligned to your goals."),
        "details": category_scores
    }


# =========================================================
# AUTHENTICATION
# =========================================================

@app.route("/api/auth/register", methods=["POST"])
def register_user():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", "")).strip()

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400
    if len(username) < 3:
        return jsonify({"success": False, "message": "Username must be at least 3 characters long."}), 400
    if len(password) < 6:
        return jsonify({"success": False, "message": "Use a stronger password with at least 6 characters."}), 400

    conn = get_db_connection()
    existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    if existing:
        conn.close()
        return jsonify({"success": False, "message": "This username is already registered."}), 409

    password_hash = generate_password_hash(password)
    cursor = conn.execute(
        "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
        (username, password_hash, datetime.now().isoformat())
    )
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()

    session["user_id"] = user_id
    session["username"] = username

    return jsonify({"success": True, "message": "Registration successful.", "username": username})


@app.route("/api/auth/login", methods=["POST"])
def login_user():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", "")).strip()

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "message": "Invalid username or password."}), 401

    session["user_id"] = user["id"]
    session["username"] = user["username"]

    return jsonify({"success": True, "message": "Login successful.", "username": user["username"]})


@app.route("/api/auth/logout", methods=["POST"])
def logout_user():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."})


@app.route("/api/auth/me", methods=["GET"])
def auth_me():
    user = get_current_user()
    if not user:
        return jsonify({"success": False, "user": None}), 401
    return jsonify({"success": True, "user": {"id": user["id"], "username": user["username"]}})


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():
    if not get_current_user():
        return redirect(url_for("login_page"))
    return render_template("index.html")


@app.route("/register")
def register_page():
    if get_current_user():
        return redirect(url_for("home"))
    return render_template("register.html")


@app.route("/login")
def login_page():
    if get_current_user():
        return redirect(url_for("home"))
    return render_template("login.html")


# =========================================================
# BASIC ASSISTANT
# =========================================================

@app.route("/api/assistant", methods=["GET"])
def assistant():

    question = request.args.get("q", "").strip()

    if not question:
        return jsonify({
            "answer": "Please ask me an education-related question.",
            "results": []
        })

    q = question.lower()

    # -----------------------------------------
    # COURSE
    # -----------------------------------------

    if any(word in q for word in [
        "course",
        "degree",
        "bca",
        "btech",
        "bba",
        "bcom"
    ]):

        results = [
            {
                "name": "BCA",
                "type": "Undergraduate Degree",
                "course": "Bachelor of Computer Applications",
                "duration": "3 years",
                "description": "Suitable for students interested in computers, software and programming."
            },
            {
                "name": "B.Tech",
                "type": "Undergraduate Degree",
                "course": "Bachelor of Technology",
                "duration": "4 years",
                "description": "Engineering degree covering technology and engineering disciplines."
            }
        ]

        return jsonify({
            "answer": "Here are some popular undergraduate courses related to your query.",
            "results": results
        })

    # -----------------------------------------
    # SCHOLARSHIP
    # -----------------------------------------

    if "scholarship" in q:

        return jsonify({
            "answer": (
                "EduNova can help identify scholarships based on "
                "academic performance, category, income and course."
            ),
            "results": []
        })

    # -----------------------------------------
    # GOVERNMENT SCHEME
    # -----------------------------------------

    if any(word in q for word in [
        "government scheme",
        "govt scheme",
        "scheme",
        "pmkvy"
    ]):

        return jsonify({
            "answer": (
                "EduNova can help students explore potentially relevant "
                "government education and skill-development schemes."
            ),
            "results": []
        })

    # -----------------------------------------
    # COLLEGE
    # -----------------------------------------

    if "college" in q:

        return jsonify({
            "answer": "I can help you find colleges based on course, location, marks and budget. Try creating your Student Profile first.",
            "results": []
        })

    # -----------------------------------------
    # DEFAULT
    # -----------------------------------------

    return jsonify({
        "answer": (
            "I understand your question. EduNova can help with "
            "courses, colleges, scholarships, entrance exams and "
            "government schemes."
        ),
        "results": []
    })


# =========================================================
# SEARCH DATABASE
# =========================================================

@app.route("/api/search", methods=["GET"])
def search():

    query = request.args.get("q", "").strip().lower()

    if not query:
        return jsonify([])

    results = []

    for college in COLLEGES:

        searchable = " ".join([
            college["name"],
            college["location"],
            " ".join(college["courses"]),
            college["type"]
        ]).lower()

        if query in searchable:

            results.append({
                "name": college["name"],
                "type": college["type"],
                "location": college["location"],
                "course": ", ".join(college["courses"]),
                "fees": format_fee(college["fees"]),
                "eligibility": f'{college["eligibility"]}% minimum',
                "entrance": college["entrance"],
                "official_website": college["website"]
            })

    return jsonify(results)


# =========================================================
# SAVE STUDENT PROFILE
# =========================================================

@app.route("/api/profile", methods=["POST"])
def save_profile():

    user = get_current_user()
    if not user:
        return jsonify({"success": False, "message": "Please register or log in to save your profile."}), 401

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "success": False,
            "message": "No profile data received."
        }), 400

    # -----------------------------------------
    # READ PROFILE
    # -----------------------------------------

    education = str(
        data.get("education", "")
    ).strip()

    course = str(
        data.get("course", "")
    ).strip()

    location = str(
        data.get("location", "")
    ).strip()

    interests = str(
        data.get("interests", "")
    ).strip()

    category = str(
        data.get("category", "General")
    ).strip()

    gender = str(
        data.get("gender", "")
    ).strip()

    # -----------------------------------------
    # MARKS
    # -----------------------------------------

    marks = safe_number(
        data.get("marks", 0)
    )

    # -----------------------------------------
    # BUDGET
    # -----------------------------------------

    budget = safe_number(
        data.get("budget", 0)
    )

    # -----------------------------------------
    # BASIC VALIDATION
    # -----------------------------------------

    if not education:
        return jsonify({
            "success": False,
            "message": "Please select your education level."
        }), 400

    if marks < 0 or marks > 100:
        return jsonify({
            "success": False,
            "message": "Marks must be between 0 and 100."
        }), 400

    if budget < 0:
        return jsonify({
            "success": False,
            "message": "Budget cannot be negative."
        }), 400

    scholarship_interest = str(
        data.get("scholarship_interest", "")
    ).strip()

    exam_focus = str(
        data.get("exam_focus", "")
    ).strip()

    # -----------------------------------------
    # STORE PROFILE
    # -----------------------------------------

    existing_profile = load_student_profile_from_db(user["id"]) or {}
    assessment_result = (
        data.get("assessment_result")
        if data.get("assessment_result") is not None
        else existing_profile.get("assessment_result")
    )

    student_profile = {
        "education": education,
        "marks": marks,
        "course": course,
        "location": location,
        "budget": budget,
        "interests": interests,
        "category": category,
        "gender": gender,
        "scholarship_interest": scholarship_interest,
        "exam_focus": exam_focus,
        "assessment_result": assessment_result,
        "updated_at": datetime.now().isoformat()
    }

    persist_student_profile(student_profile, user["id"])
    saved_profile = load_student_profile_from_db(user["id"]) or student_profile

    return jsonify({
        "success": True,
        "message": "Student profile saved successfully.",
        "profile": saved_profile,
        "scholarships": filter_scholarships(saved_profile),
        "exams": filter_exams(saved_profile),
        "assessment_result": saved_profile.get("assessment_result")
    })


# =========================================================
# GET STUDENT PROFILE
# =========================================================

@app.route("/api/profile", methods=["GET"])
def get_profile():

    user = get_current_user()
    if not user:
        return jsonify({"success": False, "message": "Please register or log in to view your profile."}), 401

    profile = load_student_profile_from_db(user["id"])

    if not profile:
        return jsonify({
            "success": True,
            "profile": None
        })

    return jsonify({
        "success": True,
        "profile": profile
    })


# =========================================================
# PERSONALIZED RECOMMENDATIONS
# =========================================================

@app.route("/api/recommendations", methods=["GET", "POST"])
def recommendations():

    user = get_current_user()
    if not user:
        return jsonify({"success": False, "message": "Please register or log in to get recommendations."}), 401

    if request.method == "POST":

        data = request.get_json(silent=True) or {}

        if data:
            student_profile = normalize_profile(data, load_student_profile_from_db(user["id"]))
            if data.get("assessment_result") is not None:
                student_profile["assessment_result"] = data.get("assessment_result")
            persist_student_profile(student_profile, user["id"])

    student_profile = load_student_profile_from_db(user["id"])
    if not student_profile:

        return jsonify({
            "success": False,
            "message": "Please create your Student Profile first.",
            "results": []
        }), 400

    profile = student_profile
    results = generate_recommendations(profile)

    if profile.get("assessment_result"):
        assessment = profile["assessment_result"]
        recommended_course = str(assessment.get("recommended_course") or "").upper()
        for result in results:
            course_name = str(result.get("course", "")).lower()
            if recommended_course and recommended_course.lower() in course_name:
                result["score"] = min(100, result.get("score", 0) + 12)
                result["match"] = f"{min(100, result.get('score', 0))}%"
                result["reasons"] = list(result.get("reasons", []))
                result["reasons"].append("Matches your assessment-driven course direction")
                if "explanation" in result:
                    result["explanation"] += " Your assessment results also support this direction."

    return jsonify({
        "success": True,
        "profile": profile,
        "count": len(results),
        "results": results,
        "scholarships": filter_scholarships(profile),
        "exams": filter_exams(profile),
        "assessment_result": profile.get("assessment_result"),
        "answer": "Here are the recommendations based on your student profile."
    })


# =========================================================
# COMBINED PROFILE + RECOMMENDATION ENDPOINT
# =========================================================

@app.route(
    "/api/profile/recommendations",
    methods=["POST"]
)
def save_profile_and_recommend():

    user = get_current_user()
    if not user:
        return jsonify({"success": False, "message": "Please register or log in to continue."}), 401

    data = request.get_json(silent=True)

    if not data:

        return jsonify({
            "success": False,
            "message": "No profile data received."
        }), 400

    # -----------------------------------------
    # SAVE PROFILE
    # -----------------------------------------

    student_profile = normalize_profile(data, load_student_profile_from_db(user["id"]))
    persist_student_profile(student_profile, user["id"])

    results = generate_recommendations(student_profile)

    return jsonify({
        "success": True,
        "message": "Profile saved and recommendations generated.",
        "profile": student_profile,
        "results": results,
        "count": len(results)
    })


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def normalize_profile(data, existing=None):

    existing = existing or {}

    profile = {
        "education": str(data.get("education", existing.get("education", ""))).strip(),
        "marks": safe_number(data.get("marks", existing.get("marks", 0))),
        "course": str(data.get("course", existing.get("course", ""))).strip(),
        "location": str(data.get("location", existing.get("location", ""))).strip(),
        "budget": safe_number(data.get("budget", existing.get("budget", 0))),
        "interests": str(data.get("interests", existing.get("interests", ""))).strip(),
        "category": str(data.get("category", existing.get("category", "General"))).strip() or "General",
        "gender": str(data.get("gender", existing.get("gender", ""))).strip(),
        "scholarship_interest": str(data.get("scholarship_interest", existing.get("scholarship_interest", ""))).strip(),
        "exam_focus": str(data.get("exam_focus", existing.get("exam_focus", ""))).strip(),
        "assessment_result": data.get("assessment_result") or existing.get("assessment_result"),
        "updated_at": datetime.now().isoformat()
    }

    return profile


def is_gender_compatible(college, gender):
    if not gender:
        return True

    gender = str(gender).strip().lower()
    if gender in ("prefer not to say", "not specified", "other"):
        return True

    college_text = f"{college.get('name', '')} {college.get('type', '')}".lower()
    women_keywords = ["women", "woman", "girls", "girl", "ladies", "female"]
    men_keywords = ["men", "man", "boys", "boy", "male", "gentlemen"]

    if gender in ("male", "m"):
        return not any(keyword in college_text for keyword in women_keywords)
    if gender in ("female", "f", "woman", "girl"):
        return not any(keyword in college_text for keyword in men_keywords)
    return True


def generate_recommendations(profile):

    preferred_course = str(profile.get("course", "")).strip().lower()
    preferred_location = str(profile.get("location", "")).strip().lower()
    marks = float(profile.get("marks", 0) or 0)
    budget = float(profile.get("budget", 0) or 0)
    interests = str(profile.get("interests", "")).strip().lower()
    scholarship_interest = str(profile.get("scholarship_interest", "") or "").strip().lower()
    exam_focus = str(profile.get("exam_focus", "") or "").strip().lower()

    scholarship_matches = filter_scholarships(profile)
    exam_matches = filter_exams(profile)
    recommendations_list = []

    gender = str(profile.get("gender", "")).strip().lower()

    for college in COLLEGES:
        if not is_gender_compatible(college, gender):
            continue

        score = 0
        reasons = []

        courses_lower = [str(course).lower() for course in college["courses"]]
        college_location = college["location"].lower()
        college_fee = float(college.get("fees", 0) or 0)
        college_eligibility = float(college.get("eligibility", 45) or 45)

        course_score, course_reasons = score_course_fit(preferred_course, courses_lower)
        score += course_score
        reasons.extend(course_reasons)

        if preferred_location:
            if preferred_location in college_location or college_location in preferred_location:
                score += 22
                reasons.append("Matches preferred location")
            elif preferred_location.split()[0] in college_location:
                score += 12
                reasons.append("City/region alignment is close")

        if budget > 0:
            if college_fee <= budget:
                score += 22
                reasons.append("Within your stated budget")
            elif college_fee <= budget * 1.20:
                score += 12
                reasons.append("Slightly above your budget")
            elif college_fee <= budget * 1.50:
                score += 6
                reasons.append("Affordable within stretch budget")

        if marks >= college_eligibility:
            score += 12
            reasons.append("Academic eligibility appears suitable")
        elif marks >= max(0, college_eligibility - 10):
            score += 5
            reasons.append("Marks are close to the eligibility threshold")
        else:
            score -= 18
            reasons.append("Marks may not meet the listed minimum")

        if interests:
            interest_words = re.findall(r"[a-zA-Z]+", interests)
            college_text = (college["name"] + " " + " ".join(college["courses"])).lower()
            if any(len(word) > 2 and word in college_text for word in interest_words):
                score += 9
                reasons.append("Related to your interests")
            else:
                related_stream = [word for word in interest_words if word in college_text]
                if related_stream:
                    score += 4
                    reasons.append("Relevant to your interest area")

        if scholarship_interest:
            college_course_text = " ".join(college["courses"]).lower()
            scholarship_keywords = re.findall(r"[a-z]+", scholarship_interest)
            match_count = sum(
                1
                for item in scholarship_matches
                if normalize_text(item.get("name")) in normalize_text(college.get("name", ""))
                or any(keyword in college_course_text for keyword in scholarship_keywords)
            )
            if match_count or any(keyword in college_course_text for keyword in scholarship_keywords):
                score += 6
                reasons.append("Good fit for scholarship pathways")

        if exam_focus:
            if exam_focus in ("jee main", "neet ug", "cuet ug", "cat", "clat", "nata", "cmat", "gate"):
                if "engineering" in " ".join(college["courses"]).lower() or "b.tech" in " ".join(college["courses"]).lower() or "bca" in " ".join(college["courses"]).lower() or "bba" in " ".join(college["courses"]).lower():
                    score += 5
                    reasons.append("Supports your exam direction")

        if college.get("type", "").lower().startswith(("government", "public")):
            score += 4
            reasons.append("Value-focused public institution")
        elif "university" in str(college.get("type", "")).lower():
            score += 3
            reasons.append("Strong university network and academic breadth")

        if score > 0:
            match_percentage = min(max(int(score), 0), 100)
            explanation = build_explanation(college, profile, match_percentage, reasons)
            recommendations_list.append({
                "name": college["name"],
                "type": college["type"],
                "location": college["location"],
                "course": ", ".join(college["courses"]),
                "fees": format_fee(college_fee),
                "eligibility": f'{college_eligibility}% minimum',
                "entrance": college.get("entrance", "Institution process"),
                "match": f"{match_percentage}%",
                "score": match_percentage,
                "reasons": reasons[:5],
                "explanation": explanation,
                "official_website": college.get("website", ""),
                "scholarship_matches": scholarship_matches[:2],
                "exam_matches": exam_matches[:2]
            })

    recommendations_list.sort(key=lambda x: x["score"], reverse=True)
    return recommendations_list[:5]


def safe_number(value):

    try:

        if value is None:
            return 0

        # Remove commas and currency symbols
        value = str(value)
        value = value.replace(",", "")
        value = value.replace("₹", "")
        value = value.strip()

        return float(value)

    except (
        ValueError,
        TypeError
    ):

        return 0


def format_fee(amount):

    try:

        amount = float(amount)

        return (
            "₹"
            + format(
                int(amount),
                ","
            )
            + "/year"
        )

    except (
        ValueError,
        TypeError
    ):

        return "Not available"


# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(404)
def not_found(error):

    return jsonify({
        "success": False,
        "message": "API endpoint not found."
    }), 404


@app.errorhandler(500)
def server_error(error):

    return jsonify({
        "success": False,
        "message": "Internal server error."
    }), 500


# =========================================================
# RUN FLASK
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )