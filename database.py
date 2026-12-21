# database.py
# Run this file ONCE to create library.db with all tables and sample data:
#     python database.py
# Running it again deletes the old data and starts fresh.

import sqlite3
import os
from datetime import date, timedelta

DB_NAME = "library.db"

# Remove the old database so we always start clean
if os.path.exists(DB_NAME):
    os.remove(DB_NAME)

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

# ---------- CREATE TABLES ----------

cursor.execute("""
CREATE TABLE students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    department TEXT,
    semester INTEGER
)
""")

cursor.execute("""
CREATE TABLE admins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    category TEXT,
    total_copies INTEGER NOT NULL,
    available_copies INTEGER NOT NULL
)
""")

# status is either 'issued' or 'returned'
cursor.execute("""
CREATE TABLE issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    fine INTEGER DEFAULT 0,
    status TEXT NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(id),
    FOREIGN KEY (book_id) REFERENCES books(id)
)
""")

# ---------- SAMPLE DATA ----------

cursor.execute(
    "INSERT INTO admins (name, username, password) VALUES (?, ?, ?)",
    ("Librarian", "admin", "admin123")
)

students = [
    ("Demo Student", "student@example.com", "student123", "CSE", 5),
    ("Aarav Sharma", "aarav@example.com", "pass123", "CSE", 3),
    ("Priya Das", "priya@example.com", "pass123", "ECE", 5),
    ("Rohan Gupta", "rohan@example.com", "pass123", "ME", 7),
    ("Sneha Roy", "sneha@example.com", "pass123", "IT", 3),
    ("Arjun Mehta", "arjun@example.com", "pass123", "CSE", 1),
    ("Ananya Sen", "ananya@example.com", "pass123", "EE", 5),
    ("Karan Singh", "karan@example.com", "pass123", "CE", 7),
    ("Ishita Paul", "ishita@example.com", "pass123", "IT", 1),
    ("Vikram Bose", "vikram@example.com", "pass123", "ECE", 3),
]
for s in students:
    cursor.execute(
        "INSERT INTO students (name, email, password, department, semester) VALUES (?, ?, ?, ?, ?)",
        s
    )

# (title, author, category, total_copies)
books = [
    ("Let Us C", "Yashavant Kanetkar", "Programming", 5),
    ("Python Crash Course", "Eric Matthes", "Programming", 4),
    ("Clean Code", "Robert C. Martin", "Programming", 3),
    ("Introduction to Algorithms", "Thomas H. Cormen", "Computer Science", 3),
    ("Operating System Concepts", "Abraham Silberschatz", "Computer Science", 4),
    ("Database System Concepts", "Abraham Silberschatz", "Computer Science", 3),
    ("Computer Networks", "Andrew S. Tanenbaum", "Computer Science", 2),
    ("Software Engineering", "Ian Sommerville", "Software Engineering", 4),
    ("Software Engineering: A Practitioner's Approach", "Roger S. Pressman", "Software Engineering", 2),
    ("Higher Engineering Mathematics", "B.S. Grewal", "Mathematics", 6),
    ("Discrete Mathematics", "Kenneth H. Rosen", "Mathematics", 3),
    ("Digital Logic and Computer Design", "M. Morris Mano", "Electronics", 3),
    ("Engineering Physics", "H.K. Malik", "Physics", 4),
    ("Wings of Fire", "A.P.J. Abdul Kalam", "General", 2),
    ("The Pragmatic Programmer", "Andrew Hunt", "Programming", 1),
]
for b in books:
    # At the start, available copies = total copies
    cursor.execute(
        "INSERT INTO books (title, author, category, total_copies, available_copies) VALUES (?, ?, ?, ?, ?)",
        (b[0], b[1], b[2], b[3], b[3])
    )

# A few issue records, created relative to today so the demo always
# shows one on-time book, one overdue book and one returned-with-fine book.
today = date.today()

def add_issue(student_id, book_id, days_ago, returned_days_ago=None):
    issue_date = today - timedelta(days=days_ago)
    due_date = issue_date + timedelta(days=14)
    if returned_days_ago is None:
        # Still issued: reduce available copies by 1
        cursor.execute(
            "INSERT INTO issues (student_id, book_id, issue_date, due_date, return_date, fine, status) VALUES (?, ?, ?, ?, NULL, 0, 'issued')",
            (student_id, book_id, issue_date.isoformat(), due_date.isoformat())
        )
        cursor.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id = ?", (book_id,))
    else:
        return_date = today - timedelta(days=returned_days_ago)
        late_days = (return_date - due_date).days
        fine = late_days * 5 if late_days > 0 else 0
        cursor.execute(
            "INSERT INTO issues (student_id, book_id, issue_date, due_date, return_date, fine, status) VALUES (?, ?, ?, ?, ?, ?, 'returned')",
            (student_id, book_id, issue_date.isoformat(), due_date.isoformat(), return_date.isoformat(), fine)
        )

add_issue(1, 2, 3)            # demo student: on time
add_issue(1, 4, 20)           # demo student: overdue by 6 days
add_issue(1, 8, 40, 20)       # demo student: returned 6 days late -> Rs 30 fine
add_issue(2, 1, 5)
add_issue(3, 5, 18)           # overdue
add_issue(4, 10, 30, 18)      # returned on time
add_issue(5, 14, 2)

conn.commit()
conn.close()

print("Database created: library.db")
print("Admin login   -> admin / admin123")
print("Student login -> student@example.com / student123")
