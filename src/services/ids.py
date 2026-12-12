"""ObjectId parsing shared by services."""
from bson import ObjectId

from src.errors import AppError


def to_object_id(value, label: str = "Item") -> ObjectId:
    """Parse a path id. A malformed id is reported as not found."""
    if not isinstance(value, str) or not ObjectId.is_valid(value):
        raise AppError(404, f"{label} not found")
    return ObjectId(value)
