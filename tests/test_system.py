"""System test cases (TC-S01 .. TC-S12): full user flows through the app + DB."""
from app.models import Poll, Vote, db
from tests.conftest import login


def _first_poll(app):
    with app.app_context():
        p = Poll.query.order_by(Poll.id).first()
        return p.id, [o.id for o in p.options]


def test_TC_S01_health_endpoint(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.get_json()["db"] == "up"


def test_TC_S02_home_lists_seeded_polls(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Which deployment method do you prefer?" in r.data


def test_TC_S03_vote_and_see_results(app, client):
    pid, opts = _first_poll(app)
    login(client)
    r = client.post(f"/poll/{pid}", data={"option": opts[2]}, follow_redirects=True)
    assert b"Your vote was recorded." in r.data
    assert b"(your vote)" in r.data
    assert b'data-testid="total">1<' in r.data


def test_TC_S04_cannot_vote_twice(app, client):
    pid, opts = _first_poll(app)
    login(client)
    client.post(f"/poll/{pid}", data={"option": opts[0]})
    r = client.post(f"/poll/{pid}", data={"option": opts[1]}, follow_redirects=True)
    assert b"You already voted on this poll." in r.data
    with app.app_context():
        assert Vote.query.filter_by(poll_id=pid).count() == 1


def test_TC_S05_vote_without_option(app, client):
    pid, _ = _first_poll(app)
    login(client)
    r = client.post(f"/poll/{pid}", data={})
    assert r.status_code == 400 and b"Please choose one of the options." in r.data


def test_TC_S06_option_from_other_poll_rejected(app, client):
    with app.app_context():
        polls = Poll.query.order_by(Poll.id).all()
        pid, foreign_opt = polls[0].id, polls[1].options[0].id
    login(client)
    r = client.post(f"/poll/{pid}", data={"option": foreign_opt})
    assert r.status_code == 400


def test_TC_S07_results_aggregate_many_users(app, client):
    pid, opts = _first_poll(app)
    for i, opt in enumerate([opts[0], opts[0], opts[1]]):
        c = app.test_client()
        name = f"voter{i}"
        c.post("/register", data={"username": name, "password": "pass123", "confirm": "pass123"})
        login(c, name, "pass123")
        c.post(f"/poll/{pid}", data={"option": opt})
    r = client.get(f"/poll/{pid}/results")
    assert b'data-testid="total">3<' in r.data
    assert b"2 \xc2\xb7 66.7%" in r.data      # "2 · 66.7%"
    assert b"1 \xc2\xb7 33.3%" in r.data


def test_TC_S08_results_public_zero_votes(app, client):
    pid, _ = _first_poll(app)
    r = client.get(f"/poll/{pid}/results")
    assert r.status_code == 200 and b'data-testid="total">0<' in r.data


def test_TC_S09_admin_creates_poll(client):
    login(client, "admin", "admin123")
    r = client.post("/admin/polls/new",
                    data={"question": "Favourite language?", "options": ["Java", "Python", ""]},
                    follow_redirects=True)
    assert b"Poll created." in r.data and b"Favourite language?" in r.data


def test_TC_S10_poll_needs_two_options(client):
    login(client, "admin", "admin123")
    r = client.post("/admin/polls/new", data={"question": "Q?", "options": ["Only one"]})
    assert r.status_code == 400 and b"at least 2 options" in r.data


def test_TC_S11_normal_user_cannot_create_poll(client):
    login(client)
    r = client.get("/admin/polls/new", follow_redirects=True)
    assert b"Admins only." in r.data


def test_TC_S12_admin_delete_cascades_votes(app, client):
    pid, opts = _first_poll(app)
    login(client)
    client.post(f"/poll/{pid}", data={"option": opts[0]})
    client.get("/logout")
    login(client, "admin", "admin123")
    client.post(f"/admin/polls/{pid}/delete")
    with app.app_context():
        assert db.session.get(Poll, pid) is None
        assert Vote.query.filter_by(poll_id=pid).count() == 0


def test_TC_S13_unknown_poll_404(client):
    login(client)
    assert client.get("/poll/9999").status_code == 404
    assert client.get("/poll/9999/results").status_code == 404
