from datetime import datetime, timezone


def utcnow():
    return datetime.now(timezone.utc)

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    votes = db.relationship("Vote", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, raw: str) -> None:
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)


class Poll(db.Model):
    __tablename__ = "polls"
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(255), nullable=False)
    kind = db.Column(db.String(10), default="poll", nullable=False)  # "poll" | "quiz"
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    options = db.relationship("Option", back_populates="poll", cascade="all, delete-orphan",
                              order_by="Option.id")
    votes = db.relationship("Vote", back_populates="poll", cascade="all, delete-orphan")

    @property
    def is_quiz(self) -> bool:
        return self.kind == "quiz"

    @property
    def correct_option(self):
        return next((o for o in self.options if o.is_correct), None)

    def correct_count(self) -> int:
        """Quiz only: how many voters chose the correct answer."""
        c = self.correct_option
        return len(c.votes) if c else 0

    def results(self):
        """Return list of (option, count, percent) and total votes."""
        total = len(self.votes)
        rows = []
        for opt in self.options:
            count = len(opt.votes)
            pct = round(count * 100 / total, 1) if total else 0
            rows.append((opt, count, pct))
        return rows, total


class Option(db.Model):
    __tablename__ = "options"
    id = db.Column(db.Integer, primary_key=True)
    poll_id = db.Column(db.Integer, db.ForeignKey("polls.id", ondelete="CASCADE"), nullable=False)
    text = db.Column(db.String(150), nullable=False)
    is_correct = db.Column(db.Boolean, default=False, nullable=False)  # quiz answer key

    poll = db.relationship("Poll", back_populates="options")
    votes = db.relationship("Vote", back_populates="option", cascade="all, delete-orphan")


class Vote(db.Model):
    __tablename__ = "votes"
    __table_args__ = (db.UniqueConstraint("user_id", "poll_id", name="uq_one_vote_per_poll"),)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    poll_id = db.Column(db.Integer, db.ForeignKey("polls.id", ondelete="CASCADE"), nullable=False)
    option_id = db.Column(db.Integer, db.ForeignKey("options.id", ondelete="CASCADE"), nullable=False)
    voted_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="votes")
    poll = db.relationship("Poll", back_populates="votes")
    option = db.relationship("Option", back_populates="votes")


class SeedBatch(db.Model):
    """Remembers which sample-content batches were already added (v1.2)."""
    __tablename__ = "seed_batches"
    name = db.Column(db.String(50), primary_key=True)
    applied_at = db.Column(db.DateTime, default=utcnow, nullable=False)
