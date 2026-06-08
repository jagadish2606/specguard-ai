"""Dependencies shared across the API routes.

For now there's no login flow — every request just resolves to the same demo
user, created the first time anyone needs it. That keeps the demo frictionless
for whoever's poking at it, while the schema underneath (User, owner_id, etc.)
is already shaped for real multi-user auth whenever that becomes worth building.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User

_DEMO_USER_EMAIL = "demo@specguard.ai"


def get_or_create_demo_user(db: Session) -> User:
    """Find the demo user, or create it if this is the first request ever."""
    user = db.query(User).filter(User.email == _DEMO_USER_EMAIL).first()
    if user is None:
        user = User(
            email=_DEMO_USER_EMAIL,
            full_name="Demo Reviewer",
            hashed_password="not-a-real-password",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


__all__ = ["get_db", "get_or_create_demo_user"]
