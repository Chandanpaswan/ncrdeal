from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def lister_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.can_post_property:
            messages.info(request, "Post your first property to unlock the lister dashboard.")
            return redirect("properties:post")
        return view(request, *args, **kwargs)
    return wrapper


def team_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_team:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def role_required(*roles):
    """Allow only users whose role is in `roles` (403 for everyone else, login redirect for anonymous)."""
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def admin_required(view):
    """Site administrators only (role 'admin' or Django superuser); staff are refused."""
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_site_admin:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper
