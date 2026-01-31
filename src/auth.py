"""Simple role-based access control."""
from typing import Optional
from src.database import SessionLocal
from src.models import User

# Simple role hierarchy
ROLES = {
    "admin": 3,
    "editor": 2,
    "viewer": 1
}


def get_user_role(username: str) -> Optional[str]:
    """Get user role."""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == username).first()
        return user.role if user else None
    finally:
        db.close()


def has_permission(username: str, required_role: str) -> bool:
    """Check if user has required permission."""
    user_role = get_user_role(username)
    if not user_role:
        return False
    
    return ROLES.get(user_role, 0) >= ROLES.get(required_role, 0)


def require_role(required_role: str):
    """Decorator to require specific role."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # In production, extract username from JWT token
            username = kwargs.get("username") or "anonymous"
            if not has_permission(username, required_role):
                raise PermissionError(f"Requires {required_role} role")
            return func(*args, **kwargs)
        return wrapper
    return decorator

