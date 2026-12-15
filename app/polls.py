from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from .auth import admin_required, login_required
from .models import Option, Poll, Vote, db

bp = Blueprint("polls", __name__)


@bp.get("/")
def index():
    polls = Poll.query.filter_by(is_active=True).order_by(Poll.created_at.desc()).all()
    voted_ids = set()
    if g.user:
        voted_ids = {v.poll_id for v in g.user.votes}
    return render_template("index.html", polls=polls, voted_ids=voted_ids)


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
    return render_template("results.html", poll=poll, rows=rows, total=total, my_vote=my_vote)


@bp.route("/admin/polls/new", methods=["GET", "POST"])
@admin_required
def create_poll():
    if request.method == "POST":
        question = request.form.get("question", "").strip()
        options = [o.strip() for o in request.form.getlist("options") if o.strip()]
        if not question:
            flash("Question is required.", "error")
        elif len(options) < 2:
            flash("A poll needs at least 2 options.", "error")
        elif len(set(o.lower() for o in options)) != len(options):
            flash("Options must be unique.", "error")
        else:
            poll = Poll(question=question, created_by=g.user.id)
            poll.options = [Option(text=o) for o in options]
            db.session.add(poll)
            db.session.commit()
            flash("Poll created.", "success")
            return redirect(url_for("polls.index"))
        return render_template("create_poll.html", question=question, options=options), 400
    return render_template("create_poll.html", question="", options=[])


@bp.post("/admin/polls/<int:poll_id>/delete")
@admin_required
def delete_poll(poll_id):
    poll = db.session.get(Poll, poll_id) or abort(404)
    db.session.delete(poll)
    db.session.commit()
    flash("Poll deleted.", "success")
    return redirect(url_for("polls.index"))
