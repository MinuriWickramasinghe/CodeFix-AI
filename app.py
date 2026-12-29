
import os
from functools import wraps

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

from database import init_db, get_db
from analyzer import analyze_code


app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "codefix-ai-local-development-key-change-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# Initialize Supabase PostgreSQL database
init_db()


# ---------------------------------------
# LOGIN REQUIRED DECORATOR
# ---------------------------------------

def login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


# ---------------------------------------
# SAVE CODE SUBMISSION
# ---------------------------------------

def save_submission(title, code):

    result = analyze_code(code)

    db = get_db()

    try:

        cursor = db.execute(
            """
            INSERT INTO submissions
            (
                user_id,
                title,
                code,
                error_category,
                severity,
                message,
                hint,
                code_level
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            RETURNING id
            """,
            (
                session["user_id"],
                title[:100],
                code,
                result["category"],
                result["severity"],
                result["message"],
                result["hint"],
                result["level"]
            )
        )

        db.commit()

        submission = cursor.fetchone()

        return submission["id"]

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# ---------------------------------------
# HOME
# ---------------------------------------

@app.route("/")
def home():

    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ---------------------------------------
# REGISTER
# ---------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        if not username or not email or len(password) < 6:

            flash(
                "Enter all details. Password must contain at least 6 characters.",
                "warning"
            )

        else:

            db = get_db()

            try:

                db.execute(
                    """
                    INSERT INTO users
                    (username, email, password_hash)
                    VALUES (?, ?, ?)
                    """,
                    (
                        username,
                        email,
                        generate_password_hash(password)
                    )
                )

                db.commit()

                flash(
                    "Your account was created. Please log in.",
                    "success"
                )

                return redirect(url_for("login"))

            except Exception:

                db.rollback()

                flash(
                    "That email address may already be registered.",
                    "danger"
                )

            finally:
                db.close()

    return render_template("register.html")


# ---------------------------------------
# LOGIN
# ---------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        db = get_db()

        try:

            user = db.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        finally:
            db.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]

            return redirect(url_for("dashboard"))

        flash(
            "Incorrect email or password.",
            "danger"
        )

    return render_template("login.html")


# ---------------------------------------
# LOGOUT
# ---------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(url_for("login"))


# ---------------------------------------
# DASHBOARD
# ---------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    db = get_db()

    uid = session["user_id"]

    try:

        rows = db.execute(
            """
            SELECT *
            FROM submissions
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 5
            """,
            (uid,)
        ).fetchall()

        counts = db.execute(
            """
            SELECT
                error_category,
                COUNT(*) AS total
            FROM submissions
            WHERE user_id = ?
            AND error_category != 'No error'
            GROUP BY error_category
            ORDER BY total DESC
            """,
            (uid,)
        ).fetchall()

        total = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM submissions
            WHERE user_id = ?
            """,
            (uid,)
        ).fetchone()["total"]

        no_errors = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM submissions
            WHERE user_id = ?
            AND error_category = 'No error'
            """,
            (uid,)
        ).fetchone()["total"]

        advanced = db.execute(
            """
            SELECT COUNT(*) AS total
            FROM submissions
            WHERE user_id = ?
            AND code_level = 'Advanced'
            """,
            (uid,)
        ).fetchone()["total"]

    finally:
        db.close()

    return render_template(
        "dashboard.html",
        rows=rows,
        counts=counts,
        total=total,
        no_errors=no_errors,
        advanced=advanced
    )


# ---------------------------------------
# CODE ANALYSIS
# ---------------------------------------

@app.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():

    if request.method == "POST":

        code = request.form.get("code", "")

        title = request.form.get(
            "title", ""
        ).strip() or "Untitled submission"

        if not code.strip():

            flash(
                "Please enter your Python code.",
                "warning"
            )

        else:

            sid = save_submission(title, code)

            return redirect(
                url_for("result", sid=sid)
            )

    return render_template("analyze.html")


# ---------------------------------------
# UPLOAD PYTHON FILE
# ---------------------------------------

@app.route("/upload", methods=["POST"])
@login_required
def upload():

    uploaded = request.files.get("python_file")

    if not uploaded or not uploaded.filename:

        flash(
            "Please choose a Python file.",
            "warning"
        )

        return redirect(url_for("analyze"))

    if not uploaded.filename.lower().endswith(".py"):

        flash(
            "Only .py files are accepted.",
            "danger"
        )

        return redirect(url_for("analyze"))

    try:

        code = uploaded.read(
            1024 * 1024 + 1
        ).decode("utf-8")

    except UnicodeDecodeError:

        flash(
            "The file must use UTF-8 encoding.",
            "danger"
        )

        return redirect(url_for("analyze"))

    if len(code.encode("utf-8")) > 1024 * 1024:

        flash(
            "The file is larger than the 1 MB limit.",
            "danger"
        )

        return redirect(url_for("analyze"))

    filename = (
        secure_filename(uploaded.filename)
        or "Uploaded Python file"
    )

    sid = save_submission(filename, code)

    return redirect(
        url_for("result", sid=sid)
    )


# ---------------------------------------
# ANALYSIS RESULT
# ---------------------------------------

@app.route("/result/<int:sid>")
@login_required
def result(sid):

    db = get_db()

    try:

        row = db.execute(
            """
            SELECT *
            FROM submissions
            WHERE id = ?
            AND user_id = ?
            """,
            (
                sid,
                session["user_id"]
            )
        ).fetchone()

    finally:
        db.close()

    if row is None:
        abort(404)

    return render_template(
        "result.html",
        row=row
    )


# ---------------------------------------
# SUBMISSION HISTORY
# ---------------------------------------

@app.route("/history")
@login_required
def history():

    query = request.args.get(
        "q", ""
    ).strip()

    category = request.args.get(
        "category", ""
    ).strip()

    sql = """
        SELECT *
        FROM submissions
        WHERE user_id = ?
    """

    args = [session["user_id"]]

    if query:

        sql += """
            AND (
                title LIKE ?
                OR code LIKE ?
                OR error_category LIKE ?
            )
        """

        search_value = f"%{query}%"

        args.extend([
            search_value,
            search_value,
            search_value
        ])

    if category:

        sql += " AND error_category = ?"

        args.append(category)

    sql += " ORDER BY created_at DESC"

    db = get_db()

    try:

        rows = db.execute(
            sql,
            args
        ).fetchall()

        categories = db.execute(
            """
            SELECT DISTINCT error_category
            FROM submissions
            WHERE user_id = ?
            ORDER BY error_category
            """,
            (session["user_id"],)
        ).fetchall()

    finally:
        db.close()

    return render_template(
        "history.html",
        rows=rows,
        categories=categories,
        search_query=query,
        selected_category=category
    )


# ---------------------------------------
# DELETE SUBMISSION
# ---------------------------------------

@app.route("/delete/<int:sid>", methods=["POST"])
@login_required
def delete(sid):

    db = get_db()

    try:

        db.execute(
            """
            DELETE FROM submissions
            WHERE id = ?
            AND user_id = ?
            """,
            (
                sid,
                session["user_id"]
            )
        )

        db.commit()

    except Exception:

        db.rollback()
        raise

    finally:
        db.close()

    flash(
        "Submission deleted.",
        "success"
    )

    return redirect(url_for("history"))


# ---------------------------------------
# LEARNING CENTER
# ---------------------------------------

@app.route("/learning")
@login_required
def learning():

    topics = [

        {
            "name": "Python Syntax",
            "level": "Beginner",
            "description": "Learn statements, colons, brackets and quotation marks.",
            "examples": "if, for, while, print"
        },

        {
            "name": "Indentation",
            "level": "Beginner",
            "description": "Understand code blocks and consistent four-space indentation.",
            "examples": "if blocks, loops, functions"
        },

        {
            "name": "Variables & NameError",
            "level": "Beginner",
            "description": "Create variables, assign values and use names consistently.",
            "examples": "variables, assignment, naming"
        },

        {
            "name": "Data Types & TypeError",
            "level": "Beginner",
            "description": "Work with strings, integers, floats and type conversion.",
            "examples": "str(), int(), input()"
        },

        {
            "name": "Lists & IndexError",
            "level": "Intermediate",
            "description": "Access list items safely and understand zero-based indexing.",
            "examples": "lists, indexes, len()"
        },

        {
            "name": "Functions & Problem Solving",
            "level": "Intermediate",
            "description": "Break problems into reusable functions and return values.",
            "examples": "def, parameters, return"
        },

        {
            "name": "Safe Division",
            "level": "Beginner",
            "description": "Check denominators before division to prevent ZeroDivisionError.",
            "examples": "if denominator != 0"
        }

    ]

    return render_template(
        "learning.html",
        topics=topics
    )


# ---------------------------------------
# ERROR HANDLERS
# ---------------------------------------

@app.errorhandler(404)
def not_found(error):

    return render_template(
        "error.html",
        code=404,
        message="The page or submission could not be found."
    ), 404


@app.errorhandler(413)
def too_large(error):

    flash(
        "The uploaded content is too large. Maximum size is 1 MB.",
        "danger"
    )

    return redirect(url_for("analyze"))


# ---------------------------------------
# RUN APPLICATION
# ---------------------------------------

if __name__ == "__main__":

    app.run(
        debug=os.environ.get("FLASK_DEBUG", "0") == "1"
    )
