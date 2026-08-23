import logging
import os
import time
from typing import Iterable

from fastapi import Depends, Request, HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from database import get_db

# Rate Limiter setup
limiter = Limiter(key_func=get_remote_address)

logger = logging.getLogger(__name__)

# Auth setup
security = HTTPBearer(auto_error=False)
MAX_SESSION_AGE_SECONDS = int(os.getenv("MAX_SESSION_AGE_SECONDS", str(12 * 60 * 60)))
PRIVILEGED_ROLES = frozenset({"workspace_admin", "tenant_admin", "security_admin", "support"})

# Optional: initialize firebase admin once. We try/except in case credentials are not yet set
import firebase_admin
from firebase_admin import credentials, auth

try:
    if not firebase_admin._apps:
        # If GOOGLE_APPLICATION_CREDENTIALS is set, firebase_admin will use it.
        # Otherwise, you can pass a path to a service account JSON here.
        firebase_admin.initialize_app()
except Exception as e:
    logger.warning("Firebase Admin SDK not initialized: %s", e)


def _roles_from_claims(decoded_token: dict) -> frozenset[str]:
    """Normalize Firebase custom role claims into a stable set."""
    roles = decoded_token.get("roles", decoded_token.get("role", "viewer"))
    if isinstance(roles, str):
        roles = [roles]
    if not isinstance(roles, Iterable):
        roles = []
    normalized = {str(role).strip().lower() for role in roles if str(role).strip()}
    return frozenset(normalized or {"viewer"})


def _has_mfa(decoded_token: dict) -> bool:
    firebase_claims = decoded_token.get("firebase", {})
    return bool(
        decoded_token.get("mfa")
        or decoded_token.get("mfa_verified")
        or firebase_claims.get("sign_in_second_factor")
        or firebase_claims.get("sign_in_second_factor_type")
    )


def _validate_session(decoded_token: dict) -> None:
    """Enforce a bounded Firebase session lifetime in addition to token expiry."""
    now = int(time.time())
    issued_at = decoded_token.get("iat")
    auth_time = decoded_token.get("auth_time", issued_at)

    if not issued_at or not auth_time:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication session")
    if issued_at > now + 60 or auth_time > now + 60:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication session")
    if now - int(auth_time) > MAX_SESSION_AGE_SECONDS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication session expired")


def _principal(decoded_token: dict) -> dict:
    uid = decoded_token.get("uid")
    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication subject")
    roles = _roles_from_claims(decoded_token)
    return {
        **decoded_token,
        "uid": str(uid),
        "roles": roles,
        "mfa_verified": _has_mfa(decoded_token),
        "session_id": decoded_token.get("sid") or decoded_token.get("session_id"),
    }


def verify_user_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials.strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is missing",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        decoded_token = auth.verify_id_token(token, check_revoked=True)
        _validate_session(decoded_token)
        return _principal(decoded_token)
    except HTTPException:
        raise
    except Exception:
        # Local bypass is opt-in and cannot be enabled by ENVIRONMENT alone.
        if os.getenv("ENABLE_DEV_AUTH", "false").lower() == "true" and os.getenv("ENVIRONMENT") == "dev" and token == os.getenv("DEV_AUTH_TOKEN", "dev-secret-key"):
            return {
                "uid": "dev-user-123",
                "email": "dev@example.com",
                "roles": frozenset({"viewer", "contributor"}),
                "mfa_verified": False,
                "session_id": "dev-session",
            }

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_current_identity(
    request: Request,
    user: dict = Depends(verify_user_token),
    db=Depends(get_db),
) -> dict:
    """Persist and return the trusted user/tenant identity for a request."""
    from database import ensure_user_tenant

    try:
        ensure_user_tenant(db, user)
        db.commit()
        request.state.identity = user
        return user
    except Exception:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Identity service unavailable")


def require_roles(*allowed_roles: str, require_mfa: bool = False):
    """Create a dependency enforcing explicit server-side RBAC and optional MFA."""
    allowed = frozenset(role.strip().lower() for role in allowed_roles if role.strip())

    def dependency(user: dict = Depends(get_current_identity)) -> dict:
        user_roles = set(user.get("roles", ()))
        if allowed and not user_roles.intersection(allowed):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        if require_mfa and not user.get("mfa_verified", False):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Multi-factor authentication required")
        return user

    return dependency

# Security Headers Middleware
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
