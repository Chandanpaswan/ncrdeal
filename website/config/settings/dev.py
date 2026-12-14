from .base import *  # noqa

DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0,testserver")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
if env("DATABASE_URL", "").startswith("postgres"):
    from .prod import _pg_from_url
    DATABASES = {"default": _pg_from_url(env("DATABASE_URL"))}

# Show the OTP on screen in development so the flow can be tested without an SMS gateway.
SHOW_DEV_OTP = True
