"""User account management service."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Optional


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PASSWORD_MIN_LEN = 8


class UserNotFoundError(Exception):
    pass


class DuplicateEmailError(Exception):
    pass


class WeakPasswordError(Exception):
    pass


@dataclass
class User:
    id: int
    email: str
    _password_hash: str = field(repr=False)
    name: str = ""
    is_active: bool = True
    role: str = "user"

    def check_password(self, password: str) -> bool:
        return _hash_password(password) == self._password_hash

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "is_active": self.is_active,
            "role": self.role,
        }


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def _validate_email(email: str) -> None:
    if not EMAIL_RE.match(email):
        raise ValueError(f"Invalid email address: {email!r}")


def _validate_password(password: str) -> None:
    if len(password) < PASSWORD_MIN_LEN:
        raise WeakPasswordError(
            f"Password must be at least {PASSWORD_MIN_LEN} characters long."
        )
    if not any(c.isupper() for c in password):
        raise WeakPasswordError("Password must contain at least one uppercase letter.")
    if not any(c.isdigit() for c in password):
        raise WeakPasswordError("Password must contain at least one digit.")


class UserService:
    """In-memory user store (swap out for a real DB in production)."""

    def __init__(self) -> None:
        self._users: dict[int, User] = {}
        self._email_index: dict[str, int] = {}
        self._next_id: int = 1

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def create_user(
        self,
        email: str,
        password: str,
        name: str = "",
        role: str = "user",
    ) -> User:
        _validate_email(email)
        _validate_password(password)

        email = email.lower()
        if email in self._email_index:
            raise DuplicateEmailError(f"A user with email {email!r} already exists.")

        user = User(
            id=self._next_id,
            email=email,
            _password_hash=_hash_password(password),
            name=name,
            role=role,
        )
        self._users[user.id] = user
        self._email_index[email] = user.id
        self._next_id += 1
        return user

    def update_user(self, user_id: int, **kwargs) -> User:
        user = self.get_user(user_id)
        allowed = {"name", "role", "is_active"}
        invalid = set(kwargs) - allowed
        if invalid:
            raise ValueError(f"Cannot update field(s): {invalid}")
        for key, value in kwargs.items():
            setattr(user, key, value)
        return user

    def change_password(
        self, user_id: int, old_password: str, new_password: str
    ) -> None:
        user = self.get_user(user_id)
        if not user.check_password(old_password):
            raise ValueError("Current password is incorrect.")
        _validate_password(new_password)
        user._password_hash = _hash_password(new_password)

    def delete_user(self, user_id: int) -> None:
        user = self.get_user(user_id)
        del self._email_index[user.email]
        del self._users[user_id]

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def get_user(self, user_id: int) -> User:
        try:
            return self._users[user_id]
        except KeyError:
            raise UserNotFoundError(f"No user with id={user_id}")

    def get_by_email(self, email: str) -> Optional[User]:
        user_id = self._email_index.get(email.lower())
        if user_id is None:
            return None
        return self._users[user_id]

    def list_users(self, active_only: bool = False) -> list[User]:
        users = list(self._users.values())
        if active_only:
            users = [u for u in users if u.is_active]
        return users

    def authenticate(self, email: str, password: str) -> Optional[User]:
        user = self.get_by_email(email)
        if user is None or not user.is_active:
            return None
        if not user.check_password(password):
            return None
        return user
