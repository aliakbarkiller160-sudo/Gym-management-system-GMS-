import pytest

from tests.conftest import csrf_from


def test_pages_redirect_to_login(client):
    response = client.get("/members", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login?next=/members"


def test_wrong_password_shows_error(client):
    token = csrf_from(client.get("/login").text)
    response = client.post("/login", data={"username": "admin", "password": "x", "csrf_token": token})
    assert response.status_code == 401
    assert "Invalid username or password." in response.text


def test_login_rejects_open_redirect(client):
    token = csrf_from(client.get("/login").text)
    response = client.post("/login", data={"username": "admin", "password": "admin123", "csrf_token": token,
                                           "next": "//evil.example"}, follow_redirects=False)
    assert response.headers["location"] == "/"


@pytest.mark.parametrize("path", ["/", "/members", "/members/new", "/members/M-1", "/members/M-1/edit",
                                  "/plans", "/trainers", "/payments", "/attendance", "/attendance?day=2027-01-01",
                                  "/account", "/payments?status=pending"])
def test_pages_render(web, path):
    response = web.get(path)
    assert response.status_code == 200, response.text[:500]
    assert "Gym Manager" in response.text


def test_unknown_member_page_is_404(web):
    response = web.get("/members/M-404")
    assert response.status_code == 404
    assert "Member M-404 not found." in response.text


def test_post_without_csrf_is_rejected(web):
    response = web.post("/plans", data={"name": "Sneaky", "duration_months": "1", "fee": "10"})
    assert response.status_code == 400
    assert all(p.plan_name != "Sneaky" for p in web.app.state.service.list_plans())


def test_register_member_via_form(web):
    response = web.post("/members/new", data={"csrf_token": web.csrf, "name": "Form User", "phone": "0311-2220000",
                                              "plan_id": "P-3", "trainer_id": "", "paid": "1", "method": "card"},
                        follow_redirects=False)
    assert response.status_code == 303
    detail = web.get(response.headers["location"])
    assert "Form User registered as M-6." in detail.text
    assert "Rs. 30,000" in detail.text


def test_register_member_error_keeps_values(web):
    response = web.post("/members/new", data={"csrf_token": web.csrf, "name": "Dup", "phone": "0300-1234567",
                                              "plan_id": "P-1"})
    assert response.status_code == 422
    assert "already used by Ali Akbar" in response.text
    assert 'value="Dup"' in response.text


def test_check_in_flash_messages(web):
    ok = web.post("/attendance/check-in", data={"csrf_token": web.csrf, "member_id": "M-1"})
    assert "Ali Akbar checked in at 09:00." in ok.text
    blocked = web.post("/attendance/check-in", data={"csrf_token": web.csrf, "member_id": "M-4"})
    assert "membership is expired" in blocked.text


def test_search_escapes_html(web):
    response = web.get("/members", params={"q": "<script>alert(1)</script>"})
    assert "<script>alert(1)</script>" not in response.text
    assert "&lt;script&gt;" in response.text


def test_logout(web):
    web.post("/logout", data={"csrf_token": web.csrf})
    assert web.get("/", follow_redirects=False).status_code == 303
