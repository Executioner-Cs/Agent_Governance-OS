"""JWT authentication dependency using Keycloak JWKS.

When settings.auth_disabled is True (dev / test mode) a synthetic admin user
is returned so every route works without a running Keycloak instance.
In that mode, the X-Tenant-ID request header sets the tenant (defaults to
settings.bootstrap_admin_username so the SDK and curl examples work out of
the box with -H "X-Tenant-ID: <tenant>").

Production flow:
  Authorization: Bearer <keycloak-issued-jwt>
  → JWKS fetched from Keycloak → RS256 signature validated
  → CurrentUser extracted from claims (sub, tenant_id, realm_access.roles)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import httpx
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from governance_api.config import settings

log = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)

# Module-level JWKS cache — refreshed on first request only.
# A production service would add TTL-based invalidation.
_jwks_cache: dict | None = None


@dataclass
class CurrentUser:
    user_id: str
    tenant_id: str
    roles: list[str] = field(default_factory=list)
    raw: dict = field(default_factory=dict)

    def has_role(self, role: str) -> bool:
        return role in self.roles


async def _fetch_jwks() -> dict:
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache
    url = (
        f"{settings.keycloak_url}/realms/{settings.keycloak_realm}"
        "/protocol/openid-connect/certs"
    )
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        _jwks_cache = resp.json()
    return _jwks_cache


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
) -> CurrentUser:
    """FastAPI dependency — resolves the caller identity from a Bearer JWT."""

    if settings.auth_disabled:
        # In dev mode accept X-Tenant-ID header so curl examples and the SDK
        # work without a real Keycloak token.
        tenant_id = x_tenant_id or settings.bootstrap_admin_username
        return CurrentUser(
            user_id=settings.bootstrap_admin_username,
            tenant_id=tenant_id,
            roles=["admin"],
        )

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        # Lazy import — keeps the module loadable even when the cryptography
        # native backend is unavailable (e.g. restricted CI environments).
        from jose import JWTError  # noqa: PLC0415
        from jose import jwt as jose_jwt  # noqa: PLC0415

        jwks = await _fetch_jwks()
        payload: dict = jose_jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            audience=settings.keycloak_client_id,
            options={"verify_aud": True},
        )
    except Exception as exc:  # JWTError or ImportError
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user_id: str = payload.get("sub", "")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject claim",
        )

    # Keycloak puts a custom tenant_id claim in the token; fall back to azp.
    tenant_id: str = payload.get("tenant_id") or payload.get("azp", "")
    realm_roles: list[str] = payload.get("realm_access", {}).get("roles", [])

    return CurrentUser(user_id=user_id, tenant_id=tenant_id, roles=realm_roles, raw=payload)
