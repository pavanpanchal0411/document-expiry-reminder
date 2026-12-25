import os
import sqlite3
from datetime import date, datetime

from flask import Flask, flash, redirect, render_template, request, url_for

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "documents.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = "local-demo-secret-change-before-deployment"
app.config["DATABASE"] = DATABASE


def get_db():
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                owner_name TEXT NOT NULL,
                owner_email TEXT NOT NULL,
                issue_date TEXT,
                expiry_date TEXT NOT NULL,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def get_status(expiry_text):
    expiry = parse_date(expiry_text)
    if expiry is None:
        return "Unknown", None
    days_left = (expiry - date.today()).days
    if days_left < 0:
        return "Expired", days_left
    if days_left <= 7:
        return "Critical", days_left
    if days_left <= 15:
        return "Urgent", days_left
    if days_left <= 30:
        return "Expiring Soon", days_left
    return "Valid", days_left


def load_documents():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM documents ORDER BY expiry_date ASC").fetchall()
    documents = []
    for row in rows:
        item = dict(row)
        item["status"], item["days_left"] = get_status(item["expiry_date"])
        documents.append(item)
    return documents


@app.route("/")
def dashboard():
    documents = load_documents()
    counts = {
        "total": len(documents),
        "valid": sum(d["status"] == "Valid" for d in documents),
        "upcoming": sum(d["status"] in ("Expiring Soon", "Urgent", "Critical") for d in documents),
        "expired": sum(d["status"] == "Expired" for d in documents),
    }
    alerts = [d for d in documents if d["status"] in ("Expiring Soon", "Urgent", "Critical", "Expired")]

    query = request.args.get("q", "").strip().lower()
    status_filter = request.args.get("status", "").strip()
    if query:
        documents = [d for d in documents if query in d["name"].lower()
                     or query in d["owner_name"].lower()
                     or query in d["category"].lower()
                     or query in d["owner_email"].lower()]
    if status_filter:
        documents = [d for d in documents if d["status"] == status_filter]

    return render_template("dashboard.html", documents=documents, counts=counts,
                           alerts=alerts, query=query, status_filter=status_filter)


@app.route("/documents/add", methods=["GET", "POST"])
def add_document():
    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        category = form.get("category", "").strip()
        owner_name = form.get("owner_name", "").strip()
        owner_email = form.get("owner_email", "").strip()
        issue_date = form.get("issue_date", "").strip() or None
        expiry_date = form.get("expiry_date", "").strip()
        notes = form.get("notes", "").strip()

        if not all([name, category, owner_name, owner_email, expiry_date]):
            flash("Please fill in all required fields.", "danger")
            return render_template("document_form.html", document=form, page_title="Add Document")
        if not parse_date(expiry_date):
            flash("Please enter a valid expiry date.", "danger")
            return render_template("document_form.html", document=form, page_title="Add Document")
        if issue_date and not parse_date(issue_date):
            flash("Please enter a valid issue date.", "danger")
            return render_template("document_form.html", document=form, page_title="Add Document")
        if issue_date and parse_date(issue_date) > parse_date(expiry_date):
            flash("Issue date cannot be later than expiry date.", "danger")
            return render_template("document_form.html", document=form, page_title="Add Document")

        with get_db() as conn:
            conn.execute("""
                INSERT INTO documents
                (name, category, owner_name, owner_email, issue_date, expiry_date, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (name, category, owner_name, owner_email, issue_date, expiry_date, notes,
                  datetime.now().isoformat(timespec="seconds")))
        flash("Document added successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("document_form.html", document={}, page_title="Add Document")


@app.route("/documents/<int:document_id>/edit", methods=["GET", "POST"])
def edit_document(document_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
    if row is None:
        flash("Document not found.", "warning")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        category = form.get("category", "").strip()
        owner_name = form.get("owner_name", "").strip()
        owner_email = form.get("owner_email", "").strip()
        issue_date = form.get("issue_date", "").strip() or None
        expiry_date = form.get("expiry_date", "").strip()
        notes = form.get("notes", "").strip()

        if not all([name, category, owner_name, owner_email, expiry_date]):
            flash("Please fill in all required fields.", "danger")
            return render_template("document_form.html", document=form, page_title="Edit Document", document_id=document_id)
        if not parse_date(expiry_date) or (issue_date and not parse_date(issue_date)):
            flash("Please enter valid dates.", "danger")
            return render_template("document_form.html", document=form, page_title="Edit Document", document_id=document_id)
        if issue_date and parse_date(issue_date) > parse_date(expiry_date):
            flash("Issue date cannot be later than expiry date.", "danger")
            return render_template("document_form.html", document=form, page_title="Edit Document", document_id=document_id)

        with get_db() as conn:
            conn.execute("""
                UPDATE documents
                SET name=?, category=?, owner_name=?, owner_email=?, issue_date=?, expiry_date=?, notes=?
                WHERE id=?
            """, (name, category, owner_name, owner_email, issue_date, expiry_date, notes, document_id))
        flash("Document updated successfully.", "success")
        return redirect(url_for("dashboard"))

    return render_template("document_form.html", document=dict(row), page_title="Edit Document", document_id=document_id)


@app.route("/documents/<int:document_id>/delete", methods=["POST"])
def delete_document(document_id):
    with get_db() as conn:
        conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    flash("Document deleted if it existed.", "info")
    return redirect(url_for("dashboard"))


@app.route("/health")
def health():
    return {"status": "ok", "database": os.path.exists(DATABASE)}


init_db()

if __name__ == "__main__":
    app.run(debug=True)
