class SelectedCityMiddleware:
    """Remembers the visitor's chosen city (cookie) and UTM parameters (session)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.selected_city = request.COOKIES.get("ncr_city", "")
        utm = {k: request.GET[k][:100] for k in ("utm_source", "utm_medium", "utm_campaign") if request.GET.get(k)}
        if utm and hasattr(request, "session"):
            request.session["utm"] = utm
        return self.get_response(request)
