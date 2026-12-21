# Student Book Issue Management System

## 1. Project Overview
A simple college library web app. Students log in to search, issue and return books and see their fines. The librarian (admin) manages books and watches all issues, overdue books and fines.

## 2. Features
**Student:** login/logout, view and search books, issue a book, view issued books, return a book, view history, see fines.
**Admin:** login/logout, dashboard with totals, add/edit/delete books, view students, view all issues with fines.

**Rules:** no issue if no copies left; cannot issue the same book twice at once; 14-day loan; late return fine = Rs 5 per day.

## 3. Technologies
Python 3, Flask, SQLite (built-in `sqlite3`), HTML, CSS, vanilla JavaScript.

## 4. Install Python
Download Python 3 from https://www.python.org/downloads/ . On Windows, tick **"Add Python to PATH"** during install. Check with:
```
python --version
```

## 5. Install Flask
Open a terminal inside the project folder and run:
```
pip install -r requirements.txt
```

## 6. Initialize the database
```
python database.py
```
This creates `library.db` with tables and sample data. Run it again any time to reset the data.

## 7. Run the project
```
python app.py
```
Open **http://127.0.0.1:5000** in your browser. Press `Ctrl + C` in the terminal to stop.

## 8. Demo accounts
| Role | Username | Password |
|---|---|---|
| Student | student@example.com | student123 |
| Admin | admin | admin123 |

Other sample students use password `pass123` (e.g. aarav@example.com).

## 9. Project Structure
```
student-book-management/
├── app.py               # all Flask routes
├── database.py          # creates tables + sample data
├── library.db           # created by database.py
├── requirements.txt
├── templates/           # HTML pages (base.html holds the navbar)
└── static/
    ├── style.css
    └── script.js        # confirm dialogs, login label, auto-hide alerts
```

## 10. Future Improvements
Password hashing, student self-registration, email reminders before due date, fine payment tracking, book reservations, barcode scanning.
