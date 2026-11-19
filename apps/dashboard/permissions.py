"""Role checks for dashboard views (tab 06 · Roles and permissions)."""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_required(check):
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not check(request.user):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


lister_required = role_required(lambda u: u.is_lister)
team_required = role_required(lambda u: u.is_team)
admin_required = role_required(lambda u: u.is_site_admin)


def owns_listing_or_team(user, prop):
    """ListerOwnsObject check: a lister can never open another lister's listing by changing the ID."""
    return user.is_team or prop.lister_id == user.pk
