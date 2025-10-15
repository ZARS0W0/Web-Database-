#!/usr/bin/env python3
import sqlite3, pathlib, datetime, bcrypt

DB = pathlib.Path(__file__).with_name("RATSS.db")
db = sqlite3.connect(DB)
c = db.cursor()

# --- core tables -----------------------------------------------------------
c.execute("""
CREATE TABLE IF NOT EXISTS colleges(
    college_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    college_name TEXT UNIQUE NOT NULL,
    dean_id      INTEGER,
    FOREIGN KEY (dean_id) REFERENCES professors(professor_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS departments(
    department_id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT NOT NULL,
    college_id      INTEGER NOT NULL,
    head_id         INTEGER,
    FOREIGN KEY (college_id) REFERENCES colleges(college_id),
    FOREIGN KEY (head_id)    REFERENCES professors(professor_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS professors(
    professor_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name    TEXT NOT NULL,
    last_name     TEXT NOT NULL,
    email         TEXT UNIQUE NOT NULL,
    phone_number  TEXT UNIQUE NOT NULL,
    office        TEXT,
    department_id INTEGER,
    salary        REAL,
    status        TEXT DEFAULT 'active',
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS students(
    student_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    student_no   TEXT UNIQUE NOT NULL,
    first_name   TEXT NOT NULL,
    last_name    TEXT NOT NULL,
    email        TEXT UNIQUE NOT NULL,
    phone        TEXT,
    dob          DATE,
    gender       TEXT,
    enrollment   DATE DEFAULT (DATE('now')),
    status       TEXT DEFAULT 'active',
    major_id     INTEGER NOT NULL,
    minor_id     INTEGER,
    gpa          REAL DEFAULT 0,
    FOREIGN KEY (major_id) REFERENCES departments(department_id),
    FOREIGN KEY (minor_id) REFERENCES departments(department_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS courses(
    course_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code TEXT UNIQUE NOT NULL,
    course_name TEXT NOT NULL,
    department_id INTEGER NOT NULL,
    credits     INTEGER NOT NULL,
    description TEXT,
    status      TEXT DEFAULT 'active',
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS course_schedule(
    schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id   INTEGER NOT NULL,
    professor_id INTEGER NOT NULL,
    room        TEXT,
    semester    TEXT NOT NULL,
    year        INTEGER NOT NULL,
    day         TEXT NOT NULL,
    start_time  TIME NOT NULL,
    end_time    TIME NOT NULL,
    max_cap     INTEGER DEFAULT 30,
    cur_cap     INTEGER DEFAULT 0,
    FOREIGN KEY (course_id)   REFERENCES courses(course_id),
    FOREIGN KEY (professor_id) REFERENCES professors(professor_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS enrollments(
    enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id    INTEGER NOT NULL,
    schedule_id   INTEGER NOT NULL,
    enroll_date   DATE DEFAULT (DATE('now')),
    grade         TEXT,
    status        TEXT DEFAULT 'enrolled',
    FOREIGN KEY (student_id)  REFERENCES students(student_id),
    FOREIGN KEY (schedule_id) REFERENCES course_schedule(schedule_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS staff(
    staff_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name  TEXT NOT NULL,
    last_name   TEXT NOT NULL,
    email       TEXT UNIQUE NOT NULL,
    phone       TEXT,
    position    TEXT NOT NULL,
    department  TEXT,
    hire_date   DATE DEFAULT (DATE('now')),
    salary      REAL,
    status      TEXT DEFAULT 'active'
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS tuition_fees(
    fee_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    fee_name TEXT NOT NULL,
    fee_type TEXT NOT NULL,
    amount   REAL NOT NULL,
    year     TEXT NOT NULL,
    semester TEXT,
    due_date DATE
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS student_accounts(
    account_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL,
    fee_id      INTEGER NOT NULL,
    amount_due  REAL NOT NULL,
    amount_paid REAL DEFAULT 0,
    due_date    DATE NOT NULL,
    status      TEXT DEFAULT 'pending',
    FOREIGN KEY (student_id) REFERENCES students(student_id),
    FOREIGN KEY (fee_id)     REFERENCES tuition_fees(fee_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS libraries(
    library_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    location    TEXT NOT NULL,
    hours       TEXT
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS books(
    book_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn        TEXT UNIQUE,
    title       TEXT NOT NULL,
    author      TEXT NOT NULL,
    category    TEXT,
    library_id  INTEGER NOT NULL,
    total       INTEGER DEFAULT 1,
    available   INTEGER DEFAULT 1,
    FOREIGN KEY (library_id) REFERENCES libraries(library_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS clubs(
    club_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT UNIQUE NOT NULL,
    description TEXT,
    advisor_id  INTEGER,
    FOREIGN KEY (advisor_id) REFERENCES professors(professor_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS events(
    event_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    description TEXT,
    event_date DATE NOT NULL,
    start_time TIME,
    end_time   TIME,
    location   TEXT,
    organizer  TEXT,
    max_pax    INTEGER,
    cur_pax    INTEGER DEFAULT 0,
    status     TEXT DEFAULT 'scheduled'
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS sports(
    sport_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT UNIQUE NOT NULL,
    season   TEXT,
    coach_id INTEGER,
    FOREIGN KEY (coach_id) REFERENCES staff(staff_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS research_projects(
    project_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    description  TEXT,
    department_id INTEGER NOT NULL,
    pi_id        INTEGER NOT NULL,
    start_date   DATE DEFAULT (DATE('now')),
    end_date     DATE,
    budget       REAL,
    status       TEXT DEFAULT 'active',
    FOREIGN KEY (department_id) REFERENCES departments(department_id),
    FOREIGN KEY (pi_id)         REFERENCES professors(professor_id)
)""")

c.execute("""
CREATE TABLE IF NOT EXISTS alumni(
    alumni_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER UNIQUE NOT NULL,
    grad_year  INTEGER NOT NULL,
    degree     TEXT NOT NULL,
    email      TEXT,
    phone      TEXT,
    FOREIGN KEY (student_id) REFERENCES students(student_id)
)""")

# --- admin table ------------------------------------------------------------
c.execute("""
CREATE TABLE IF NOT EXISTS admins(
    admin_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    username     TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    email        TEXT UNIQUE NOT NULL,
    role         TEXT DEFAULT 'admin',
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)""")

# --- seed demo admin --------------------------------------------------------
if not c.execute("SELECT 1 FROM admins WHERE username='admin'").fetchone():
    pw = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode()
    c.execute("INSERT INTO admins(username,password_hash,email) VALUES (?,?,?)",
              ("admin", pw, "admin@ratss.edu"))

# --- done -------------------------------------------------------------------
db.commit()
db.close()
print("✅  RATSS.db created/updated – demo admin: admin / admin123")