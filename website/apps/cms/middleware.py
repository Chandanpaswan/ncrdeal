from django.db.models import F
from django.http import HttpResponsePermanentRedirect, HttpResponseRedirect


class RedirectMiddleware:
    """Serve 301/302 redirects from the Redirect table (old-site URL map) when a page is not found."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if response.status_code != 404:
            return response
        from .models import Redirect
        path = request.path
        candidates = {path, path.rstrip("/"), path if path.endswith("/") else path + "/"}
        r = Redirect.objects.filter(old_path__in=candidates).first()
        if not r:
            return response
        Redirect.objects.filter(pk=r.pk).update(hits=F("hits") + 1)
        cls = HttpResponsePermanentRedirect if r.status_code == 301 else HttpResponseRedirect
        return cls(r.new_path)
