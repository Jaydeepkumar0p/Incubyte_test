from datetime import timedelta

from conftest import event_payload, future
from src.data.db import events
from src.services.rules import utc_now


def make_event(admin, **overrides):
    res = admin.post("/api/events", json=event_payload(**overrides))
    assert res.status_code == 201, res.text
    return res.json()["event"]


def test_events_require_login(client):
    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events/search").status_code == 401


def test_regular_user_cannot_use_admin_endpoints(admin, user):
    event = make_event(admin)
    assert user.post("/api/events", json=event_payload(code="X1")).status_code == 403
    assert user.put(f"/api/events/{event['id']}", json={"name": "Hack"}).status_code == 403
    assert user.delete(f"/api/events/{event['id']}").status_code == 403
    assert user.post(f"/api/events/{event['id']}/add-seats", json={"seats": 5}).status_code == 403


def test_admin_creates_event_with_all_fields(admin):
    event = make_event(admin, code="conc-9")
    assert event["code"] == "CONC-9"  # codes are stored upper-case
    for key in ("id", "name", "venue", "category", "date_time", "price", "seats_available"):
        assert key in event


def test_duplicate_event_code_is_rejected_on_create_and_update(admin):
    make_event(admin, code="A1")
    assert admin.post("/api/events", json=event_payload(code="a1")).status_code == 409
    other = make_event(admin, code="B2")
    res = admin.put(f"/api/events/{other['id']}", json={"code": "A1"})
    assert res.status_code == 409 and "code" in res.json()["detail"].lower()


def test_update_keeps_own_code_and_changes_fields(admin):
    event = make_event(admin, code="A1")
    res = admin.put(f"/api/events/{event['id']}", json={"code": "A1", "name": "Renamed", "price": 40})
    assert res.status_code == 200
    assert res.json()["event"]["name"] == "Renamed" and res.json()["event"]["price"] == 40


def test_invalid_event_data_is_rejected(admin):
    assert admin.post("/api/events", json=event_payload(price=-1)).status_code == 422
    assert admin.post("/api/events", json=event_payload(seats_available=-5)).status_code == 422
    assert admin.post("/api/events", json={"name": "only a name"}).status_code == 422


def test_list_shows_only_upcoming_events_soonest_first(admin, user):
    make_event(admin, code="LATE", date_time=future(10))
    make_event(admin, code="SOON", date_time=future(2))
    events.insert_one(  # a past event inserted directly
        {**event_payload(code="OLD"), "date_time": utc_now() - timedelta(days=1)}
    )
    codes = [e["code"] for e in user.get("/api/events").json()["events"]]
    assert codes == ["SOON", "LATE"]


def test_search_filters(admin, user):
    make_event(admin, code="C1", name="Rock Night", venue="City Arena", category="concert", price=50, date_time=future(5))
    make_event(admin, code="T1", name="Hamlet", venue="Old Theatre", category="theatre", price=20, date_time=future(15))

    def codes(**params):
        return [e["code"] for e in user.get("/api/events/search", params=params).json()["events"]]

    assert codes(name="rock") == ["C1"]
    assert codes(venue="theatre") == ["T1"]
    assert codes(category="Theatre") == ["T1"]
    assert codes(min_price=30) == ["C1"]
    assert codes(max_price=30) == ["T1"]
    assert codes(date_from=future(10)) == ["T1"]
    assert codes(date_to=future(10)) == ["C1"]
    assert sorted(codes()) == ["C1", "T1"]
    assert codes(name=".*") == []  # regex characters are matched literally


def test_search_rejects_inverted_ranges(user):
    assert user.get("/api/events/search", params={"min_price": 50, "max_price": 10}).status_code == 400
    assert user.get("/api/events/search", params={"date_from": future(9), "date_to": future(2)}).status_code == 400


def test_add_seats(admin):
    event = make_event(admin, seats_available=10)
    res = admin.post(f"/api/events/{event['id']}/add-seats", json={"seats": 50})
    assert res.status_code == 200 and res.json()["event"]["seats_available"] == 60
    for bad in (0, -5):
        assert admin.post(f"/api/events/{event['id']}/add-seats", json={"seats": bad}).status_code == 422


def test_delete_event_and_unknown_ids(admin):
    event = make_event(admin)
    assert admin.delete(f"/api/events/{event['id']}").status_code == 200
    assert admin.get(f"/api/events/{event['id']}").status_code == 404
    assert admin.get("/api/events/not-an-id").status_code == 404
    assert admin.delete("/api/events/64b7f0c2a1b2c3d4e5f60718").status_code == 404
