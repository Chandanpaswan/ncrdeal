from django.db.models import F
from django.http import HttpResponsePermanentRedirect, HttpResponseRedirect


class RedirectFallbackMiddleware:
    """Serve old-site 301s from the Redirect table when a URL would otherwise 404 (tab 07)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code != 404:
            return response
        from .models import Redirect

        path = request.path
        candidates = {path, path.rstrip("/") or "/", path if path.endswith("/") else path + "/"}
        redirect = Redirect.objects.filter(old_path__in=candidates).first()
        if redirect is None:
            return response
        Redirect.objects.filter(pk=redirect.pk).update(hits=F("hits") + 1)
        cls = HttpResponsePermanentRedirect if redirect.status_code == 301 else HttpResponseRedirect
        return cls(redirect.new_path)
