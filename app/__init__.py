import socket
import time

from flask import Flask, g, session
from sqlalchemy import text

from .config import Config
from .models import Option, Poll, User, db


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    db.init_app(app)

    from .auth import bp as auth_bp
    from .polls import bp as polls_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(polls_bp)

    @app.before_request
    def load_user():
        uid = session.get("user_id")
        g.user = db.session.get(User, uid) if uid else None

    @app.context_processor
    def inject_globals():
        # hostname shows which VM / container / pod served the request
        return {"current_user": g.get("user"), "served_by": socket.gethostname()}

    @app.get("/healthz")
    def healthz():
        """Liveness/readiness probe: checks the app AND the DB connection."""
        try:
            db.session.execute(text("SELECT 1"))
            return {"status": "ok", "db": "up", "host": socket.gethostname()}, 200
        except Exception as exc:  # pragma: no cover
            return {"status": "error", "db": "down", "detail": str(exc)}, 503

    with app.app_context():
        init_db(app)

    return app


def init_db(app: Flask, retries: int = 10, delay: float = 3.0) -> None:
    """Create tables and seed an admin + sample poll. Retries while DB starts."""
    for attempt in range(1, retries + 1):
        try:
            db.create_all()
            break
        except Exception as exc:  # DB container may not be ready yet
            if attempt == retries:
                raise
            app.logger.warning("DB not ready (%s), retry %d/%d", exc, attempt, retries)
            time.sleep(delay)

    try:
        if not User.query.filter_by(username=app.config["ADMIN_USERNAME"]).first():
            admin = User(username=app.config["ADMIN_USERNAME"], is_admin=True)
            admin.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(admin)
            db.session.commit()

        if Poll.query.count() == 0:
            admin = User.query.filter_by(is_admin=True).first()
            samples = [
                ("Which deployment method do you prefer?",
                 ["Virtual Machine", "Docker", "Kubernetes", "Hybrid"]),
                ("Best database for small web apps?", ["SQLite", "PostgreSQL", "MySQL"]),
            ]
            for q, opts in samples:
                poll = Poll(question=q, created_by=admin.id if admin else None)
                poll.options = [Option(text=o) for o in opts]
                db.session.add(poll)
            db.session.commit()
    except Exception:
        # several replicas may seed at the same time -> ignore duplicate errors
        db.session.rollback()
