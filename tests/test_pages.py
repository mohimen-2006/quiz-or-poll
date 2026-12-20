"""v1.2 test cases (TC-P01 .. TC-P12): new pages + more seeded questions."""
from app import create_app
from app.models import Poll, SeedBatch, User, Vote, db
from app import seed_data
from tests.conftest import login


def _quizzes(app):
    with app.app_context():
        out = []
        for q in Poll.query.filter_by(kind="quiz").order_by(Poll.id).all():
            right = next(o.id for o in q.options if o.is_correct)
            wrong = next(o.id for o in q.options if not o.is_correct)
            out.append((q.id, right, wrong))
        return out


def test_TC_P01_more_questions_seeded(app):
    with app.app_context():
        assert Poll.query.filter_by(kind="poll").count() == 12
        assert Poll.query.filter_by(kind="quiz").count() == 16
        for q in Poll.query.filter_by(kind="quiz"):
            assert sum(o.is_correct for o in q.options) == 1
        assert db.session.get(SeedBatch, seed_data.V12_BATCH) is not None


def test_TC_P02_polls_page_only_polls(client):
    r = client.get("/polls")
    assert r.status_code == 200
    assert b'data-testid="poll-count">12<' in r.data
    assert b"tag-poll" in r.data and b"tag-quiz" not in r.data


def test_TC_P03_quizzes_page_only_quizzes(client):
    r = client.get("/quizzes")
    assert r.status_code == 200
    assert b'data-testid="quiz-count">16<' in r.data
    assert b"tag-quiz" in r.data and b"tag-poll" not in r.data
    assert b"Log in" in r.data and b"to answer and track your score" in r.data


def test_TC_P04_quizzes_page_progress(app, client):
    q = _quizzes(app)
    login(client)
    r = client.get("/quizzes")
    assert b"Start quiz" in r.data
    client.post(f"/poll/{q[0][0]}", data={"option": q[0][1]})
    client.post(f"/poll/{q[1][0]}", data={"option": q[1][2]})
    r = client.get("/quizzes")
    assert b'data-testid="quizzes-done">2 / 16<' in r.data
    assert b'data-testid="quiz-score">1<' in r.data
    assert b"Continue quiz" in r.data


def test_TC_P05_leaderboard_empty(client):
    r = client.get("/leaderboard")
    assert r.status_code == 200
    assert b'data-testid="empty-board"' in r.data


def test_TC_P06_leaderboard_ranking(app, client):
    q = _quizzes(app)
    with app.app_context():
        u = User(username="student2")
        u.set_password("secret123")
        db.session.add(u)
        db.session.commit()
    login(client)                                    # student1: 1 correct
    client.post(f"/poll/{q[0][0]}", data={"option": q[0][1]})
    client.get("/logout")
    login(client, "student2")                        # student2: 2 correct
    client.post(f"/poll/{q[0][0]}", data={"option": q[0][1]})
    client.post(f"/poll/{q[1][0]}", data={"option": q[1][1]})
    r = client.get("/leaderboard").data.decode()
    assert r.index("student2") < r.index("student1")
    assert "(you)" in r


def test_TC_P07_my_answers_requires_login(client):
    r = client.get("/me")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_TC_P08_my_answers_history(app, client):
    q = _quizzes(app)
    with app.app_context():
        poll = Poll.query.filter_by(kind="poll").order_by(Poll.id).first()
        pid, popt = poll.id, poll.options[0].id
    login(client)
    client.post(f"/poll/{q[0][0]}", data={"option": q[0][2]})   # wrong
    client.post(f"/poll/{pid}", data={"option": popt})
    r = client.get("/me")
    assert r.status_code == 200
    assert b"Wrong" in r.data and b"Answer:" in r.data
    assert b'data-testid="my-correct">0<' in r.data
    assert b"Which deployment method do you prefer?" in r.data


def test_TC_P09_next_button_after_answer(app, client):
    q = _quizzes(app)
    login(client)
    r = client.post(f"/poll/{q[0][0]}", data={"option": q[0][1]}, follow_redirects=True)
    assert b'data-testid="next"' in r.data and b"Next quiz" in r.data


def test_TC_P10_nav_links(client):
    r = client.get("/")
    for path in (b'href="/polls"', b'href="/quizzes"', b'href="/leaderboard"'):
        assert path in r.data
    login(client)
    assert b'href="/me"' in client.get("/").data


def test_TC_P11_seed_batch_not_reapplied(tmp_path):
    """Questions an admin deletes are NOT re-added on the next restart."""
    url = f"sqlite:///{tmp_path / 'q.db'}"
    app = create_app({"SQLALCHEMY_DATABASE_URI": url, "TESTING": True})
    with app.app_context():
        q = Poll.query.filter_by(question=seed_data.V12_QUIZZES[0][0]).one()
        db.session.delete(q)
        db.session.commit()
        before = Poll.query.count()
        db.session.remove()
    app2 = create_app({"SQLALCHEMY_DATABASE_URI": url, "TESTING": True})
    with app2.app_context():
        assert Poll.query.count() == before
        assert Poll.query.filter_by(question=seed_data.V12_QUIZZES[0][0]).first() is None


def test_TC_P12_create_form_has_six_options(client):
    login(client, "admin", "admin123")
    r = client.get("/admin/polls/new")
    assert r.data.count(b'name="options"') == 6
