import socket
import time

from flask import Flask, g, session
from sqlalchemy import inspect, text

from .config import Config
from .models import Option, Poll, SeedBatch, User, db
from . import seed_data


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


def migrate_schema(app: Flask) -> None:
    """Tiny auto-migration: add v1.1 (quiz mode) columns to a v1.0 database.

    create_all() only creates missing TABLES, it never adds COLUMNS, so an
    existing database from v1.0 needs these ALTER TABLE statements.
    Safe to run many times and from several replicas at once.
    """
    changes = {
        "polls": ("kind", "ALTER TABLE polls ADD COLUMN kind VARCHAR(10) NOT NULL DEFAULT 'poll'"),
        "options": ("is_correct", "ALTER TABLE options ADD COLUMN is_correct BOOLEAN NOT NULL DEFAULT FALSE"),
    }
    for table, (column, ddl) in changes.items():
        cols = {c["name"] for c in inspect(db.engine).get_columns(table)}
        if column in cols:
            continue
        try:
            with db.engine.begin() as conn:
                conn.execute(text(ddl))
            app.logger.info("Migrated: added %s.%s", table, column)
        except Exception as exc:  # another replica added it first
            app.logger.warning("Migration skipped for %s.%s: %s", table, column, exc)


def init_db(app: Flask, retries: int = 10, delay: float = 3.0) -> None:
    """Create tables and seed an admin + sample polls/quizzes. Retries while DB starts."""
    for attempt in range(1, retries + 1):
        try:
            db.create_all()
            break
        except Exception as exc:  # DB container may not be ready yet
            if attempt == retries:
                raise
            app.logger.warning("DB not ready (%s), retry %d/%d", exc, attempt, retries)
            time.sleep(delay)

    migrate_schema(app)

    try:
        if not User.query.filter_by(username=app.config["ADMIN_USERNAME"]).first():
            admin = User(username=app.config["ADMIN_USERNAME"], is_admin=True)
            admin.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(admin)
            db.session.commit()

        admin = User.query.filter_by(is_admin=True).first()
        admin_id = admin.id if admin else None

        if Poll.query.count() == 0:
            for q, opts in seed_data.BASE_POLLS:
                _add_poll(q, opts, admin_id)
            db.session.commit()

        if Poll.query.filter_by(kind="quiz").count() == 0:
            for q, opts, correct in seed_data.BASE_QUIZZES:
                _add_poll(q, opts, admin_id, correct=correct)
            db.session.commit()

        # v1.2: more polls & quizzes, added once (also to an existing v1.1 DB)
        if db.session.get(SeedBatch, seed_data.V12_BATCH) is None:
            existing = {p.question for p in Poll.query.all()}
            for q, opts in seed_data.V12_POLLS:
                if q not in existing:
                    _add_poll(q, opts, admin_id)
            for q, opts, correct in seed_data.V12_QUIZZES:
                if q not in existing:
                    _add_poll(q, opts, admin_id, correct=correct)
            db.session.add(SeedBatch(name=seed_data.V12_BATCH))
            db.session.commit()
    except Exception:
        # several replicas may seed at the same time -> ignore duplicate errors
        db.session.rollback()


def _add_poll(question, options, admin_id, correct=None):
    """Add one poll (correct=None) or quiz (correct=index of the right option)."""
    kind = "poll" if correct is None else "quiz"
    poll = Poll(question=question, kind=kind, created_by=admin_id)
    poll.options = [Option(text=o, is_correct=(i == correct)) for i, o in enumerate(options)]
    db.session.add(poll)
