"""Tests for src/user_service.py — intentionally partial coverage."""

import pytest
from src.user_service import (
    DuplicateEmailError,
    UserNotFoundError,
    UserService,
    WeakPasswordError,
)

VALID_EMAIL = "alice@example.com"
VALID_PASSWORD = "Secure123"


@pytest.fixture
def service():
    return UserService()


@pytest.fixture
def populated_service(service):
    service.create_user(VALID_EMAIL, VALID_PASSWORD, name="Alice")
    return service


class TestCreateUser:
    def test_creates_user_successfully(self, service):
        user = service.create_user(VALID_EMAIL, VALID_PASSWORD)
        assert user.email == VALID_EMAIL
        assert user.id == 1
        assert user.is_active is True

    def test_duplicate_email_raises(self, populated_service):
        with pytest.raises(DuplicateEmailError):
            populated_service.create_user(VALID_EMAIL, VALID_PASSWORD)

    def test_invalid_email_raises(self, service):
        with pytest.raises(ValueError):
            service.create_user("not-an-email", VALID_PASSWORD)

    def test_weak_password_too_short(self, service):
        with pytest.raises(WeakPasswordError):
            service.create_user(VALID_EMAIL, "Ab1")

    # NOTE: missing tests for:
    #   - password missing uppercase letter
    #   - password missing digit
    #   - email normalised to lowercase
    #   - custom name / role stored correctly


class TestGetUser:
    def test_get_existing_user(self, populated_service):
        user = populated_service.get_user(1)
        assert user.email == VALID_EMAIL

    def test_get_nonexistent_user_raises(self, service):
        with pytest.raises(UserNotFoundError):
            service.get_user(999)


class TestAuthenticate:
    def test_correct_credentials(self, populated_service):
        user = populated_service.authenticate(VALID_EMAIL, VALID_PASSWORD)
        assert user is not None
        assert user.email == VALID_EMAIL

    def test_wrong_password(self, populated_service):
        user = populated_service.authenticate(VALID_EMAIL, "WrongPass1")
        assert user is None

    # NOTE: missing tests for:
    #   - inactive user returns None
    #   - unknown email returns None


class TestListUsers:
    def test_list_all(self, service):
        service.create_user("a@example.com", VALID_PASSWORD)
        service.create_user("b@example.com", VALID_PASSWORD)
        assert len(service.list_users()) == 2

    # NOTE: missing tests for active_only=True filter
