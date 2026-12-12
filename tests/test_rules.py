"""Pure business rules for booking and cancelling (no database needed)."""
from datetime import datetime, timedelta

import pytest

from src.errors import AppError
from src.services.rules import (
    calculate_total,
    ensure_cancellable,
    ensure_event_bookable,
    validate_ticket_count,
)

NOW = datetime(2027, 1, 1, 12, 0, 0)  # naive UTC, matches how dates are stored


# ---- ticket count ------------------------------------------------------
@pytest.mark.parametrize("tickets", [1, 2, 10])
def test_valid_ticket_counts_pass(tickets):
    validate_ticket_count(tickets, seats_available=10)


@pytest.mark.parametrize("tickets", [0, -1, -50])
def test_ticket_count_below_one_is_rejected(tickets):
    with pytest.raises(AppError) as err:
        validate_ticket_count(tickets, seats_available=10)
    assert err.value.status_code == 400
    assert "at least 1" in err.value.detail


@pytest.mark.parametrize("tickets", [1.5, "2", None, True])
def test_non_whole_number_is_rejected(tickets):
    with pytest.raises(AppError) as err:
        validate_ticket_count(tickets, seats_available=10)
    assert err.value.status_code == 400
    assert "whole number" in err.value.detail


def test_more_tickets_than_seats_is_rejected():
    with pytest.raises(AppError) as err:
        validate_ticket_count(11, seats_available=10)
    assert err.value.status_code == 400
    assert "10" in err.value.detail


def test_sold_out_event_rejects_any_booking():
    with pytest.raises(AppError):
        validate_ticket_count(1, seats_available=0)


# ---- bookable / cancellable -------------------------------------------
def test_future_event_is_bookable():
    ensure_event_bookable({"date_time": NOW + timedelta(hours=1)}, now=NOW)


@pytest.mark.parametrize("delta", [timedelta(hours=-1), timedelta(0)])
def test_started_or_past_event_is_not_bookable(delta):
    with pytest.raises(AppError) as err:
        ensure_event_bookable({"date_time": NOW + delta}, now=NOW)
    assert err.value.status_code == 400


def test_confirmed_booking_before_start_is_cancellable():
    booking = {"status": "confirmed", "event_date_time": NOW + timedelta(days=1)}
    ensure_cancellable(booking, now=NOW)


def test_cancelled_booking_cannot_be_cancelled_again():
    booking = {"status": "cancelled", "event_date_time": NOW + timedelta(days=1)}
    with pytest.raises(AppError) as err:
        ensure_cancellable(booking, now=NOW)
    assert err.value.status_code == 409


def test_booking_cannot_be_cancelled_after_event_starts():
    booking = {"status": "confirmed", "event_date_time": NOW - timedelta(minutes=1)}
    with pytest.raises(AppError) as err:
        ensure_cancellable(booking, now=NOW)
    assert err.value.status_code == 400


# ---- price -------------------------------------------------------------
def test_total_price_is_price_times_tickets():
    assert calculate_total(25.5, 3) == 76.5


def test_total_price_is_rounded_to_cents():
    assert calculate_total(0.1, 3) == 0.3
