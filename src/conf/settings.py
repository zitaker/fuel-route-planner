"""Django settings for the fuel route planner project."""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

env = environ.Env()
environ.Env.read_env(ROOT_DIR / ".env")

SECRET_KEY = env.str("SECRET_KEY", default="insecure-development-key-change-me")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

LOCAL_APPS: list[str] = ["src.apps.fuel", "src.apps.planner"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    *LOCAL_APPS,
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "src.contrib.logging.middleware.RequestLoggingMiddleware",
]

ROOT_URLCONF = "src.conf.urls"

# OpenStreetMap blocks tile requests without a Referer; Django's default
# ("same-origin") would strip it from the map page's requests to the tile server.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "src.conf.wsgi.application"

DATABASES = {
    "default": {
        **env.db_url("DEFAULT_DB", default=f"sqlite:///{ROOT_DIR / 'db.sqlite3'}"),
    }
}

CACHES = {
    "default": env.cache_url("CACHE", default=f"filecache://{ROOT_DIR / 'fuel_cache'}"),
}

_cache_location = CACHES["default"].get("LOCATION", "")
if (
    CACHES["default"]["BACKEND"].endswith("FileBasedCache")
    and not Path(_cache_location).is_absolute()
):
    # Relative paths in the env value are relative to the project root.
    CACHES["default"]["LOCATION"] = str(ROOT_DIR / _cache_location)

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

# English is the only language of the project.
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = ROOT_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# OpenRouteService
ORS_API_KEY = env.str("ORS_API_KEY", default="")
ORS_BASE_URL = env.str("ORS_BASE_URL", default="https://api.heigit.org")
ORS_TIMEOUT = env.int("ORS_TIMEOUT", default=30)

# Vehicle and fuel stop search parameters
VEHICLE_RANGE_MILES = env.float("VEHICLE_RANGE_MILES", default=500.0)
VEHICLE_MPG = env.float("VEHICLE_MPG", default=10.0)
# Stations farther than this from the route are not considered
FUEL_CORRIDOR_MILES = env.float("FUEL_CORRIDOR_MILES", default=10.0)

# Tolerance (degrees, ~0.002 = 200 m) used to simplify route geometry in responses
ROUTE_SIMPLIFY_TOLERANCE_DEG = env.float("ROUTE_SIMPLIFY_TOLERANCE_DEG", default=0.002)

# Route result cache lifetime, seconds
ROUTE_CACHE_TTL = env.int("ROUTE_CACHE_TTL", default=60 * 10)

LOGGING_LEVEL = env.str("LOGGING_LEVEL", default="INFO")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "stream_filter": {
            "()": "src.contrib.logging.filters.LoggingNoErrorFilter",
        },
    },
    "formatters": {
        "console": {
            "format": "%(asctime)s %(name)-12s %(levelname)-8s %(message)s",
            "datefmt": "[%d/%b/%Y %H:%M:%S]",
        },
    },
    "handlers": {
        "error_stream": {
            "class": "logging.StreamHandler",
            "formatter": "console",
            "stream": "ext://sys.stderr",
            "level": "ERROR",
        },
        "other_stream": {
            "class": "logging.StreamHandler",
            "formatter": "console",
            "filters": ["stream_filter"],
            "stream": "ext://sys.stdout",
            "level": LOGGING_LEVEL,
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "formatter": "console",
            "filename": env.str("LOGGING_FILENAME", default="logging.log"),
            "maxBytes": 2**24,
            "backupCount": 5,
            "level": LOGGING_LEVEL,
        },
    },
    "loggers": {
        "": {
            "level": LOGGING_LEVEL,
            "handlers": ["error_stream", "other_stream", "file"],
            "propagate": True,
        },
    },
}
