"""Consistent error format: {"error": {"code": "…", "message": "…", "fields": {}}} (tab 07)."""
from rest_framework.views import exception_handler


def error_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    fields = {}
    message = "Request failed."
    if isinstance(data, dict):
        if "detail" in data:
            message = str(data["detail"])
        else:
            fields = {k: [str(e) for e in (v if isinstance(v, list) else [v])] for k, v in data.items()}
            message = "Please correct the highlighted fields."
    elif isinstance(data, list):
        message = " ".join(str(d) for d in data)
    code = getattr(exc, "default_code", "error")
    response.data = {"error": {"code": code, "message": message, "fields": fields}}
    return response
