"""Configuração única do monólito Django para API, worker e agendador.

O ambiente local usa SQLite por padrão. O Compose e testes de integração usam
PostgreSQL via variáveis de ambiente e segredos montados em arquivo.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent.parent

# ---------------------------------------------------------------------------
# Leitura de ambiente e segredos
# ---------------------------------------------------------------------------


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    value = raw.strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    raise ImproperlyConfigured(f"{name} deve ser booleano (true/false).")


def env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ImproperlyConfigured(f"{name} deve ser inteiro.") from exc


def env_list(name: str, default: tuple[str, ...] = ()) -> list[str]:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def read_secret(name: str, default: str | None = None) -> str | None:
    """Lê `${name}_FILE` quando definido; caso contrário lê `${name}`.

    O conteúdo de arquivo é preferido para segredos do Compose e nunca é
    registrado em log. Caminhos ausentes ou vazios falham imediatamente.
    """

    file_var = f"{name}_FILE"
    path_value = os.environ.get(file_var)
    if path_value:
        path = Path(path_value)
        try:
            value = path.read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise ImproperlyConfigured(f"Não foi possível ler o segredo {file_var}.") from exc
        if not value:
            raise ImproperlyConfigured(f"O segredo {file_var} está vazio.")
        return value
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    cleaned = raw_value.strip()
    return cleaned or default


# ---------------------------------------------------------------------------
# Ambiente
# ---------------------------------------------------------------------------

DJANGO_ENV = os.environ.get("DJANGO_ENV", "development").strip().lower()
if DJANGO_ENV not in {"development", "test", "production"}:
    raise ImproperlyConfigured("DJANGO_ENV deve ser development, test ou production.")
IS_PRODUCTION = DJANGO_ENV == "production"
IS_TESTING = DJANGO_ENV == "test" or "pytest" in sys.modules

DEBUG = env_bool("DJANGO_DEBUG", False)
if IS_PRODUCTION and DEBUG:
    raise ImproperlyConfigured("DJANGO_DEBUG deve ser false em produção.")

_DEV_SECRET_KEY = "dev-only-insecure-key-gds-academy-change-in-production-0000000000"
SECRET_KEY = read_secret("DJANGO_SECRET_KEY")
if SECRET_KEY is None:
    if IS_PRODUCTION:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY ou DJANGO_SECRET_KEY_FILE é obrigatório.")
    SECRET_KEY = _DEV_SECRET_KEY

# ---------------------------------------------------------------------------
# Aplicações e middleware
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "modules.accounts",
    "modules.catalog",
    "modules.content",
    "modules.imports",
    "modules.questions",
    "modules.learning",
    "modules.insights",
    "modules.exams",
    "modules.tutor",
    "modules.labs",
    "modules.community",
    "modules.organizations",
    "modules.career",
    "modules.memory",
    "modules.rewards",
    "modules.progress",
    "modules.assessment.grading",
    "modules.assessment.attempts",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "base",
]

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["modules.accounts.backends.AcademyBackend"]
DEMO_MODE = env_bool("DEMO_MODE", False)

MIDDLEWARE = [
    "base.middleware.RequestIdMiddleware",
    "base.middleware.PrivateApiCacheMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES: list[dict[str, Any]] = [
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

# ---------------------------------------------------------------------------
# Banco de dados: SQLite local ou PostgreSQL no Compose
# ---------------------------------------------------------------------------

_WEAK_VALUES = {
    "",
    "postgres",
    "password",
    "senha",
    "secret",
    "changeme",
    "change-me",
    "admin",
    "root",
    "gds",
    "gds_academy",
    "redis",
}


def _postgres_from_url(url: str) -> dict[str, Any]:
    parsed = urlsplit(url)
    if parsed.scheme not in {"postgres", "postgresql"}:
        raise ImproperlyConfigured("DATABASE_URL deve usar postgres:// ou postgresql://.")
    if not parsed.hostname:
        raise ImproperlyConfigured("DATABASE_URL sem host.")
    config: dict[str, Any] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname,
        "PORT": str(parsed.port or 5432),
    }
    if not config["NAME"]:
        raise ImproperlyConfigured("DATABASE_URL sem nome do banco.")
    return config


def build_database_config() -> dict[str, Any]:
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        if url.startswith("sqlite"):
            return {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": url.removeprefix("sqlite:///") or ":memory:",
            }
        return _postgres_from_url(url)

    engine = os.environ.get("DJANGO_DB_ENGINE", "").strip().lower()
    if not engine:
        engine = "postgres" if os.environ.get("POSTGRES_HOST") else "sqlite"

    if engine in {"sqlite", "sqlite3"}:
        if IS_PRODUCTION:
            raise ImproperlyConfigured("Produção exige PostgreSQL, não SQLite.")
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.environ.get("DJANGO_SQLITE_PATH", str(BASE_DIR / "db.sqlite3")),
            "OPTIONS": {"timeout": 20},
        }

    if engine not in {"postgres", "postgresql"}:
        raise ImproperlyConfigured("DJANGO_DB_ENGINE deve ser sqlite ou postgres.")

    name = read_secret("POSTGRES_DB", "gds_academy")
    user = read_secret("POSTGRES_USER", "gds_app")
    password = read_secret("POSTGRES_PASSWORD", "" if not IS_PRODUCTION else None)
    if IS_PRODUCTION and password is None:
        raise ImproperlyConfigured("POSTGRES_PASSWORD ou POSTGRES_PASSWORD_FILE é obrigatório.")
    host = os.environ.get("POSTGRES_HOST", "db").strip()
    port = str(env_int("POSTGRES_PORT", 5432))
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": name or "gds_academy",
        "USER": user or "gds_app",
        "PASSWORD": password or "",
        "HOST": host,
        "PORT": port,
    }


DATABASES = {"default": build_database_config()}
DATABASES["default"].setdefault("CONN_MAX_AGE", env_int("DJANGO_CONN_MAX_AGE", 60))
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
if DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3":
    DATABASES["default"]["CONN_MAX_AGE"] = 0

# ---------------------------------------------------------------------------
# Cache, sessões, CSRF e senhas
# ---------------------------------------------------------------------------

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "gds-academy-local",
    }
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_NAME = "gds_session"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", IS_PRODUCTION)
SESSION_COOKIE_AGE = env_int("DJANGO_SESSION_COOKIE_AGE", 8 * 60 * 60)

CSRF_COOKIE_NAME = "gds_csrftoken"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = env_bool("DJANGO_SECURE_COOKIES", IS_PRODUCTION)
CSRF_FAILURE_VIEW = "base.views.csrf_failure"

# ---------------------------------------------------------------------------
# Cabeçalhos, proxy e produção
# ---------------------------------------------------------------------------

APPEND_SLASH = False
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
TRUST_GDS_PROXY = env_bool("DJANGO_TRUST_GDS_PROXY", False)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    ("localhost", "127.0.0.1", "[::1]") if not IS_PRODUCTION else (),
)
if IS_TESTING and "testserver" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("testserver")

CSRF_TRUSTED_ORIGINS = env_list(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    ("http://localhost:8080", "http://127.0.0.1:8080") if not IS_PRODUCTION else (),
)

SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", IS_PRODUCTION)
SECURE_HSTS_SECONDS = env_int("DJANGO_SECURE_HSTS_SECONDS", 31_536_000) if IS_PRODUCTION else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = IS_PRODUCTION
SECURE_HSTS_PRELOAD = False

# ---------------------------------------------------------------------------
# Arquivos e Django REST Framework
# ---------------------------------------------------------------------------

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = Path(os.environ.get("DJANGO_MEDIA_ROOT", str(BASE_DIR / "media")))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATA_UPLOAD_MAX_MEMORY_SIZE = env_int("DJANGO_DATA_UPLOAD_MAX_BYTES", 5 * 1024 * 1024)
FILE_UPLOAD_MAX_MEMORY_SIZE = env_int("DJANGO_FILE_UPLOAD_MAX_BYTES", 5 * 1024 * 1024)

REST_FRAMEWORK: dict[str, Any] = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "modules.accounts.authentication.CsrfSessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "DEFAULT_PAGINATION_CLASS": "base.pagination.DefaultPagination",
    "PAGE_SIZE": env_int("DRF_PAGE_SIZE", 20),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "base.exceptions.api_exception_handler",
    "DEFAULT_THROTTLE_CLASSES": ["modules.accounts.throttles.AccountThrottle"],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": os.environ.get("DJANGO_USER_THROTTLE_RATE", "300/min"),
        "guest": os.environ.get("DJANGO_GUEST_THROTTLE_RATE", "10/min"),
        "verify": os.environ.get("DJANGO_VERIFY_THROTTLE_RATE", "60/min"),
        "login_origin": os.environ.get("DJANGO_LOGIN_ORIGIN_RATE", "60/min"),
        "login": os.environ.get("DJANGO_LOGIN_THROTTLE_RATE", "10/min"),
    },
}

SPECTACULAR_SETTINGS: dict[str, Any] = {
    "TITLE": "GDS Academy API",
    "DESCRIPTION": "Contrato do piloto GDS Academy. Prefixo /api/v1, sem barra final.",
    "VERSION": "1.0.0-pilot",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": "/api/v1",
    "COMPONENT_SPLIT_REQUEST": True,
}

# ---------------------------------------------------------------------------
# Celery / Redis
# ---------------------------------------------------------------------------

REDIS_HOST = os.environ.get("REDIS_HOST", "").strip()
REDIS_PORT = env_int("REDIS_PORT", 6379)
REDIS_DB = env_int("REDIS_CELERY_DB", 0)
REDIS_PASSWORD = read_secret("REDIS_PASSWORD", None)


def _broker_url() -> str:
    if not REDIS_HOST:
        return "memory://"
    if REDIS_PASSWORD:
        credentials = f":{_quote(REDIS_PASSWORD)}@"
    else:
        if IS_PRODUCTION:
            raise ImproperlyConfigured("REDIS_PASSWORD ou REDIS_PASSWORD_FILE é obrigatório.")
        credentials = ""
    return f"redis://{credentials}{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"


def _quote(value: str) -> str:
    from urllib.parse import quote

    return quote(value, safe="")


CELERY_BROKER_URL = _broker_url()
if REDIS_HOST and not IS_TESTING:
    # Os processos Gunicorn compartilham limites de login fora da fila Celery.
    cache_db = env_int("REDIS_CACHE_DB", 1)
    if cache_db == REDIS_DB:
        raise ImproperlyConfigured("Cache e fila precisam de bancos Redis distintos.")
    CACHES["default"] = {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": f"{CELERY_BROKER_URL.rsplit('/', 1)[0]}/{cache_db}",
        "KEY_PREFIX": "gds-v1",
    }
CELERY_RESULT_BACKEND = None
CELERY_TASK_IGNORE_RESULT = True
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_TRANSPORT_OPTIONS = {
    "visibility_timeout": env_int("CELERY_VISIBILITY_TIMEOUT", 3600),
    "socket_connect_timeout": 5,
    "socket_timeout": 5,
}
CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = True
CELERY_BEAT_SCHEDULE: dict[str, Any] = {
    "close-expired-exams": {"task": "modules.exams.tasks.expire", "schedule": 30.0},
}
ARGUS_DAILY_LIMIT = env_int("ARGUS_DAILY_LIMIT", 40)
ARGUS_EXTRACTIVE = env_bool("ARGUS_EXTRACTIVE", False)
EXAM_BLUEPRINTS = {
    "v1": {
        "minutes": 30,
        "matrix": {"easy": 2, "medium": 3, "hard": 3, "advanced": 1, "challenge": 1},
    }
}
CELERY_WORKER_HIJACK_ROOT_LOGGER = False
CELERY_WORKER_SEND_TASK_EVENTS = False
CELERY_TASK_SEND_SENT_EVENT = False
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"


def _validate_production() -> None:
    if not SECRET_KEY or len(SECRET_KEY) < 50 or SECRET_KEY.startswith("dev-only"):
        raise ImproperlyConfigured("Produção exige DJANGO_SECRET_KEY forte e exclusivo.")
    if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
        raise ImproperlyConfigured("Produção exige DJANGO_ALLOWED_HOSTS explícito, sem '*'.")
    if not CSRF_TRUSTED_ORIGINS or any(
        not origin.startswith("https://") for origin in CSRF_TRUSTED_ORIGINS
    ):
        raise ImproperlyConfigured("Produção exige origens CSRF exclusivamente HTTPS.")
    db = DATABASES["default"]
    if db["ENGINE"] != "django.db.backends.postgresql":
        raise ImproperlyConfigured("Produção exige o backend PostgreSQL.")
    if not db.get("NAME") or db.get("NAME") in _WEAK_VALUES:
        raise ImproperlyConfigured("Produção recusa nome de banco padrão.")
    if db.get("USER") in _WEAK_VALUES or db.get("USER") == "postgres":
        raise ImproperlyConfigured("Produção recusa usuário de banco padrão ou superusuário.")
    db_password = str(db.get("PASSWORD") or "")
    if len(db_password) < 16 or db_password.lower() in _WEAK_VALUES:
        raise ImproperlyConfigured("Produção exige senha de banco forte e própria.")
    if not db.get("HOST"):
        raise ImproperlyConfigured("Produção exige POSTGRES_HOST.")
    if not SECURE_SSL_REDIRECT or not SESSION_COOKIE_SECURE or not CSRF_COOKIE_SECURE:
        raise ImproperlyConfigured("Produção exige HTTPS com redirecionamento e cookies seguros.")
    if DEMO_MODE:
        raise ImproperlyConfigured("DEMO_MODE deve ser false em produção.")
    if REDIS_HOST:
        redis_password = REDIS_PASSWORD or ""
        if len(redis_password) < 16 or redis_password.lower() in _WEAK_VALUES:
            raise ImproperlyConfigured("Produção exige senha de Redis forte e própria.")
        if redis_password == db_password:
            raise ImproperlyConfigured("Produção exige credenciais distintas para banco e Redis.")


if IS_PRODUCTION:
    _validate_production()

# ---------------------------------------------------------------------------
# Logs estruturados sem segredos
# ---------------------------------------------------------------------------

LOG_LEVEL = os.environ.get("DJANGO_LOG_LEVEL", "INFO").strip().upper()
LOGGING: dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {"()": "base.logging.JsonFormatter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
        },
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        "django": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "django.security": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}
