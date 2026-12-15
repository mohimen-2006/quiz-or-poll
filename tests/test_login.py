"""Login / authentication test cases (TC-L01 .. TC-L12). See docs/TEST_CASES.md."""
from tests.conftest import login


def test_TC_L01_login_page_loads(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert b"Log in" in r.data


def test_TC_L02_valid_login(client):
    r = login(client)
    assert r.status_code == 200
    assert b"Welcome, student1!" in r.data
    assert b"Log out" in r.data


def test_TC_L03_wrong_password(client):
    r = login(client, password="wrongpass")
    assert r.status_code == 401
    assert b"Invalid username or password." in r.data


def test_TC_L04_unknown_user(client):
    r = login(client, username="ghost", password="whatever1")
    assert r.status_code == 401
    assert b"Invalid username or password." in r.data


def test_TC_L05_empty_fields(client):
    r = login(client, username="", password="")
    assert r.status_code == 400
    assert b"Username and password are required." in r.data


def test_TC_L06_username_case_sensitive(client):
    r = login(client, username="STUDENT1")
    assert r.status_code == 401


def test_TC_L07_sql_injection_rejected(client):
    r = login(client, username="' OR '1'='1", password="' OR '1'='1")
    assert r.status_code == 401
    assert b"Log out" not in r.data


def test_TC_L08_logout_clears_session(client):
    login(client)
    r = client.get("/logout", follow_redirects=True)
    assert b"You have been logged out." in r.data
    r = client.get("/poll/1")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_TC_L09_protected_page_redirects(client):
    r = client.get("/poll/1")
    assert r.status_code == 302
    assert "/login?next=/poll/1" in r.headers["Location"]


def test_TC_L10_redirect_to_next_after_login(client):
    r = client.post("/login?next=/poll/1",
                    data={"username": "student1", "password": "secret123"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/poll/1")


def test_TC_L11_open_redirect_blocked(client):
    r = client.post("/login?next=//evil.com",
                    data={"username": "student1", "password": "secret123"})
    assert r.headers["Location"] == "/"


def test_TC_L12_password_stored_hashed(app):
    from app.models import User
    with app.app_context():
        u = User.query.filter_by(username="student1").first()
        assert u.password_hash != "secret123"
        assert u.check_password("secret123")


# ---- Registration ----
def test_TC_R01_register_success(client):
    r = client.post("/register", data={"username": "newuser", "password": "abc123",
                                       "confirm": "abc123"}, follow_redirects=True)
    assert b"Account created" in r.data
    assert b"Welcome, newuser!" in login(client, "newuser", "abc123").data


def test_TC_R02_register_duplicate(client):
    r = client.post("/register", data={"username": "student1", "password": "abc123",
                                       "confirm": "abc123"})
    assert r.status_code == 400 and b"Username already taken." in r.data


def test_TC_R03_register_short_password(client):
    r = client.post("/register", data={"username": "abc", "password": "123",
                                       "confirm": "123"})
    assert r.status_code == 400 and b"at least 6 characters" in r.data


def test_TC_R04_register_mismatch(client):
    r = client.post("/register", data={"username": "abcd", "password": "abc123",
                                       "confirm": "abc124"})
    assert r.status_code == 400 and b"Passwords do not match." in r.data
