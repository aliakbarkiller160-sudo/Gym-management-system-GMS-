def test_api_requires_login(client):
    response = client.get("/api/v1/members")
    assert response.status_code == 401
    assert response.json() == {"detail": "Not logged in."}


def test_bad_login(client):
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "nope"})
    assert response.status_code == 401


def test_members_list_and_search(api):
    body = api.get("/api/v1/members", params={"q": "ali"}).json()
    assert body["total"] == 1 and body["items"][0]["id"] == "M-1"
    page = api.get("/api/v1/members", params={"page_size": 2, "page": 2}).json()
    assert page["total"] == 5 and len(page["items"]) == 2


def test_member_crud_flow(api):
    created = api.post("/api/v1/members", json={"name": "Api User", "phone": "0311-1110000", "plan_id": "P-1"})
    assert created.status_code == 201
    member_id = created.json()["id"]
    assert created.json()["expiry_date"] == "2027-02-15"

    updated = api.put(f"/api/v1/members/{member_id}", json={"name": "Api User 2", "phone": "0311-1110000",
                                                             "trainer_id": "T-2"})
    assert updated.json()["trainer_id"] == "T-2"

    renewed = api.post(f"/api/v1/members/{member_id}/renew", json={"plan_id": "P-2"})
    assert renewed.json()["expiry_date"] == "2027-05-15"

    removed = api.delete(f"/api/v1/members/{member_id}")
    assert removed.json()["status"] == "inactive"


def test_validation_and_conflict_errors(api):
    assert api.post("/api/v1/members", json={"name": "X", "phone": "bad", "plan_id": "P-1"}).status_code == 422
    assert api.post("/api/v1/members", json={"name": "X", "phone": "0300-1234567", "plan_id": "P-1"}).status_code == 409
    assert api.get("/api/v1/members/M-999").status_code == 404
    assert api.post("/api/v1/plans", json={"name": "Free", "duration_months": 1, "fee": 0}).status_code == 422
    assert api.delete("/api/v1/plans/P-1").status_code == 409


def test_payments_and_attendance(api):
    pending = api.get("/api/v1/payments", params={"status": "pending"}).json()
    assert pending["total"] == 1
    paid = api.post(f"/api/v1/payments/{pending['items'][0]['id']}/mark-paid").json()
    assert paid["status"] == "paid"

    visit = api.post("/api/v1/attendance/check-in", json={"member_id": "M-1"})
    assert visit.status_code == 201 and visit.json()["check_in"] == "09:00"
    assert api.post("/api/v1/attendance/check-in", json={"member_id": "M-4"}).status_code == 409
    closed = api.post(f"/api/v1/attendance/{visit.json()['id']}/check-out").json()
    assert closed["check_out"] == "09:00"
    today = api.get("/api/v1/attendance", params={"date": "2027-01-15"}).json()
    assert today["total"] == 1


def test_dashboard_stats(api):
    stats = api.get("/api/v1/dashboard/stats").json()
    assert stats["active_members"] == 4
    assert isinstance(stats["expiring"], list)
