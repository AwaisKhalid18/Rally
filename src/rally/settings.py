"""Django settings for Rally.

Platform concern only (AGENTS.md §3, P): no business rule lives here.
"""
import os
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # repository root
SRC_DIR = BASE_DIR / "src"


def _load_dotenv(path: Path) -> None:
    """Read `.env` into the environment, if it is there.

    Standard library only: `requirements.txt` may not grow without an approved ADR
    (AGENTS.md rule 10), so there is no python-dotenv.

    A real environment variable always wins, so CI and the deployed service keep
    injecting their own settings and a developer's `.env` can never override them.
    The file holds the database password and is git-ignored; secrets are injected and
    never committed (AGENTS.md §10).
    """
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        value = value.strip().strip('"').strip("'")
        if name and name not in os.environ:
            os.environ[name] = value


_load_dotenv(BASE_DIR / ".env")


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def _flag(name: str, default: str = "0") -> bool:
    return _env(name, default).strip().lower() in {"1", "true", "yes", "on"}


# --- Core -------------------------------------------------------------------

_DEV_SECRET_KEY = "dev-only-not-a-secret-change-me"
_DEV_ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

SECRET_KEY = _env("RALLY_SECRET_KEY", _DEV_SECRET_KEY)
DEBUG = _flag("RALLY_DEBUG", "1")
ALLOWED_HOSTS = [
    h.strip() for h in _env("RALLY_ALLOWED_HOSTS", ",".join(_DEV_ALLOWED_HOSTS)).split(",") if h.strip()
]

ROOT_URLCONF = "rally.urls"
WSGI_APPLICATION = "rally.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    # Django infrastructure. `django.contrib.auth` is present only for the custom
    # AUTH_USER_MODEL and the password hashers; Rally does not use its login()/logout()
    # or its permission model. `django.contrib.sessions` provides M1's `session` store
    # (AGENTS.md §3.1: infrastructure, not hand-written). There is no admin (AGENTS.md §7).
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # P Platform
    "rally.core",
    # Capability modules — one line per module, added by the slice that first needs it.
    "rally.modules.identity",  # M1
    "rally.modules.profiles",  # M2
    "rally.modules.availability",  # M3
    "rally.modules.invitations",  # M5
    "rally.modules.safety",  # M6
    # M4 Search is NOT a Django app: it owns no tables, so it has nothing to migrate.
    "rally.modules.notification",  # M7
    # M8 Player Collections. The folder is `player_collections`: a top-level package
    # called `collections` would shadow the standard library (§3.1).
    "rally.modules.player_collections",  # M8
    "rally.modules.messaging",  # M9
    # M9 is NOT in the Final Validated PRD: PRD §12.5 records in-app chat as
    # formally excluded. It was added on an explicit instruction from the project
    # lead; the PRD and an ADR still need to record that decision.
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Serves STATIC_ROOT from inside the app, so static files need no second server
    # and no CDN — which is how ADR-008 S-07 ("every style is served by the app")
    # becomes true in production. ADR-009. It must sit directly after
    # SecurityMiddleware, and it does nothing while runserver is serving statics.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Platform pipeline: who is viewing, then is a session required, then no-store.
    "rally.core.pipeline.middleware.ViewerMiddleware",
    "rally.core.pipeline.middleware.SessionRequiredMiddleware",
    "rally.core.pipeline.middleware.NoStoreMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [SRC_DIR / "rally" / "core" / "web" / "templates"],
        "APP_DIRS": False,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.messages.context_processors.messages",
                "rally.core.web.context.viewer",
                "rally.core.web.context.unread_notifications",
                "rally.core.web.context.unread_messages",
                "rally.core.web.context.account_summary",
            ],
        },
    },
]

# --- Serving and hardening (ADR-009) ----------------------------------------
#
# Everything below is off in development and on in a deployment, so a developer runs
# the same code without fighting HTTPS redirects on localhost.

# `manage.py test` runs with DEBUG forced off, and Django replaces ALLOWED_HOSTS with
# ["testserver"] for the duration. Guards meant for a deployment must not fire there, or
# CI cannot run the suite at all — which is exactly what happened when they were added.
_RUNNING_TESTS = "test" in sys.argv[1:2] or bool(os.environ.get("RALLY_TESTING"))

if not DEBUG and not _RUNNING_TESTS:
    # A deployment that forgets RALLY_SECRET_KEY would otherwise run on the key that
    # is published in this repository, and anybody could forge a session cookie. Fail
    # at boot, loudly, rather than start and be quietly insecure.
    if SECRET_KEY == _DEV_SECRET_KEY:
        raise ImproperlyConfigured(
            "RALLY_SECRET_KEY is still the development default. Set a long random "
            "value before running with RALLY_DEBUG=0."
        )
    # Unset, not "set to something I dislike": choosing localhost deliberately is a
    # legitimate local production test, and refusing it would only teach people to
    # work around the guard.
    if not os.environ.get("RALLY_ALLOWED_HOSTS"):
        raise ImproperlyConfigured(
            "RALLY_ALLOWED_HOSTS is not set. Name the hostname this is served on, "
            "even if that is 127.0.0.1 for a local test."
        )

    # Assume TLS in front. The hosting decision is still open (AGENTS.md §9), so these
    # are the settings that are right wherever it lands.
    SECURE_SSL_REDIRECT = _flag("RALLY_SSL_REDIRECT", "1")
    SECURE_HSTS_SECONDS = int(_env("RALLY_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = False  # deliberate: preloading is hard to undo
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# Hashed, compressed filenames, so a stylesheet can be cached forever and still change
# the moment it is edited. It also turns a reference to a missing file into a
# collectstatic failure rather than a 404 a player meets (ADR-009).
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        # Hashed names need a manifest, which only exists after collectstatic. In
        # development and under test there is none, so plain storage is used.
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG and not _RUNNING_TESTS
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}

# --- Database ---------------------------------------------------------------

def _database_from_url(url: str) -> dict | None:
    """Read a `postgres://user:pass@host:port/name` URL, the way hosts hand it out.

    Managed Postgres (Render, Neon, Railway, Heroku) gives one DATABASE_URL rather
    than five variables, so without this a deployment has to take the URL apart by
    hand and will eventually get it wrong. Standard library only: `requirements.txt`
    may not grow without an ADR (rule 10), so no dj-database-url.
    """
    from urllib.parse import unquote, urlparse

    parsed = urlparse(url)
    if parsed.scheme not in ("postgres", "postgresql"):
        raise ImproperlyConfigured(
            f"DATABASE_URL must be a postgres:// URL, not {parsed.scheme or 'nothing'}://. "
            "Rally runs on PostgreSQL only (ADR-002)."
        )
    name = (parsed.path or "").lstrip("/")
    if not name or not parsed.hostname:
        raise ImproperlyConfigured("DATABASE_URL is missing a host or a database name.")

    settings = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": name,
        # The password may legitimately contain @ or /, so it arrives percent-encoded.
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname,
        "PORT": str(parsed.port or 5432),
    }
    # Managed Postgres is reached over the public internet, so TLS is not optional.
    # `require` is the weakest setting that still encrypts; a provider needing more
    # can say so with RALLY_DB_SSLMODE.
    sslmode = _env("RALLY_DB_SSLMODE", "require")
    if sslmode:
        settings["OPTIONS"] = {"sslmode": sslmode}
    return settings


_database_url = _env("DATABASE_URL")
if _database_url:
    DATABASES = {"default": _database_from_url(_database_url)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": _env("RALLY_DB_NAME", "rally"),
            "USER": _env("RALLY_DB_USER", "rally"),
            "PASSWORD": _env("RALLY_DB_PASSWORD", "rally"),
            "HOST": _env("RALLY_DB_HOST", "127.0.0.1"),
            "PORT": _env("RALLY_DB_PORT", "5432"),
        }
    }

# A connection per request is wasteful when the database is a network hop away.
DATABASES["default"]["CONN_MAX_AGE"] = int(_env("RALLY_DB_CONN_MAX_AGE", "60"))
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

# M1 Identity owns the account table and the credential policy.
AUTH_USER_MODEL = "identity.Account"

# --- Time -------------------------------------------------------------------
# One configured display time zone; every timestamp is stored as UTC (AGENTS.md §5, G-11).
# State transitions use the injectable Clock in rally.core.clock, never a client timestamp
# (rule 8).

TIME_ZONE = _env("RALLY_TIME_ZONE", "Asia/Karachi")
USE_TZ = True
USE_I18N = True
LANGUAGE_CODE = "en-gb"

# --- Sessions and CSRF (ADR-008 S-05) ---------------------------------------

# Secure by default once DEBUG is off. This block runs AFTER the hardening block above,
# so a plain "0" default here silently overwrote the SESSION_COOKIE_SECURE = True set
# there - the session cookie would have gone over plain HTTP in production, against
# ADR-008 S-05. Still overridable, because a local run with DEBUG off but no TLS needs
# them off or no one can sign in (ops/serve.ps1 sets it).
_SECURE_COOKIES = _flag("RALLY_SECURE_COOKIES", "0" if DEBUG else "1")
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = _SECURE_COOKIES
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
CSRF_COOKIE_HTTPONLY = False  # the template reads it only via the {% csrf_token %} tag
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = _SECURE_COOKIES
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# --- Static (same-origin only, ADR-008 S-07) --------------------------------

STATIC_URL = "/static/"
STATICFILES_DIRS = [SRC_DIR / "rally" / "core" / "web" / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"

# --- Email: the one external service (CON-01, ADR-008 S-08) ------------------
# Only the worker reaches it, through the adapter M7 owns. The default backend writes to
# the console so the demo never depends on a live provider (G-14); Brevo SMTP is switched
# on by configuration alone, and its credentials are injected, never committed.

# M8 caps (R-15, closing G-07). Configuration values: changing either needs no
# architecture change. Enforced server-side, never by the page.
RALLY_MAX_FAVORITES = int(_env("RALLY_MAX_FAVORITES", "50"))
RALLY_MAX_SAVED_SEARCHES = int(_env("RALLY_MAX_SAVED_SEARCHES", "20"))

RALLY_SITE_URL = _env("RALLY_SITE_URL", "http://127.0.0.1:8000")
DEFAULT_FROM_EMAIL = _env("RALLY_FROM_EMAIL", "rally@example.com")

if _flag("RALLY_EMAIL_LIVE", "0"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = _env("RALLY_SMTP_HOST", "smtp-relay.brevo.com")
    EMAIL_PORT = int(_env("RALLY_SMTP_PORT", "587"))
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = _env("RALLY_SMTP_USER")
    EMAIL_HOST_PASSWORD = _env("RALLY_SMTP_PASSWORD")
    EMAIL_TIMEOUT = int(_env("RALLY_SMTP_TIMEOUT", "10"))

    # Live email with a localhost link is the worst of both worlds: the message is
    # really delivered, to a real stranger, and the link in it points at their own
    # machine. Nothing in the app can detect that afterwards, so refuse at boot.
    if not _RUNNING_TESTS:
        if RALLY_SITE_URL.startswith(("http://127.0.0.1", "http://localhost")):
            raise ImproperlyConfigured(
                "RALLY_EMAIL_LIVE is on but RALLY_SITE_URL is still the local default "
                f"({RALLY_SITE_URL}). Verification links would point at the reader's "
                "own computer. Set RALLY_SITE_URL to the public address of the site."
            )
        for _name in ("RALLY_SMTP_USER", "RALLY_SMTP_PASSWORD"):
            if not _env(_name):
                raise ImproperlyConfigured(
                    f"RALLY_EMAIL_LIVE is on but {_name} is not set, so every send "
                    "would be refused by the provider."
                )
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# --- Logging ----------------------------------------------------------------
# Structured, operation-level records for the NFR-04 measurement (ASR-12).
# No contact data may ever be logged (rule 6) — see rally.core.logging.

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "operation": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "operation"},
    },
    "loggers": {
        "rally": {"handlers": ["console"], "level": _env("RALLY_LOG_LEVEL", "INFO"), "propagate": False},
    },
}
