from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
import logging
from typing import Dict, Any, Optional
from app.config import settings
from app.services.db import db

logger = logging.getLogger("scraper_ai")
security = HTTPBearer(auto_error=False)

async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> Dict[str, Any]:
    """
    Decodes and validates the Supabase JWT.
    If settings.SUPABASE_JWT_SECRET is empty and settings.DEBUG is True,
    it falls back to a default developer profile.
    """
    if not credentials:
        if settings.DEBUG:
            logger.info("No credentials provided, using default developer user (DEBUG mode active)")
            dev_user = {"id": "dev-user-id", "email": "dev@example.com"}
            # Ensure the dev user exists in our DB
            await ensure_user_exists(dev_user["id"], dev_user["email"])
            return dev_user
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials are required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        if not settings.SUPABASE_JWT_SECRET:
            # If no secret is configured, we extract the claims without validation for local testing
            payload = jwt.get_unverified_claims(token)
            logger.warning("SUPABASE_JWT_SECRET is not set. Decoding JWT claims without signature verification.")
        else:
            # Decode and verify the signature using the HS256 secret from Supabase
            payload = jwt.decode(
                token, 
                settings.SUPABASE_JWT_SECRET, 
                algorithms=["HS256"], 
                audience="authenticated"
            )

        user_id = payload.get("sub")
        email = payload.get("email") or payload.get("user_metadata", {}).get("email") or f"{user_id}@supabase.user"
        
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token: missing subject (sub) claim.")
            
        user = {"id": user_id, "email": email}
        # Ensure the user exists in our local database cache
        await ensure_user_exists(user["id"], user["email"])
        return user
        
    except JWTError as e:
        logger.error(f"JWT verification error: {str(e)}")
        if settings.DEBUG:
            logger.warning("JWT verification failed, falling back to developer profile in DEBUG mode")
            return {"id": "dev-user-id", "email": "dev@example.com"}
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

async def ensure_user_exists(user_id: str, email: str):
    """Upsert user in the local Prisma cache to avoid constraint failures."""
    try:
        # Try to find user
        user = await db.user.find_unique(where={"id": user_id})
        if not user:
            # Create user
            await db.user.create(data={
                "id": user_id,
                "email": email
            })
            logger.info(f"Cached new user in local PostgreSQL: {email} ({user_id})")
    except Exception as e:
        logger.error(f"Database error while ensuring user cached: {str(e)}")
        # Don't crash if database is temporarily unavailable during offline testing
        pass
