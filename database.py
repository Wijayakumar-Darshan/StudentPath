"""
database.py
SQLite database layer for the Student Performance & Marks Management System.

Uses SQLite so the app runs out-of-the-box with no external server.
If you prefer MySQL, swap the `get_conn()` function to return a pymysql
connection and adjust the few SQLite-specific bits (INSERT OR IGNORE,
AUTOINCREMENT) — the rest of the SQL is plain ANSI SQL.
"""

import sqlite3
import hashlib
import os
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "school.db")

STREAMS = ["Art", "Commerce", "Maths", "Bio", "Technology", "Vocational"]

DEFAULT_SUBJECTS = {
    "Art": ["History", "Geography", "Languages", "Logic & Reasoning"],
    "Commerce": ["Accounting", "Business Studies", "Economics", "Mathematics"],
    "Maths": ["Pure Mathematics", "Physics", "Chemistry", "Combined Maths"],
    "Bio": ["Biology", "Chemistry", "Physics", "Agriculture"],
    "Technology": ["Engineering Technology", "Science for Technology",
                   "ICT", "Mathematics"],
    "Vocational": ["Practical Skills", "ICT", "Communication", "Entrepreneurship"],
}

# Seed career dreams with a minimum cutoff mark (out of 100) per subject.
# These represent the "minimum cutoff level" an AI/rule engine compares against.
DEFAULT_CAREERS = {
    "Art": {
        "Lawyer": {"History": 75, "Geography": 60, "Languages": 70, "Logic & Reasoning": 65},
        "Journalist": {"History": 65, "Geography": 55, "Languages": 75, "Logic & Reasoning": 55},
    },
    "Commerce": {
        "Accountant": {"Accounting": 80, "Business Studies": 65, "Economics": 65, "Mathematics": 60},
        "Business Manager": {"Accounting": 60, "Business Studies": 75, "Economics": 65, "Mathematics": 55},
    },
    "Maths": {
        "Engineer": {"Pure Mathematics": 80, "Physics": 75, "Chemistry": 60, "Combined Maths": 80},
        "Data Scientist": {"Pure Mathematics": 85, "Physics": 60, "Chemistry": 55, "Combined Maths": 85},
    },
    "Bio": {
        "Doctor": {"Biology": 85, "Chemistry": 80, "Physics": 70, "Agriculture": 50},
        "Pharmacist": {"Biology": 75, "Chemistry": 80, "Physics": 60, "Agriculture": 50},
    },
    "Technology": {
        "Software Engineer": {"Engineering Technology": 70, "Science for Technology": 65,
                               "ICT": 85, "Mathematics": 70},
        "Network Technician": {"Engineering Technology": 65, "Science for Technology": 55,
                                "ICT": 75, "Mathematics": 55},
    },
    "Vocational": {
        "Entrepreneur": {"Practical Skills": 75, "ICT": 60, "Communication": 70, "Entrepreneurship": 80},
        "Technician": {"Practical Skills": 85, "ICT": 65, "Communication": 55, "Entrepreneurship": 50},
    },
}


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


@contextmanager
def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def run_query(query, params=(), fetch=False, fetchone=False):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        if fetchone:
            row = cur.fetchone()
            return dict(row) if row else None
        if fetch:
            rows = cur.fetchall()
            return [dict(r) for r in rows]
        return cur.lastrowid


def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT,
                role TEXT NOT NULL CHECK(role IN ('admin','teacher'))
            );

            CREATE TABLE IF NOT EXISTS streams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            );

            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                stream_id INTEGER NOT NULL,
                UNIQUE(name, stream_id),
                FOREIGN KEY(stream_id) REFERENCES streams(id)
            );

            CREATE TABLE IF NOT EXISTS careers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                stream_id INTEGER NOT NULL,
                UNIQUE(name, stream_id),
                FOREIGN KEY(stream_id) REFERENCES streams(id)
            );

            CREATE TABLE IF NOT EXISTS career_cutoffs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                career_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                min_marks REAL NOT NULL,
                UNIQUE(career_id, subject_id),
                FOREIGN KEY(career_id) REFERENCES careers(id),
                FOREIGN KEY(subject_id) REFERENCES subjects(id)
            );

            CREATE TABLE IF NOT EXISTS students (
                reg_no TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                stream_id INTEGER NOT NULL,
                career_id INTEGER,
                FOREIGN KEY(stream_id) REFERENCES streams(id),
                FOREIGN KEY(career_id) REFERENCES careers(id)
            );

            CREATE TABLE IF NOT EXISTS marks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reg_no TEXT NOT NULL,
                subject_id INTEGER NOT NULL,
                term INTEGER NOT NULL CHECK(term IN (1,2,3)),
                year INTEGER NOT NULL,
                marks REAL NOT NULL CHECK(marks >= 0 AND marks <= 100),
                UNIQUE(reg_no, subject_id, term, year),
                FOREIGN KEY(reg_no) REFERENCES students(reg_no),
                FOREIGN KEY(subject_id) REFERENCES subjects(id)
            );
            """
        )

        # Seed streams
        for s in STREAMS:
            cur.execute("INSERT OR IGNORE INTO streams (name) VALUES (?)", (s,))

        stream_ids = {r["name"]: r["id"] for r in cur.execute("SELECT id, name FROM streams").fetchall()}

        # Seed subjects
        for stream_name, subs in DEFAULT_SUBJECTS.items():
            sid = stream_ids[stream_name]
            for sub in subs:
                cur.execute(
                    "INSERT OR IGNORE INTO subjects (name, stream_id) VALUES (?, ?)",
                    (sub, sid),
                )

        # Seed careers + cutoffs
        for stream_name, careers in DEFAULT_CAREERS.items():
            sid = stream_ids[stream_name]
            for career_name, cutoffs in careers.items():
                cur.execute(
                    "INSERT OR IGNORE INTO careers (name, stream_id) VALUES (?, ?)",
                    (career_name, sid),
                )
                career_row = cur.execute(
                    "SELECT id FROM careers WHERE name=? AND stream_id=?",
                    (career_name, sid),
                ).fetchone()
                career_id = career_row["id"]
                for subj_name, min_marks in cutoffs.items():
                    subj_row = cur.execute(
                        "SELECT id FROM subjects WHERE name=? AND stream_id=?",
                        (subj_name, sid),
                    ).fetchone()
                    if subj_row:
                        cur.execute(
                            """INSERT OR IGNORE INTO career_cutoffs
                               (career_id, subject_id, min_marks) VALUES (?, ?, ?)""",
                            (career_id, subj_row["id"], min_marks),
                        )

        # Seed default users (CHANGE PASSWORDS AFTER FIRST LOGIN)
        cur.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            ("admin", hash_password("admin123"), "System Administrator", "admin"),
        )
        cur.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
            ("teacher", hash_password("teacher123"), "Counselling Teacher", "teacher"),
        )

        conn.commit()


# ---------------------------------------------------------------------------
# Convenience query helpers used across the app
# ---------------------------------------------------------------------------

def get_streams():
    return run_query("SELECT * FROM streams ORDER BY name", fetch=True)


def get_stream_id(name):
    row = run_query("SELECT id FROM streams WHERE name=?", (name,), fetchone=True)
    return row["id"] if row else None


def get_subjects_by_stream(stream_id):
    return run_query("SELECT * FROM subjects WHERE stream_id=? ORDER BY name", (stream_id,), fetch=True)


def get_careers_by_stream(stream_id):
    return run_query("SELECT * FROM careers WHERE stream_id=? ORDER BY name", (stream_id,), fetch=True)


def get_all_careers():
    """All careers across every stream, with stream name and how many
    cutoffs/students reference each — used for the admin 'View' table."""
    return run_query(
        """SELECT c.id, c.name, str.name as stream_name,
                  (SELECT COUNT(*) FROM career_cutoffs cc WHERE cc.career_id = c.id) as cutoff_count,
                  (SELECT COUNT(*) FROM students st WHERE st.career_id = c.id) as student_count
           FROM careers c
           JOIN streams str ON c.stream_id = str.id
           ORDER BY str.name, c.name""",
        fetch=True,
    )


def get_career_cutoffs(career_id):
    return run_query(
        """SELECT cc.*, s.name as subject_name FROM career_cutoffs cc
           JOIN subjects s ON cc.subject_id = s.id
           WHERE cc.career_id=?""",
        (career_id,), fetch=True,
    )


def get_student(reg_no):
    return run_query("SELECT * FROM students WHERE reg_no=?", (reg_no,), fetchone=True)


def upsert_student(reg_no, name, stream_id, career_id):
    existing = get_student(reg_no)
    if existing:
        run_query(
            "UPDATE students SET name=?, stream_id=?, career_id=? WHERE reg_no=?",
            (name, stream_id, career_id, reg_no),
        )
    else:
        run_query(
            "INSERT INTO students (reg_no, name, stream_id, career_id) VALUES (?, ?, ?, ?)",
            (reg_no, name, stream_id, career_id),
        )


def save_mark(reg_no, subject_id, term, year, marks):
    run_query(
        """INSERT INTO marks (reg_no, subject_id, term, year, marks)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(reg_no, subject_id, term, year)
           DO UPDATE SET marks=excluded.marks""",
        (reg_no, subject_id, term, year, marks),
    )


def get_marks_for_student(reg_no, year=None):
    if year:
        return run_query(
            """SELECT m.*, s.name as subject_name FROM marks m
               JOIN subjects s ON m.subject_id = s.id
               WHERE m.reg_no=? AND m.year=? ORDER BY s.name, m.term""",
            (reg_no, year), fetch=True,
        )
    return run_query(
        """SELECT m.*, s.name as subject_name FROM marks m
           JOIN subjects s ON m.subject_id = s.id
           WHERE m.reg_no=? ORDER BY m.year, s.name, m.term""",
        (reg_no,), fetch=True,
    )


def get_all_students(stream_id=None):
    if stream_id:
        return run_query(
            """SELECT st.*, c.name as career_name, str.name as stream_name
               FROM students st
               LEFT JOIN careers c ON st.career_id = c.id
               LEFT JOIN streams str ON st.stream_id = str.id
               WHERE st.stream_id=? ORDER BY st.name""",
            (stream_id,), fetch=True,
        )
    return run_query(
        """SELECT st.*, c.name as career_name, str.name as stream_name
           FROM students st
           LEFT JOIN careers c ON st.career_id = c.id
           LEFT JOIN streams str ON st.stream_id = str.id
           ORDER BY st.name""",
        fetch=True,
    )


def add_subject(name, stream_id):
    run_query("INSERT OR IGNORE INTO subjects (name, stream_id) VALUES (?, ?)", (name, stream_id))


def get_subject(subject_id):
    return run_query("SELECT * FROM subjects WHERE id=?", (subject_id,), fetchone=True)


def update_subject(subject_id, new_name):
    run_query("UPDATE subjects SET name=? WHERE id=?", (new_name, subject_id))


def subject_usage_counts(subject_id):
    """Return how many marks and career-cutoff rows reference this subject."""
    marks_count = run_query(
        "SELECT COUNT(*) as c FROM marks WHERE subject_id=?", (subject_id,), fetchone=True
    )["c"]
    cutoff_count = run_query(
        "SELECT COUNT(*) as c FROM career_cutoffs WHERE subject_id=?", (subject_id,), fetchone=True
    )["c"]
    return marks_count, cutoff_count


def delete_subject(subject_id, cascade=False):
    """Delete a subject. If cascade=True, also deletes related marks and
    career_cutoffs rows. If cascade=False and the subject is in use,
    raises a ValueError so the UI can warn the user first."""
    marks_count, cutoff_count = subject_usage_counts(subject_id)
    if (marks_count or cutoff_count) and not cascade:
        raise ValueError(
            f"Subject is used in {marks_count} marks record(s) and "
            f"{cutoff_count} career cutoff(s)."
        )
    if cascade:
        run_query("DELETE FROM marks WHERE subject_id=?", (subject_id,))
        run_query("DELETE FROM career_cutoffs WHERE subject_id=?", (subject_id,))
    run_query("DELETE FROM subjects WHERE id=?", (subject_id,))


def add_career(name, stream_id, cutoffs: dict):
    run_query("INSERT OR IGNORE INTO careers (name, stream_id) VALUES (?, ?)", (name, stream_id))
    row = run_query("SELECT id FROM careers WHERE name=? AND stream_id=?", (name, stream_id), fetchone=True)
    career_id = row["id"]
    for subject_id, min_marks in cutoffs.items():
        run_query(
            """INSERT INTO career_cutoffs (career_id, subject_id, min_marks) VALUES (?, ?, ?)
               ON CONFLICT(career_id, subject_id) DO UPDATE SET min_marks=excluded.min_marks""",
            (career_id, subject_id, min_marks),
        )
    return career_id


def get_career(career_id):
    return run_query("SELECT * FROM careers WHERE id=?", (career_id,), fetchone=True)


def update_career(career_id, new_name, cutoffs: dict, replace=True):
    """Rename a career and set its cutoffs to exactly the given dict
    {subject_id: min_marks}. By default (replace=True) any existing
    cutoffs for subjects NOT included in `cutoffs` are removed — this
    matters because students within a stream often take different
    subject combinations, so a career should only require cutoffs for
    the subjects that actually matter to it."""
    run_query("UPDATE careers SET name=? WHERE id=?", (new_name, career_id))
    if replace:
        clear_career_cutoffs(career_id)
    for subject_id, min_marks in cutoffs.items():
        run_query(
            """INSERT INTO career_cutoffs (career_id, subject_id, min_marks) VALUES (?, ?, ?)
               ON CONFLICT(career_id, subject_id) DO UPDATE SET min_marks=excluded.min_marks""",
            (career_id, subject_id, min_marks),
        )


def clear_career_cutoffs(career_id):
    run_query("DELETE FROM career_cutoffs WHERE career_id=?", (career_id,))


def career_usage_counts(career_id):
    """Return how many students currently have this career as their dream."""
    student_count = run_query(
        "SELECT COUNT(*) as c FROM students WHERE career_id=?", (career_id,), fetchone=True
    )["c"]
    return student_count


def delete_career(career_id, cascade=False):
    """Delete a career and its cutoffs. If students reference this career
    and cascade=False, raises ValueError so the UI can confirm first.
    If cascade=True, those students' career_id is set to NULL."""
    student_count = career_usage_counts(career_id)
    if student_count and not cascade:
        raise ValueError(f"Career is assigned to {student_count} student(s).")
    if cascade:
        run_query("UPDATE students SET career_id=NULL WHERE career_id=?", (career_id,))
    run_query("DELETE FROM career_cutoffs WHERE career_id=?", (career_id,))
    run_query("DELETE FROM careers WHERE id=?", (career_id,))


def get_user(username):
    return run_query("SELECT * FROM users WHERE username=?", (username,), fetchone=True)


def verify_login(username, password):
    user = get_user(username)
    if user and user["password_hash"] == hash_password(password):
        return user
    return None
