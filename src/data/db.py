"""MongoDB connection and collections."""
from pymongo import ASCENDING, DESCENDING, MongoClient

from src import config


def _make_client():
    # Tests use an in-memory fake instead of a real server: MONGODB_URI=mongomock://
    if config.MONGODB_URI.startswith("mongomock://"):
        import mongomock

        return mongomock.MongoClient()
    return MongoClient(config.MONGODB_URI, serverSelectionTimeoutMS=5000)


client = _make_client()
db = client[config.MONGODB_DB]

users = db["users"]
events = db["events"]
bookings = db["bookings"]


def ensure_indexes() -> None:
    """Idempotent. The unique indexes enforce the rules even under concurrent requests."""
    users.create_index([("email", ASCENDING)], unique=True)
    events.create_index([("code", ASCENDING)], unique=True)
    events.create_index([("date_time", ASCENDING)])
    bookings.create_index([("user_id", ASCENDING), ("booked_at", DESCENDING)])
