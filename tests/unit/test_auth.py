"""Unit tests for authentication and security."""
import pytest
from datetime import datetime, timedelta, timezone

from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


class TestPasswordHashing:
    """Tests for password hashing functions."""

    def test_password_hash_is_different_from_plain(self) -> None:
        """Test that hashed password is different from plain text."""
        password = "test_password_123"
        hashed = get_password_hash(password)
        assert hashed != password

    def test_password_verification_success(self) -> None:
        """Test that correct password verifies successfully."""
        password = "secure_password_456"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed)

    def test_password_verification_failure(self) -> None:
        """Test that wrong password fails verification."""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = get_password_hash(password)
        assert not verify_password(wrong_password, hashed)

    def test_same_password_different_hashes(self) -> None:
        """Test that same password produces different hashes (salt)."""
        password = "test_password"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)
        assert hash1 != hash2

    def test_both_hashes_verify_correctly(self) -> None:
        """Test that both hashes verify the same password."""
        password = "test_password"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)


class TestJWTTokens:
    """Tests for JWT token creation and validation."""

    def test_access_token_creation(self) -> None:
        """Test that access token is created successfully."""
        user_id = 123
        token = create_access_token(user_id)
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_refresh_token_creation(self) -> None:
        """Test that refresh token is created successfully."""
        user_id = 456
        token = create_refresh_token(user_id)
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_access_token_decode(self) -> None:
        """Test that access token decodes correctly."""
        user_id = 789
        token = create_access_token(user_id)
        payload = decode_token(token)
        
        assert payload is not None
        assert payload["sub"] == str(user_id)
        assert payload["type"] == "access"

    def test_refresh_token_decode(self) -> None:
        """Test that refresh token decodes correctly."""
        user_id = 101
        token = create_refresh_token(user_id)
        payload = decode_token(token)
        
        assert payload is not None
        assert payload["sub"] == str(user_id)
        assert payload["type"] == "refresh"

    def test_invalid_token_returns_none(self) -> None:
        """Test that invalid token returns None."""
        invalid_token = "invalid.token.here"
        payload = decode_token(invalid_token)
        assert payload is None

    def test_tokens_have_different_types(self) -> None:
        """Test that access and refresh tokens have different types."""
        user_id = 111
        access_token = create_access_token(user_id)
        refresh_token = create_refresh_token(user_id)
        
        access_payload = decode_token(access_token)
        refresh_payload = decode_token(refresh_token)
        
        assert access_payload["type"] == "access"
        assert refresh_payload["type"] == "refresh"

    def test_token_contains_expiration(self) -> None:
        """Test that token contains expiration time."""
        user_id = 222
        token = create_access_token(user_id)
        payload = decode_token(token)
        
        assert payload is not None
        assert "exp" in payload

    def test_token_expiration_is_in_future(self) -> None:
        """Test that token expiration is in the future."""
        user_id = 333
        token = create_access_token(user_id)
        payload = decode_token(token)
        
        assert payload is not None
        exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)
        assert exp > now


class TestPasswordValidation:
    """Tests for password validation edge cases."""

    def test_empty_password_can_be_hashed(self) -> None:
        """Test that empty password can be hashed (validation is elsewhere)."""
        password = ""
        hashed = get_password_hash(password)
        assert hashed != password
        assert verify_password(password, hashed)

    def test_long_password_can_be_hashed(self) -> None:
        """Test that long password can be hashed."""
        password = "a" * 100
        hashed = get_password_hash(password)
        assert verify_password(password, hashed)

    def test_special_characters_in_password(self) -> None:
        """Test that password with special characters works."""
        password = "P@ssw0rd!#$%^&*()"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed)

    def test_unicode_password(self) -> None:
        """Test that unicode password works."""
        password = "пароль密码كلمةالسر"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed)
