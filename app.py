# app.py
# Main Flask application. Run with: python app.py
# Then open http://127.0.0.1:5000 in your browser.

import sqlite3
from datetime import date, timedelta
from flask import Flask, render_template, request, redirect, session, flash

app = Flask(__name__)
app.secret_key = "college-project-secret-key"

DB_NAME = "library.db"
LOAN_DAYS = 14
FINE_PER_DAY = 5


# ---------- HELPER FUNCTIONS ----------

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def calculate_fine(due_date_text, end_date):
    due = date.fromisoformat(due_date_text)
    late_days = (end_date - due).days

    if late_days > 0:
        return late_days * FINE_PER_DAY

    return 0


def is_student():
    return session.get("role") == "student"


def is_admin():
    return session.get("role") == "admin"


# ---------- PUBLIC PAGES ----------

@app.route("/")
def index():
    return render_template("index.html")


# ---------- LOGIN ----------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        role = request.form.get("role", "student")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        cursor = conn.cursor()

        # -------------------------
        # ADMIN / LIBRARIAN LOGIN
        # -------------------------

        if role == "admin":

            cursor.execute(
                """
                SELECT *
                FROM admins
                WHERE username = ? AND password = ?
                """,
                (username, password)
            )

        # -------------------------
        # STUDENT LOGIN
        # -------------------------

        else:

            cursor.execute(
                """
                SELECT *
                FROM students
                WHERE email = ? AND password = ?
                """,
                (username, password)
            )

        user = cursor.fetchone()
        conn.close()

        if user is None:

            if role == "admin":
                flash("Wrong admin username or password.", "error")
            else:
                flash("Wrong student email or password.", "error")

            return redirect("/login")

        # Save logged-in user in session
        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["role"] = role

        flash("Welcome, " + user["name"] + "!", "success")

        if role == "admin":
            return redirect("/admin")

        return redirect("/student")

    return render_template("login.html")


# ---------- STUDENT REGISTRATION ----------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        department = request.form.get("department", "").strip()
        semester = request.form.get("semester", "").strip()

        # Check required fields
        if not name or not email or not password or not department or not semester:
            flash("Please fill in all fields.", "error")
            return redirect("/register")

        # Check semester
        try:
            semester = int(semester)

            if semester < 1 or semester > 8:
                raise ValueError

        except ValueError:
            flash("Semester must be between 1 and 8.", "error")
            return redirect("/register")

        conn = get_db()
        cursor = conn.cursor()

        # Check if email already exists
        cursor.execute(
            "SELECT id FROM students WHERE email = ?",
            (email,)
        )

        existing_student = cursor.fetchone()

        if existing_student is not None:

            conn.close()

            flash(
                "An account with this email already exists.",
                "error"
            )

            return redirect("/register")

        # Create new student
        cursor.execute(
            """
            INSERT INTO students
            (name, email, password, department, semester)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                name,
                email,
                password,
                department,
                semester
            )
        )

        conn.commit()
        conn.close()

        flash(
            "Registration successful! You can now log in.",
            "success"
        )

        return redirect("/login")

    return render_template("register.html")


# ---------- LOGOUT ----------

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect("/")


# ---------- STUDENT PAGES ----------

@app.route("/student")
def student_dashboard():

    if not is_student():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT due_date
        FROM issues
        WHERE student_id = ?
        AND status = 'issued'
        """,
        (session["user_id"],)
    )

    current = cursor.fetchall()

    # Paid fines from returned books
    cursor.execute(
        """
        SELECT SUM(fine)
        FROM issues
        WHERE student_id = ?
        AND status = 'returned'
        """,
        (session["user_id"],)
    )

    past_fine = cursor.fetchone()[0] or 0

    conn.close()

    today = date.today()

    issued_count = len(current)
    overdue_count = 0
    pending_fine = 0

    for row in current:

        fine = calculate_fine(
            row["due_date"],
            today
        )

        if fine > 0:

            overdue_count += 1
            pending_fine += fine

    return render_template(
        "student_dashboard.html",
        issued_count=issued_count,
        overdue_count=overdue_count,
        current_fine=pending_fine + past_fine
    )


@app.route("/books")
def books():

    if not is_student():
        return redirect("/login")

    search = request.args.get(
        "search",
        ""
    ).strip()

    conn = get_db()
    cursor = conn.cursor()

    if search:

        like = "%" + search + "%"

        cursor.execute(
            """
            SELECT *
            FROM books
            WHERE title LIKE ?
            OR author LIKE ?
            OR category LIKE ?
            ORDER BY title
            """,
            (like, like, like)
        )

    else:

        cursor.execute(
            "SELECT * FROM books ORDER BY title"
        )

    book_list = cursor.fetchall()

    conn.close()

    return render_template(
        "books.html",
        books=book_list,
        search=search
    )


@app.route("/issue/<int:book_id>", methods=["POST"])
def issue_book(book_id):

    if not is_student():
        return redirect("/login")

    student_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    )

    book = cursor.fetchone()

    # No copies available
    if book is None or book["available_copies"] < 1:

        conn.close()

        flash(
            "Sorry, this book is not available right now.",
            "error"
        )

        return redirect("/books")

    # Student already has this book
    cursor.execute(
        """
        SELECT id
        FROM issues
        WHERE student_id = ?
        AND book_id = ?
        AND status = 'issued'
        """,
        (student_id, book_id)
    )

    if cursor.fetchone() is not None:

        conn.close()

        flash(
            "You already have this book.",
            "error"
        )

        return redirect("/books")

    # 14-day borrowing period
    issue_date = date.today()
    due_date = issue_date + timedelta(days=LOAN_DAYS)

    cursor.execute(
        """
        INSERT INTO issues
        (
            student_id,
            book_id,
            issue_date,
            due_date,
            fine,
            status
        )
        VALUES (?, ?, ?, ?, 0, 'issued')
        """,
        (
            student_id,
            book_id,
            issue_date.isoformat(),
            due_date.isoformat()
        )
    )

    cursor.execute(
        """
        UPDATE books
        SET available_copies = available_copies - 1
        WHERE id = ?
        """,
        (book_id,)
    )

    conn.commit()
    conn.close()

    flash(
        "Book issued! Please return it by "
        + due_date.isoformat()
        + ".",
        "success"
    )

    return redirect("/issued")


@app.route("/issued")
def issued_books():

    if not is_student():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            issues.id,
            books.title,
            issues.issue_date,
            issues.due_date
        FROM issues
        JOIN books
        ON issues.book_id = books.id
        WHERE issues.student_id = ?
        AND issues.status = 'issued'
        ORDER BY issues.due_date
        """,
        (session["user_id"],)
    )

    rows = cursor.fetchall()

    conn.close()

    today = date.today()

    issued = []

    for row in rows:

        fine = calculate_fine(
            row["due_date"],
            today
        )

        issued.append({
            "id": row["id"],
            "title": row["title"],
            "issue_date": row["issue_date"],
            "due_date": row["due_date"],
            "status": "Overdue" if fine > 0 else "Issued",
            "fine": fine
        })

    return render_template(
        "issued_books.html",
        issued=issued
    )


@app.route("/return/<int:issue_id>", methods=["POST"])
def return_book(issue_id):

    if not is_student():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    # Make sure this issue belongs to logged-in student
    cursor.execute(
        """
        SELECT *
        FROM issues
        WHERE id = ?
        AND student_id = ?
        AND status = 'issued'
        """,
        (
            issue_id,
            session["user_id"]
        )
    )

    issue = cursor.fetchone()

    if issue is None:

        conn.close()

        flash(
            "Issue record not found.",
            "error"
        )

        return redirect("/issued")

    today = date.today()

    fine = calculate_fine(
        issue["due_date"],
        today
    )

    cursor.execute(
        """
        UPDATE issues
        SET
            return_date = ?,
            fine = ?,
            status = 'returned'
        WHERE id = ?
        """,
        (
            today.isoformat(),
            fine,
            issue_id
        )
    )

    cursor.execute(
        """
        UPDATE books
        SET available_copies = available_copies + 1
        WHERE id = ?
        """,
        (issue["book_id"],)
    )

    conn.commit()
    conn.close()

    if fine > 0:

        flash(
            "Book returned late. Fine: Rs " + str(fine),
            "error"
        )

    else:

        flash(
            "Book returned on time. Thank you!",
            "success"
        )

    return redirect("/issued")


@app.route("/history")
def history():

    if not is_student():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            books.title,
            issues.issue_date,
            issues.due_date,
            issues.return_date,
            issues.fine
        FROM issues
        JOIN books
        ON issues.book_id = books.id
        WHERE issues.student_id = ?
        AND issues.status = 'returned'
        ORDER BY issues.return_date DESC
        """,
        (session["user_id"],)
    )

    rows = cursor.fetchall()

    conn.close()

    return render_template(
        "history.html",
        rows=rows
    )


# ---------- ADMIN PAGES ----------

@app.route("/admin")
def admin_dashboard():

    if not is_admin():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT SUM(total_copies) FROM books"
    )

    total_books = cursor.fetchone()[0] or 0

    cursor.execute(
        "SELECT COUNT(*) FROM students"
    )

    total_students = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT due_date
        FROM issues
        WHERE status = 'issued'
        """
    )

    current = cursor.fetchall()

    cursor.execute(
        """
        SELECT SUM(fine)
        FROM issues
        WHERE status = 'returned'
        """
    )

    past_fines = cursor.fetchone()[0] or 0

    conn.close()

    today = date.today()

    overdue = 0
    pending_fines = 0

    for row in current:

        fine = calculate_fine(
            row["due_date"],
            today
        )

        if fine > 0:

            overdue += 1
            pending_fines += fine

    return render_template(
        "admin_dashboard.html",
        total_books=total_books,
        total_students=total_students,
        issued_count=len(current),
        overdue_count=overdue,
        total_fines=past_fines + pending_fines
    )


@app.route("/admin/books", methods=["GET", "POST"])
def manage_books():

    if not is_admin():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    if request.method == "POST":

        book_id = request.form.get(
            "book_id",
            ""
        )

        title = request.form["title"].strip()
        author = request.form["author"].strip()
        category = request.form["category"].strip()

        try:
            total = int(
                request.form["total_copies"]
            )
        except ValueError:

            flash(
                "Total copies must be a number.",
                "error"
            )

            conn.close()

            return redirect("/admin/books")

        if (
            title == ""
            or author == ""
            or category == ""
            or total < 1
        ):

            flash(
                "Please fill all fields correctly.",
                "error"
            )

            conn.close()

            return redirect("/admin/books")

        if book_id == "":

            # Add new book
            cursor.execute(
                """
                INSERT INTO books
                (
                    title,
                    author,
                    category,
                    total_copies,
                    available_copies
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    title,
                    author,
                    category,
                    total,
                    total
                )
            )

            conn.commit()

            flash(
                "Book added successfully.",
                "success"
            )

        else:

            # Update existing book
            cursor.execute(
                """
                SELECT *
                FROM books
                WHERE id = ?
                """,
                (book_id,)
            )

            existing = cursor.fetchone()

            if existing is None:

                flash(
                    "Book not found.",
                    "error"
                )

            else:

                issued_now = (
                    existing["total_copies"]
                    - existing["available_copies"]
                )

                if total < issued_now:

                    flash(
                        "Total copies cannot be less than "
                        "the number currently issued.",
                        "error"
                    )

                else:

                    cursor.execute(
                        """
                        UPDATE books
                        SET
                            title = ?,
                            author = ?,
                            category = ?,
                            total_copies = ?,
                            available_copies = ?
                        WHERE id = ?
                        """,
                        (
                            title,
                            author,
                            category,
                            total,
                            total - issued_now,
                            book_id
                        )
                    )

                    conn.commit()

                    flash(
                        "Book updated.",
                        "success"
                    )

        conn.close()

        return redirect("/admin/books")

    edit_book = None

    edit_id = request.args.get("edit")

    if edit_id:

        cursor.execute(
            "SELECT * FROM books WHERE id = ?",
            (edit_id,)
        )

        edit_book = cursor.fetchone()

    cursor.execute(
        "SELECT * FROM books ORDER BY title"
    )

    book_list = cursor.fetchall()

    conn.close()

    return render_template(
        "manage_books.html",
        books=book_list,
        edit_book=edit_book
    )


@app.route(
    "/admin/books/delete/<int:book_id>",
    methods=["POST"]
)
def delete_book(book_id):

    if not is_admin():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM issues
        WHERE book_id = ?
        """,
        (book_id,)
    )

    if cursor.fetchone()[0] > 0:

        flash(
            "This book has issue records and cannot be deleted.",
            "error"
        )

    else:

        cursor.execute(
            "DELETE FROM books WHERE id = ?",
            (book_id,)
        )

        conn.commit()

        flash(
            "Book deleted.",
            "success"
        )

    conn.close()

    return redirect("/admin/books")


@app.route("/admin/students")
def students():

    if not is_admin():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    # Password is deliberately not selected
    cursor.execute(
        """
        SELECT
            id,
            name,
            email,
            department,
            semester
        FROM students
        ORDER BY name
        """
    )

    rows = cursor.fetchall()

    conn.close()

    return render_template(
        "students.html",
        students=rows
    )


@app.route("/admin/issues")
def issues():

    if not is_admin():
        return redirect("/login")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            students.name AS student,
            books.title AS book,
            issues.issue_date,
            issues.due_date,
            issues.return_date,
            issues.fine,
            issues.status
        FROM issues
        JOIN students
        ON issues.student_id = students.id
        JOIN books
        ON issues.book_id = books.id
        ORDER BY issues.issue_date DESC
        """
    )

    rows = cursor.fetchall()

    conn.close()

    today = date.today()

    issue_list = []

    for row in rows:

        fine = row["fine"]
        status = row["status"].capitalize()

        if row["status"] == "issued":

            fine = calculate_fine(
                row["due_date"],
                today
            )

            if fine > 0:
                status = "Overdue"

        issue_list.append({
            "student": row["student"],
            "book": row["book"],
            "issue_date": row["issue_date"],
            "due_date": row["due_date"],
            "return_date": row["return_date"] or "-",
            "fine": fine,
            "status": status
        })

    return render_template(
        "issues.html",
        issues=issue_list
    )


# ---------- RUN APPLICATION ----------

if __name__ == "__main__":
    app.run(debug=True)