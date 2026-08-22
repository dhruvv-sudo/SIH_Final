import os
from fastapi import Request, HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

# Rate Limiter setup
limiter = Limiter(key_func=get_remote_address)

# Auth setup
security = HTTPBearer(auto_error=False)

# Optional: initialize firebase admin once. We try/except in case credentials are not yet set
import firebase_admin
from firebase_admin import credentials, auth

try:
    if not firebase_admin._apps:
        # If GOOGLE_APPLICATION_CREDENTIALS is set, firebase_admin will use it.
        # Otherwise, you can pass a path to a service account JSON here.
        firebase_admin.initialize_app()
except Exception as e:
    print(f"Warning: Firebase Admin SDK not initialized properly: {e}")


def verify_user_token(credentials: HTTPAuthorizationCredentials = Security(security)):
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    try:
        # Verify the Firebase ID token
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        # If in dev mode, we can allow a dummy token for local testing without Firebase
        if os.getenv("ENVIRONMENT") == "dev" and token == "dev-secret-key":
            return {"uid": "dev-user-123", "email": "dev@example.com"}
            
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Invalid or expired token: {str(e)}"
        )

# Security Headers Middleware
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
