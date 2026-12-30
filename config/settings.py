"""Django settings for PixelAI Studio."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("DJANGO_SECRET_KEY must be set in the environment or .env file.")

DEBUG = os.getenv("DJANGO_DEBUG", "False").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]"
    ).split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "apps.accounts.apps.AccountsConfig",
    "apps.eitaa.apps.EitaaConfig",
    "apps.studio.apps.StudioConfig",
    "apps.ai_engine.apps.AiEngineConfig",
    "apps.projects.apps.ProjectsConfig",
    "apps.credits.apps.CreditsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

WSGI_APPLICATION = "config.wsgi.application"

DB_ENGINE = os.getenv("DB_ENGINE", "sqlite").strip().lower() or "sqlite"
if DB_ENGINE == "postgresql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "pixelai_db"),
            "USER": os.getenv("DB_USER", ""),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }
elif DB_ENGINE == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / os.getenv("DJANGO_DB_NAME", "db.sqlite3"),
        }
    }
else:
    raise ValueError("DB_ENGINE must be either 'sqlite' or 'postgresql'.")

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "fa"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AI_ENGINE_PROVIDER = os.getenv("AI_ENGINE_PROVIDER", "mock").strip().lower()
try:
    AI_ENGINE_TIMEOUT_SECONDS = int(os.getenv("AI_ENGINE_TIMEOUT_SECONDS", "30"))
except ValueError as exc:
    raise ValueError("AI_ENGINE_TIMEOUT_SECONDS must be an integer.") from exc
if not 1 <= AI_ENGINE_TIMEOUT_SECONDS <= 300:
    raise ValueError("AI_ENGINE_TIMEOUT_SECONDS must be between 1 and 300.")

AI_ENGINE_ENABLED_MODELS = tuple(
    model_id.strip()
    for model_id in os.getenv(
        "AI_ENGINE_ENABLED_MODELS",
        "gpt-image-2.6-sunburst,gpt-image-2.6-flare,"
        "gemini-nano-banana-3,seedream-5-0-260128,qwen-image-3.0-pro",
    ).split(",")
    if model_id.strip()
)
AI_ENGINE_MAX_IMAGES = int(os.getenv("AI_ENGINE_MAX_IMAGES", "2"))
if not 1 <= AI_ENGINE_MAX_IMAGES <= 2:
    raise ValueError("AI_ENGINE_MAX_IMAGES must be either 1 or 2.")
AI_ENGINE_MAX_OUTPUT_BYTES = 25 * 1024 * 1024
AVALAI_IMAGE_ALLOWED_HOSTS = tuple(
    host.strip().lower()
    for host in os.getenv("AVALAI_IMAGE_ALLOWED_HOSTS", "api.avalai.ir").split(",")
    if host.strip()
)
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "/studio/"
LOGOUT_REDIRECT_URL = "/"

EITAA_BOT_TOKEN = os.getenv("EITAA_BOT_TOKEN", "").strip()
try:
    EITAA_AUTH_MAX_AGE_SECONDS = int(
        os.getenv("EITAA_AUTH_MAX_AGE_SECONDS", "300")
    )
except ValueError as exc:
    raise ValueError("EITAA_AUTH_MAX_AGE_SECONDS must be an integer.") from exc
if not 30 <= EITAA_AUTH_MAX_AGE_SECONDS <= 600:
    raise ValueError("EITAA_AUTH_MAX_AGE_SECONDS must be between 30 and 600.")

SESSION_COOKIE_AGE = 60 * 60 * 24 * 7
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = not DEBUG
USD_TO_IRR = 1000000  # نرخ هر دلار به ریال
