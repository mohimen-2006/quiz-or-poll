from functools import wraps

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from .models import User, db

bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in first.", "error")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not g.user.is_admin:
            flash("Admins only.", "error")
            return redirect(url_for("polls.index"))
        return view(*args, **kwargs)
    return wrapped


def validate_credentials(username: str, password: str) -> str | None:
    """Return an error message, or None if the input is valid."""
    if not username or not password:
        return "Username and password are required."
    if len(username) < 3 or len(username) > 50:
        return "Username must be 3-50 characters."
    if not username.replace("_", "").isalnum():
        return "Username may contain only letters, numbers and _."
    if len(password) < 6:
        return "Password must be at least 6 characters."
    return None


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        error = validate_credentials(username, password)
        if not error and password != confirm:
            error = "Passwords do not match."
        if not error and User.query.filter_by(username=username).first():
            error = "Username already taken."
        if error:
            flash(error, "error")
            return render_template("register.html", username=username), 400
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Account created. You can log in now.", "success")
        return redirect(url_for("auth.login"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username and password are required.", "error")
            return render_template("login.html", username=username), 400
        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            flash("Invalid username or password.", "error")
            return render_template("login.html", username=username), 401
        session.clear()
        session["user_id"] = user.id
        flash(f"Welcome, {user.username}!", "success")
        nxt = request.args.get("next")
        if nxt and nxt.startswith("/") and not nxt.startswith("//"):
            return redirect(nxt)
        return redirect(url_for("polls.index"))
    return render_template("login.html")


@bp.get("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
