from typing import Optional

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import SessionLocal
from app.models.user import User
from app.utils.auth import create_access_token


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """Service layer for authentication operations."""

    def __init__(self):
        self.db: Session = SessionLocal()

    def __del__(self):
        if hasattr(self, 'db'):
            self.db.close()

    def authenticate(self, email: str, password: str) -> Optional[str]:
        """Authenticate a user with email and password.

        Args:
            email: User's email address
            password: User's plain text password

        Returns:
            JWT access token string if authentication succeeds, None otherwise
        """
        user = self.db.query(User).filter(User.email == email).first()
        if not user:
            return None

        if not user.is_active:
            return None

        if not pwd_context.verify(password, user.hashed_password):
            return None

        # Build token claims
        role_name = user.role.name if user.role else "STANDARD"
        project_id = user.project_id

        # Build permissions string from role's permissions
        permissions = ",".join([p.name for p in user.role.permissions]) if user.role and hasattr(user.role, 'permissions') else ""

        token_data = {
            "sub": str(user.id),
            "role": role_name,
            "project_id": project_id,
            "permissions": permissions,
            "email": user.email,
        }

        token = create_access_token(data=token_data)
        return token

    def verify_token(self, token: str) -> Optional[dict]:
        """Decode and validate a JWT token.

        Args:
            token: JWT access token string

        Returns:
            Token payload dict if valid, None otherwise
        """
        from app.utils.auth import decode_access_token
        return decode_access_token(token)