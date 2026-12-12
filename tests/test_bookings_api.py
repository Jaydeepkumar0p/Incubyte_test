from datetime import timedelta

import pytest

from conftest import event_payload, register_and_login
from src.data.db import bookings, events
from src.services.rules import utc_now


def make_event(admin, **overrides):
    res = admin.post("/api/events", json=event_payload(**overrides))
    assert res.status_code == 201, res.text
    return res.json()["event"]


def seats(client, event_id):
    return client.get(f"/api/events/{event_id}").json()["event"]["seats_available"]


def test_booking_reduces_seats_and_stores_full_record(admin, user):
    event = make_event(admin, price=25.5, seats_available=10)
    res = user.post(f"/api/events/{event['id']}/book", json={"tickets": 3})
    assert res.status_code == 201
    booking = res.json()["booking"]
    assert booking["tickets"] == 3
    assert booking["total_price"] == 76.5
    assert booking["status"] == "confirmed"
    assert booking["event_id"] == event["id"] and booking["booked_at"] and booking["user_id"]
    assert seats(user, event["id"]) == 7


@pytest.mark.parametrize("bad", [0, -1, 2.5, "2", True, None])
def test_invalid_ticket_counts_are_rejected_and_seats_unchanged(admin, user, bad):
    event = make_event(admin, seats_available=10)
    res = user.post(f"/api/events/{event['id']}/book", json={"tickets": bad})
    assert res.status_code in (400, 422)
    assert seats(user, event["id"]) == 10
    assert bookings.count_documents({}) == 0


def test_cannot_book_more_than_available(admin, user):
    event = make_event(admin, seats_available=2)
    res = user.post(f"/api/events/{event['id']}/book", json={"tickets": 3})
    assert res.status_code == 400 and "2" in res.json()["detail"]
    assert seats(user, event["id"]) == 2


def test_can_book_exactly_all_seats_then_sold_out(admin, user):
    event = make_event(admin, seats_available=2)
    assert user.post(f"/api/events/{event['id']}/book", json={"tickets": 2}).status_code == 201
    assert user.get(f"/api/events/{event['id']}").json()["event"]["sold_out"] is True
    assert user.post(f"/api/events/{event['id']}/book", json={"tickets": 1}).status_code == 400


def test_past_event_cannot_be_booked(user):
    doc = {**event_payload(code="OLD"), "date_time": utc_now() - timedelta(hours=1)}
    event_id = str(events.insert_one(doc).inserted_id)
    res = user.post(f"/api/events/{event_id}/book", json={"tickets": 1})
    assert res.status_code == 400 and "started" in res.json()["detail"]
    assert events.find_one({"code": "OLD"})["seats_available"] == 10


def test_book_unknown_event_is_404(user):
    assert user.post("/api/events/64b7f0c2a1b2c3d4e5f60718/book", json={"tickets": 1}).status_code == 404


def test_my_bookings_lists_only_own_bookings(admin, user, new_client):
    event = make_event(admin)
    other = new_client()
    register_and_login(other, email="other@example.com")
    user.post(f"/api/events/{event['id']}/book", json={"tickets": 1})
    other.post(f"/api/events/{event['id']}/book", json={"tickets": 2})

    mine = user.get("/api/bookings/me").json()
    assert mine["count"] == 1 and mine["bookings"][0]["tickets"] == 1
    assert mine["bookings"][0]["can_cancel"] is True


def test_cancel_returns_seats_and_marks_cancelled(admin, user):
    event = make_event(admin, seats_available=10)
    booking = user.post(f"/api/events/{event['id']}/book", json={"tickets": 4}).json()["booking"]
    assert seats(user, event["id"]) == 6

    res = user.post(f"/api/bookings/{booking['id']}/cancel")
    assert res.status_code == 200
    assert res.json()["booking"]["status"] == "cancelled"
    assert res.json()["booking"]["can_cancel"] is False
    assert seats(user, event["id"]) == 10


def test_booking_cannot_be_cancelled_twice(admin, user):
    event = make_event(admin, seats_available=10)
    booking = user.post(f"/api/events/{event['id']}/book", json={"tickets": 4}).json()["booking"]
    assert user.post(f"/api/bookings/{booking['id']}/cancel").status_code == 200
    assert user.post(f"/api/bookings/{booking['id']}/cancel").status_code == 409
    assert seats(user, event["id"]) == 10  # seats were not returned twice


def test_only_the_owner_can_cancel(admin, user, new_client):
    event = make_event(admin, seats_available=10)
    booking = user.post(f"/api/events/{event['id']}/book", json={"tickets": 1}).json()["booking"]
    intruder = new_client()
    register_and_login(intruder, email="intruder@example.com")
    assert intruder.post(f"/api/bookings/{booking['id']}/cancel").status_code == 403
    assert admin.post(f"/api/bookings/{booking['id']}/cancel").status_code == 403
    assert seats(user, event["id"]) == 9


def test_cannot_cancel_after_event_started(admin, user):
    event = make_event(admin)
    booking = user.post(f"/api/events/{event['id']}/book", json={"tickets": 1}).json()["booking"]
    # Move the event into the past, as if time had passed.
    events.update_one({"code": "CONC-001"}, {"$set": {"date_time": utc_now() - timedelta(minutes=5)}})
    bookings.update_one({}, {"$set": {"event_date_time": utc_now() - timedelta(minutes=5)}})
    res = user.post(f"/api/bookings/{booking['id']}/cancel")
    assert res.status_code == 400
    assert user.get("/api/bookings/me").json()["bookings"][0]["can_cancel"] is False


def test_booking_keeps_price_at_time_of_booking(admin, user):
    event = make_event(admin, price=10)
    booking = user.post(f"/api/events/{event['id']}/book", json={"tickets": 2}).json()["booking"]
    admin.put(f"/api/events/{event['id']}", json={"price": 99})
    stored = user.get("/api/bookings/me").json()["bookings"][0]
    assert stored["id"] == booking["id"] and stored["total_price"] == 20 and stored["price_per_ticket"] == 10


def test_bookings_require_login(client):
    assert client.get("/api/bookings/me").status_code == 401
    assert client.post("/api/bookings/64b7f0c2a1b2c3d4e5f60718/cancel").status_code == 401
    assert client.post("/api/events/64b7f0c2a1b2c3d4e5f60718/book", json={"tickets": 1}).status_code == 401
