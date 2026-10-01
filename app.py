from flask import Flask, render_template, request, jsonify, session, url_for
from datetime import datetime
from pathlib import Path
from functools import lru_cache
import json
import os
import re
import sqlite3
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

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

ASSISTANT_INTENT_EXAMPLES = {
    "course": [
        "what courses can I study",
        "which degree should I choose",
        "help me choose a career path",
        "tell me about BCA and computer applications",
        "what can I study after school",
        "I want to learn software development",
        "suggest a business or science degree",
        "undergraduate program options"
    ],
    "college": [
        "find colleges near me",
        "universities in Bangalore",
        "which institute offers computer science",
        "where can I study engineering",
        "show campuses for undergraduate admission",
        "colleges that offer BCA",
        "recommend a university in Bengaluru",
        "compare colleges by location and course"
    ],
    "scholarship": [
        "find scholarships for students",
        "how can I get financial aid",
        "I need funding for college tuition",
        "student grants and bursaries",
        "help paying my education fees",
        "financial assistance for university",
        "merit based funding for students",
        "what fee support is available"
    ],
    "scheme": [
        "government schemes for education",
        "public programs that support students",
        "government benefits for learners",
        "education assistance from the government",
        "skill development support program",
        "PMKVY training scheme",
        "public funding for higher education",
        "student welfare initiatives"
    ],
    "exam": [
        "which entrance exams should I take",
        "engineering admission tests like JEE",
        "medical entrance test information",
        "how do I prepare for NEET",
        "university admission examination dates",
        "tests required for college admissions",
        "tell me about CUET and CAT",
        "competitive exams for students"
    ]
}
ASSISTANT_INTENT_LABELS = [
    intent
    for intent, examples in ASSISTANT_INTENT_EXAMPLES.items()
    for _ in examples
]
ASSISTANT_INTENT_VECTORIZER = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
ASSISTANT_INTENT_VECTORS = ASSISTANT_INTENT_VECTORIZER.fit_transform(
    example
    for examples in ASSISTANT_INTENT_EXAMPLES.values()
    for example in examples
)
ASSISTANT_COMMON_STOP_WORDS = {
    "a", "an", "the", "i", "me", "my", "we", "our", "you", "your",
    "to", "for", "in", "at", "on", "of", "do", "does", "did", "is",
    "are", "was", "were", "be", "been", "being", "can", "could", "would",
    "should", "what", "which", "how", "when", "where", "why", "who",
    "please", "need", "want", "looking", "around", "nearby"
}
ASSISTANT_INTENT_STOP_WORDS = {
    "course": {"course", "courses", "degree", "degrees", "study", "studies", "student", "students", "program", "programs", "education", "learn", "learning", "help", "find", "show", "tell", "suggest", "recommend", "option", "options"},
    "college": {"college", "colleges", "university", "universities", "institute", "institutes", "campus", "campuses", "admission", "admissions", "study", "student", "students", "education", "help", "find", "show", "tell", "suggest", "recommend", "near", "me"},
    "scholarship": {"scholarship", "scholarships", "financial", "aid", "funding", "grant", "grants", "bursary", "bursaries", "tuition", "fee", "fees", "support", "assistance", "pay", "paying", "college", "university", "education", "student", "students", "available", "help", "find", "show", "what", "can", "get"},
    "scheme": {"government", "govt", "scheme", "schemes", "program", "programs", "benefit", "benefits", "support", "assistance", "funding", "education", "student", "students", "learner", "learners", "public", "help", "find", "show", "what", "available"},
    "exam": {"exam", "exams", "examination", "examinations", "test", "tests", "entrance", "admission", "admissions", "student", "students", "school", "schools", "prepare", "preparation", "take", "help", "find", "show", "tell", "which", "should"}
}


def classify_assistant_intent(question):
    query_vector = ASSISTANT_INTENT_VECTORIZER.transform([question])
    if query_vector.nnz == 0:
        return None

    similarities = cosine_similarity(query_vector, ASSISTANT_INTENT_VECTORS)[0]
    best_index = int(similarities.argmax())
    if similarities[best_index] < 0.16:
        return None
    return ASSISTANT_INTENT_LABELS[best_index]


def get_assistant_query_terms(question, intent):
    stop_words = ASSISTANT_INTENT_STOP_WORDS[intent]
    return [
        term
        for term in re.findall(r"[a-z0-9]+", normalize_text(question))
        if term not in stop_words and term not in ASSISTANT_COMMON_STOP_WORDS and len(term) > 1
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


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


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

    intent = classify_assistant_intent(question)

    # -----------------------------------------
    # COURSE
    # -----------------------------------------

    if intent == "course":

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

    if intent == "scholarship":
        scholarship_data = load_json(DATA_DIR / "scholarships.json")
        query_terms = get_assistant_query_terms(question, intent)
        matches = []

        for item in scholarship_data:
            haystack = " ".join([
                str(item.get("name", "")),
                str(item.get("category", "")),
                str(item.get("eligibility", "")),
                str(item.get("description", "")),
                str(item.get("target_group", ""))
            ]).lower()

            if not query_terms or any(term in haystack for term in query_terms):
                matches.append({
                    "name": item.get("name", "Scholarship"),
                    "category": item.get("category", "Scholarship"),
                    "eligibility": item.get("eligibility", "Check official criteria"),
                    "amount": item.get("amount", "Check official website"),
                    "application_status": item.get("application_status", "Check official website"),
                    "description": item.get("description", ""),
                    "official_website": item.get("official_website", "")
                })

        if matches:
            return jsonify({
                "answer": "Here are some scholarship options related to your query.",
                "results": matches[:5]
            })

        return jsonify({
            "answer": "I can help you find scholarships based on your academic profile, course, or category.",
            "results": []
        })

    # -----------------------------------------
    # GOVERNMENT SCHEME
    # -----------------------------------------

    if intent == "scheme":
        scheme_data = load_json(DATA_DIR / "schemes.json")
        query_terms = get_assistant_query_terms(question, intent)
        matches = []

        for item in scheme_data:
            haystack = " ".join([
                str(item.get("name", "")),
                str(item.get("category", "")),
                str(item.get("eligibility", "")),
                str(item.get("description", "")),
                str(item.get("target_group", "")),
                str(item.get("benefits", ""))
            ]).lower()

            if not query_terms or any(term in haystack for term in query_terms):
                matches.append({
                    "name": item.get("name", "Scheme"),
                    "category": item.get("category", "Education Support"),
                    "eligibility": item.get("eligibility", "Check official criteria"),
                    "benefits": item.get("benefits", "Check official website"),
                    "application_status": item.get("application_status", "Check official website"),
                    "description": item.get("description", ""),
                    "official_website": item.get("official_website", "")
                })

        if matches:
            return jsonify({
                "answer": "Here are some education schemes related to your query.",
                "results": matches[:5]
            })

        return jsonify({
            "answer": "I can help you explore government education and skill-development schemes.",
            "results": []
        })

    # -----------------------------------------
    # EXAM
    # -----------------------------------------

    if intent == "exam":
        exam_data = load_json(DATA_DIR / "exams.json")
        query_terms = get_assistant_query_terms(question, intent)
        matches = []

        for item in exam_data:
            haystack = " ".join([
                str(item.get("name", "")),
                str(item.get("category", "")),
                str(item.get("description", "")),
                str(item.get("conducting_body", ""))
            ]).lower()

            if not query_terms or any(term in haystack for term in query_terms):
                matches.append({
                    "name": item.get("name", "Exam"),
                    "category": item.get("category", "Entrance Exam"),
                    "conducting_body": item.get("conducting_body", "Check official website"),
                    "eligibility": item.get("eligibility", "Check official criteria"),
                    "application_status": item.get("application_status", "Check official website"),
                    "description": item.get("description", ""),
                    "official_website": item.get("official_website", "")
                })

        if matches:
            return jsonify({
                "answer": "Here are some entrance exams and test options related to your query.",
                "results": matches[:5]
            })

        return jsonify({
            "answer": "I can help you compare exam options, eligibility, and preparation paths.",
            "results": []
        })

    # -----------------------------------------
    # COLLEGE
    # -----------------------------------------

    if intent == "college":
        normalized_query = question.strip().lower()
        location_aliases = {
            "bangalore": ("bangalore", "bengaluru"),
            "bengaluru": ("bangalore", "bengaluru"),
            "mangaluru": ("mangaluru",),
            "vellore": ("vellore",),
            "pune": ("pune",),
            "delhi": ("delhi",),
            "hyderabad": ("hyderabad",)
        }
        selected_location = None
        for alias, canonical in location_aliases.items():
            if alias in normalized_query:
                selected_location = alias
                break

        matches = []
        for college in COLLEGES:
            location_text = str(college.get("location", "")).lower()
            searchable = " ".join([
                college["name"],
                location_text,
                " ".join(college["courses"]),
                college["type"],
            ]).lower()

            if selected_location:
                location_variants = location_aliases[selected_location]
                if not any(location in location_text or location in searchable for location in location_variants):
                    continue
            else:
                match_text = normalized_query
                if "college" in match_text:
                    match_text = match_text.replace("college", "").replace("colleges", "").strip()
                if match_text and match_text not in searchable:
                    continue

            matches.append({
                "name": college["name"],
                "type": college["type"],
                "location": college["location"],
                "course": ", ".join(college["courses"]),
                "fees": format_fee(college["fees"]),
                "eligibility": f'{college["eligibility"]}% minimum',
                "entrance": college["entrance"],
                "official_website": college["website"]
            })

        if matches:
            location_label = selected_location or "your search"
            return jsonify({
                "answer": f"Here are some colleges related to {location_label}.",
                "results": matches[:5]
            })

        return jsonify({
            "answer": "I can help you find colleges based on course, location, marks and budget.",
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
    user_id = user["id"] if user else None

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

    existing_profile = load_student_profile_from_db(user_id) or {}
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

    persist_student_profile(student_profile, user_id)
    saved_profile = load_student_profile_from_db(user_id) or student_profile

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
    user_id = user["id"] if user else None

    profile = load_student_profile_from_db(user_id)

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
    user_id = user["id"] if user else None

    if request.method == "POST":

        data = request.get_json(silent=True) or {}

        if data:
            student_profile = normalize_profile(data, load_student_profile_from_db(user_id))
            if data.get("assessment_result") is not None:
                student_profile["assessment_result"] = data.get("assessment_result")
            persist_student_profile(student_profile, user_id)

    student_profile = load_student_profile_from_db(user_id)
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
    user_id = user["id"] if user else None

    data = request.get_json(silent=True)

    if not data:

        return jsonify({
            "success": False,
            "message": "No profile data received."
        }), 400

    # -----------------------------------------
    # SAVE PROFILE
    # -----------------------------------------

    student_profile = normalize_profile(data, load_student_profile_from_db(user_id))
    persist_student_profile(student_profile, user_id)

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