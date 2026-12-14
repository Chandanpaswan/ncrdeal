from rest_framework.views import exception_handler


def error_handler(exc, context):
    """Consistent error format: {"error": {"code", "message", "fields"}}."""
    response = exception_handler(exc, context)
    if response is None:
        return None
    data = response.data
    fields = {}
    message = ""
    if isinstance(data, dict):
        if "detail" in data:
            message = str(data["detail"])
        else:
            fields = {k: [str(x) for x in (v if isinstance(v, list) else [v])] for k, v in data.items()}
            message = next(iter(fields.values()))[0] if fields else "Invalid request."
    elif isinstance(data, list):
        message = str(data[0]) if data else "Invalid request."
    code = getattr(exc, "default_code", "error")
    response.data = {"error": {"code": code, "message": message, "fields": fields}}
    return response
