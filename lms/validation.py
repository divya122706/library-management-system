"""Input validation. Raises ValidationError with a message that is safe to show to the user."""
import re
from datetime import date, datetime
from typing import Optional

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[0-9\s().-]{7,20}$")


class ValidationError(Exception):
    pass


def _text(value: str, label: str, max_len: int, required: bool = True) -> Optional[str]:
    value = (value or "").strip()
    if not value:
        if required:
            raise ValidationError(f"{label} is required.")
        return None
    if len(value) > max_len:
        raise ValidationError(f"{label} must be at most {max_len} characters.")
    return value


def parse_int(value: str, label: str, minimum: int = 0, maximum: int = 100_000) -> int:
    try:
        number = int(str(value).strip())
    except ValueError:
        raise ValidationError(f"{label} must be a whole number.") from None
    if not minimum <= number <= maximum:
        raise ValidationError(f"{label} must be between {minimum} and {maximum}.")
    return number


def parse_date(value: str, label: str) -> Optional[date]:
    """Empty string -> None (no filter). Otherwise expects YYYY-MM-DD."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(f"{label} must be a date in YYYY-MM-DD format.") from None


def validate_book(values: dict) -> dict:
    return {
        "title": _text(values.get("title"), "Title", 200),
        "author": _text(values.get("author"), "Author", 150),
        "category": _text(values.get("category"), "Category", 80),
        "quantity": parse_int(values.get("quantity"), "Quantity", 0, 100_000),
    }


def validate_user(values: dict) -> dict:
    name = _text(values.get("name"), "Name", 100)
    email = _text(values.get("email"), "Email", 120, required=False)
    phone = _text(values.get("phone"), "Phone", 30, required=False)
    if email is None and phone is None:
        raise ValidationError("Provide at least an email address or a phone number.")
    if email and not EMAIL_RE.match(email):
        raise ValidationError("Email address looks invalid (expected name@example.com).")
    if phone and not PHONE_RE.match(phone):
        raise ValidationError("Phone must be 7-20 characters: digits, spaces, + ( ) . -")
    return {"name": name, "email": email.lower() if email else None, "phone": phone,
            "is_active": bool(values.get("is_active", True))}
