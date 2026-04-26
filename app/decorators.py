from functools import wraps
from flask import abort
from flask_login import current_user
from app.models import UserRole


def role_required(*roles):
    """Restrict access to users with one of the specified roles."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def admin_required(f):
    return role_required(UserRole.ADMIN)(f)


def merchant_required(f):
    return role_required(UserRole.MERCHANT, UserRole.ADMIN)(f)
