"""Session isolation: a session must only load for the browser that created it."""
import uuid

import pytest

app_module = pytest.importorskip("app")


@pytest.fixture()
def flask_app():
    app_module.app.config["TESTING"] = True
    return app_module.app


def _login_like(client, tab_id):
    """Store an authenticated session for this client's browser + tab (as /login would)."""
    client.get(f"/login?tab_id={tab_id}")  # first request issues the browser cookie
    with client.session_transaction(query_string=f"tab_id={tab_id}") as s:
        s.update(authenticated=True, current_user="Test Student", user_role="trainee",
                 user_info={"employee_id": "test-sec-student", "full_name": "Test Student"})


def _is_logged_in(client, tab_id=None):
    url = "/assistant/rewrite" + (f"?tab_id={tab_id}" if tab_id else "")
    # Validation runs after the login check: 400 = logged in, 401 = not logged in.
    return client.post(url, json={"text": "", "mode": "simpler"}).status_code == 400


def test_owner_keeps_session(flask_app):
    tab = f"tab_{uuid.uuid4().hex}"
    owner = flask_app.test_client()
    _login_like(owner, tab)
    assert _is_logged_in(owner, tab)


def test_known_tab_id_without_cookie_is_not_logged_in(flask_app):
    tab = f"tab_{uuid.uuid4().hex}"
    owner = flask_app.test_client()
    _login_like(owner, tab)
    attacker = flask_app.test_client()  # different browser, knows the tab id from a shared URL
    assert not _is_logged_in(attacker, tab)


def test_visitors_without_cookie_do_not_share_a_default_session(flask_app):
    first = flask_app.test_client()
    first.get("/login")
    with first.session_transaction() as s:
        s.update(authenticated=True, user_role="admin", user_info={"employee_id": "test-sec-admin"})
    assert _is_logged_in(first)
    assert not _is_logged_in(flask_app.test_client())


def test_forged_browser_cookie_is_replaced(flask_app):
    c = flask_app.test_client()
    c.set_cookie("ss_bk", "short")
    r = c.get("/login")
    issued = [h for h in r.headers.getlist("Set-Cookie") if h.startswith("ss_bk=")]
    assert issued and "HttpOnly" in issued[0]
