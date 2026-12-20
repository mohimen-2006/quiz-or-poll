from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from .auth import admin_required, login_required
from .models import Option, Poll, User, Vote, db

bp = Blueprint("polls", __name__)


def _active(kind=None):
    q = Poll.query.filter_by(is_active=True)
    if kind:
        q = q.filter_by(kind=kind)
    return q.order_by(Poll.created_at.desc(), Poll.id.desc()).all()


def _my_progress():
    """(set of poll ids the user answered, quiz score tuple or None)."""
    voted_ids, score = set(), None
    if g.user:
        voted_ids = {v.poll_id for v in g.user.votes}
        quiz_votes = [v for v in g.user.votes if v.poll.is_quiz]
        if quiz_votes:
            score = (sum(1 for v in quiz_votes if v.option.is_correct), len(quiz_votes))
    return voted_ids, score


def _next_unanswered(kind, voted_ids, exclude=None):
    for p in sorted(_active(kind), key=lambda p: p.id):
        if p.id not in voted_ids and p.id != exclude:
            return p
    return None


@bp.get("/")
def index():
    polls = _active()
    voted_ids, score = _my_progress()
    return render_template("index.html", polls=polls, voted_ids=voted_ids, score=score)


@bp.get("/polls")
def polls_page():
    """v1.2 page: polls only."""
    polls = _active("poll")
    voted_ids, _ = _my_progress()
    done = sum(1 for p in polls if p.id in voted_ids)
    total_votes = sum(len(p.votes) for p in polls)
    nxt = _next_unanswered("poll", voted_ids) if g.user else None
    return render_template("polls_page.html", polls=polls, voted_ids=voted_ids,
                           done=done, total_votes=total_votes, next_poll=nxt)


@bp.get("/quizzes")
def quizzes_page():
    """v1.2 page: quizzes only, with progress and score."""
    quizzes = _active("quiz")
    voted_ids, score = _my_progress()
    done = sum(1 for q in quizzes if q.id in voted_ids)
    nxt = _next_unanswered("quiz", voted_ids) if g.user else None
    return render_template("quizzes_page.html", polls=quizzes, voted_ids=voted_ids,
                           score=score, done=done, next_quiz=nxt)


@bp.get("/leaderboard")
def leaderboard():
    """v1.2 page: users ranked by correct quiz answers."""
    rows = []
    for user in User.query.all():
        answers = [v for v in user.votes if v.poll.is_quiz]
        if not answers:
            continue
        correct = sum(1 for v in answers if v.option.is_correct)
        rows.append({"username": user.username, "correct": correct, "answered": len(answers),
                     "accuracy": round(correct * 100 / len(answers), 1)})
    rows.sort(key=lambda r: (-r["correct"], -r["accuracy"], r["username"].lower()))
    total_quizzes = Poll.query.filter_by(kind="quiz", is_active=True).count()
    return render_template("leaderboard.html", rows=rows, total_quizzes=total_quizzes)


@bp.get("/me")
@login_required
def my_answers():
    """v1.2 page: the logged-in user's answer history."""
    votes = sorted(g.user.votes, key=lambda v: v.voted_at, reverse=True)
    quiz_votes = [v for v in votes if v.poll.is_quiz]
    poll_votes = [v for v in votes if not v.poll.is_quiz]
    correct = sum(1 for v in quiz_votes if v.option.is_correct)
    remaining = Poll.query.filter_by(is_active=True).count() - len(votes)
    return render_template("my_answers.html", quiz_votes=quiz_votes, poll_votes=poll_votes,
                           correct=correct, remaining=max(remaining, 0))


@bp.route("/poll/<int:poll_id>", methods=["GET", "POST"])
@login_required
def vote(poll_id):
    poll = db.session.get(Poll, poll_id) or abort(404)
    existing = Vote.query.filter_by(user_id=g.user.id, poll_id=poll.id).first()
    if existing:
        flash("You already voted on this poll.", "info")
        return redirect(url_for("polls.results", poll_id=poll.id))

    if request.method == "POST":
        option_id = request.form.get("option", type=int)
        option = db.session.get(Option, option_id) if option_id else None
        if option is None or option.poll_id != poll.id:
            flash("Please choose one of the options.", "error")
            return render_template("vote.html", poll=poll), 400
        db.session.add(Vote(user_id=g.user.id, poll_id=poll.id, option_id=option.id))
        try:
            db.session.commit()
        except IntegrityError:  # double-submit race -> unique constraint
            db.session.rollback()
            flash("You already voted on this poll.", "info")
            return redirect(url_for("polls.results", poll_id=poll.id))
        if poll.is_quiz:
            if option.is_correct:
                flash("Correct answer! \u2705", "success")
            else:
                flash("Wrong answer. The correct one is highlighted below.", "error")
        else:
            flash("Your vote was recorded.", "success")
        return redirect(url_for("polls.results", poll_id=poll.id))

    return render_template("vote.html", poll=poll)


@bp.get("/poll/<int:poll_id>/results")
def results(poll_id):
    poll = db.session.get(Poll, poll_id) or abort(404)
    rows, total = poll.results()
    my_vote = None
    if g.user:
        v = Vote.query.filter_by(user_id=g.user.id, poll_id=poll.id).first()
        my_vote = v.option_id if v else None
    next_item = None
    if g.user and my_vote:
        voted_ids, _ = _my_progress()
        next_item = _next_unanswered(poll.kind, voted_ids, exclude=poll.id)
    return render_template("results.html", poll=poll, rows=rows, total=total, my_vote=my_vote,
                           next_item=next_item)


@bp.route("/admin/polls/new", methods=["GET", "POST"])
@admin_required
def create_poll():
    if request.method == "POST":
        kind = request.form.get("kind", "poll")
        question = request.form.get("question", "").strip()
        raw = [o.strip() for o in request.form.getlist("options")]
        correct_idx = request.form.get("correct", type=int)  # index in the raw list
        options = [o for o in raw if o]
        if kind not in ("poll", "quiz"):
            flash("Type must be Poll or Quiz.", "error")
        elif not question:
            flash("Question is required.", "error")
        elif len(options) < 2:
            flash("A poll needs at least 2 options.", "error")
        elif len(set(o.lower() for o in options)) != len(options):
            flash("Options must be unique.", "error")
        elif kind == "quiz" and (correct_idx is None or not 0 <= correct_idx < len(raw)
                                 or not raw[correct_idx]):
            flash("A quiz needs a correct answer (choose a filled option).", "error")
        else:
            poll = Poll(question=question, kind=kind, created_by=g.user.id)
            poll.options = [Option(text=o, is_correct=(kind == "quiz" and i == correct_idx))
                            for i, o in enumerate(raw) if o]
            db.session.add(poll)
            db.session.commit()
            flash("Quiz created." if kind == "quiz" else "Poll created.", "success")
            return redirect(url_for("polls.index"))
        return render_template("create_poll.html", question=question, options=raw,
                               kind=kind, correct=correct_idx), 400
    return render_template("create_poll.html", question="", options=[], kind="poll", correct=None)


@bp.post("/admin/polls/<int:poll_id>/delete")
@admin_required
def delete_poll(poll_id):
    poll = db.session.get(Poll, poll_id) or abort(404)
    db.session.delete(poll)
    db.session.commit()
    flash("Poll deleted.", "success")
    return redirect(url_for("polls.index"))
