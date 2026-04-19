"""Tests for the JWT auth dependency."""

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from governance_api.config import settings
from governance_api.core.auth import CurrentUser, get_current_user


@pytest.mark.asyncio
async def test_auth_disabled_returns_dev_user(monkeypatch):
    monkeypatch.setattr(settings, "auth_disabled", True)
    user = await get_current_user(credentials=None)
    assert isinstance(user, CurrentUser)
    assert user.user_id == settings.bootstrap_admin_username
    assert "admin" in user.roles


@pytest.mark.asyncio
async def test_missing_token_raises_401(monkeypatch):
    monkeypatch.setattr(settings, "auth_disabled", False)
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials=None)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_invalid_token_raises_401(monkeypatch):
    monkeypatch.setattr(settings, "auth_disabled", False)
    bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="not.a.valid.token")
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials=bad_creds)
    assert exc_info.value.status_code == 401
    assert "Invalid token" in exc_info.value.detail


def test_current_user_has_role():
    user = CurrentUser(user_id="u1", tenant_id="t1", roles=["admin", "viewer"])
    assert user.has_role("admin")
    assert user.has_role("viewer")
    assert not user.has_role("security")
