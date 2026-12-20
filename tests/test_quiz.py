"""Quiz mode test cases (TC-Q01 .. TC-Q11) - added in v1.1, counts updated in v1.2."""
import sqlite3

from app import create_app, seed_data
from app.models import Option, Poll, db
from tests.conftest import login


def _quiz(app):
    with app.app_context():
        q = Poll.query.filter_by(kind="quiz").order_by(Poll.id).first()
        right = next(o.id for o in q.options if o.is_correct)
        wrong = next(o.id for o in q.options if not o.is_correct)
        return q.id, right, wrong


def test_TC_Q01_sample_quizzes_seeded(app, client):
    with app.app_context():
        quizzes = Poll.query.filter_by(kind="quiz").all()
        assert len(quizzes) == 16   # 2 (v1.1) + 14 (v1.2)
        assert all(sum(o.is_correct for o in q.options) == 1 for q in quizzes)
    r = client.get("/")
    assert b"tag-quiz" in r.data and b"tag-poll" in r.data


def test_TC_Q02_correct_answer_feedback(app, client):
    qid, right, _ = _quiz(app)
    login(client)
    r = client.post(f"/poll/{qid}", data={"option": right}, follow_redirects=True)
    assert b"Correct answer!" in r.data
    assert b"correct answer</em>" in r.data


def test_TC_Q03_wrong_answer_feedback(app, client):
    qid, _, wrong = _quiz(app)
    login(client)
    r = client.post(f"/poll/{qid}", data={"option": wrong}, follow_redirects=True)
    assert b"Wrong answer." in r.data
    assert b"(your answer)" in r.data and b" wrong" in r.data


def test_TC_Q04_answer_hidden_before_answering(app, client):
    qid, _, _ = _quiz(app)
    login(client)
    r = client.get(f"/poll/{qid}/results")
    assert b"correct answer</em>" not in r.data
    assert b"Answer the quiz to see the correct answer." in r.data


def test_TC_Q05_score_on_home_page(app, client):
    with app.app_context():
        quizzes = Poll.query.filter_by(kind="quiz").order_by(Poll.id).all()
        q1, q2 = quizzes[:2]
        a1 = next(o.id for o in q1.options if o.is_correct)
        a2 = next(o.id for o in q2.options if not o.is_correct)
    login(client)
    client.post(f"/poll/{q1.id}", data={"option": a1})
    client.post(f"/poll/{q2.id}", data={"option": a2})
    r = client.get("/")
    assert b"Quiz score: <strong>1 / 2</strong>" in r.data


def test_TC_Q06_correct_rate_aggregated(app, client):
    qid, right, wrong = _quiz(app)
    for i, opt in enumerate([right, right, wrong, right]):
        c = app.test_client()
        c.post("/register", data={"username": f"quser{i}", "password": "pass123", "confirm": "pass123"})
        login(c, f"quser{i}", "pass123")
        c.post(f"/poll/{qid}", data={"option": opt})
    r = client.get(f"/poll/{qid}/results")
    assert b'data-testid="total">4<' in r.data
    assert b'data-testid="correct-rate">75.0%<' in r.data


def test_TC_Q07_admin_creates_quiz(app, client):
    login(client, "admin", "admin123")
    r = client.post("/admin/polls/new", data={
        "kind": "quiz", "question": "2 + 2 = ?",
        "options": ["3", "4", "", "5", ""], "correct": "1"}, follow_redirects=True)
    assert b"Quiz created." in r.data
    with app.app_context():
        q = Poll.query.filter_by(question="2 + 2 = ?").one()
        assert q.kind == "quiz" and q.correct_option.text == "4"


def test_TC_Q08_quiz_requires_correct_answer(client):
    login(client, "admin", "admin123")
    r = client.post("/admin/polls/new", data={
        "kind": "quiz", "question": "No key?", "options": ["a", "b"]})
    assert r.status_code == 400 and b"needs a correct answer" in r.data


def test_TC_Q09_correct_must_be_filled_option(client):
    login(client, "admin", "admin123")
    r = client.post("/admin/polls/new", data={
        "kind": "quiz", "question": "Empty key?", "options": ["a", "b", ""], "correct": "2"})
    assert r.status_code == 400


def test_TC_Q10_poll_ignores_correct_field(app, client):
    login(client, "admin", "admin123")
    client.post("/admin/polls/new", data={
        "kind": "poll", "question": "Tea or coffee?", "options": ["Tea", "Coffee"], "correct": "0"})
    with app.app_context():
        p = Poll.query.filter_by(question="Tea or coffee?").one()
        assert p.kind == "poll" and p.correct_option is None


def test_TC_Q11_upgrade_v10_database(tmp_path):
    """A database created by v1.0 (no kind / is_correct columns) is migrated on start."""
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY, username VARCHAR(50) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL, is_admin BOOLEAN NOT NULL, created_at DATETIME NOT NULL);
        CREATE TABLE polls (id INTEGER PRIMARY KEY, question VARCHAR(255) NOT NULL, created_by INTEGER,
            is_active BOOLEAN NOT NULL, created_at DATETIME NOT NULL);
        CREATE TABLE options (id INTEGER PRIMARY KEY, poll_id INTEGER NOT NULL, text VARCHAR(150) NOT NULL);
        CREATE TABLE votes (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, poll_id INTEGER NOT NULL,
            option_id INTEGER NOT NULL, voted_at DATETIME NOT NULL, UNIQUE(user_id, poll_id));
        INSERT INTO polls VALUES (1, 'Old poll from v1.0', NULL, 1, '2026-12-01 10:00:00');
        INSERT INTO options VALUES (1, 1, 'Yes'), (2, 1, 'No');
    """)
    con.commit()
    con.close()

    app = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}", "TESTING": True})
    with app.app_context():
        old = db.session.get(Poll, 1)
        assert old.question == "Old poll from v1.0" and old.kind == "poll"
        assert all(o.is_correct is False for o in old.options)
        assert Poll.query.filter_by(kind="quiz").count() == 16  # 2 + 14 quizzes seeded
        assert Poll.query.filter_by(kind="poll").count() == 11  # old poll + 10 (v1.2)
        v12 = sum(len(o) for _, o in seed_data.V12_POLLS) + sum(len(o) for _, o, _ in seed_data.V12_QUIZZES)
        assert Option.query.count() == 2 + 8 + v12
