from functools import wraps
from flask_login import current_user
from flask import abort, redirect, url_for

def role_required(role):
    def wrapper(fn):
        @wraps(fn)
        def decorated(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))

            if current_user.role != role:
                abort(403)

            return fn(*args, **kwargs)
        return decorated
    return wrapper
