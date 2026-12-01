
from pathlib import Path
import importlib.util
import os
from datetime import timedelta

from django.core.exceptions import ImproperlyConfigured

# settings.py
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _env_bool(name, default=False):
    """Read a boolean flag such as ``DEBUG=0`` or ``HTTPS=true``."""
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _env_list(name):
    """Read a comma-separated list, ignoring empty entries."""
    return [item.strip() for item in os.environ.get(name, '').split(',')
            if item.strip()]


def _load_dotenv(path):
    """Load ``KEY=VALUE`` lines from a local .env file (no extra packages).

    Real environment variables win, so deployment settings always override the
    developer's file.
    """
    try:
        with open(path, encoding='utf-8') as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key:
                    os.environ.setdefault(key, value)
    except FileNotFoundError:
        pass


_load_dotenv(os.path.join(BASE_DIR, '.env'))

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
# BACKUP_ROOT = os.path.join(BASE_DIR, 'backups')

# Create the backups directory if it doesn't exist
# if not os.path.exists(BACKUP_ROOT):
#     os.makedirs(BACKUP_ROOT)
# # Build paths inside the project like this: BASE_DIR / 'subdir'.
# BASE_DIR = Path(__file__).resolve().parent.parent


# SECURITY WARNING: keep the secret key used in production secret!
# The development fallback below is public on purpose: it keeps throwaway
# local runs working. With DEBUG=False the key must come from the environment.
_DEV_SECRET_KEY = (
    'django-insecure-5q$w7@k3fr8oex8qa=r0uwdzjw7vndyi61$252p50-4x18ito$')
SECRET_KEY = os.environ.get('SECRET_KEY') or _DEV_SECRET_KEY

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = _env_bool('DEBUG', True)

ALLOWED_HOSTS = _env_list('ALLOWED_HOSTS')
if DEBUG and not ALLOWED_HOSTS:
    ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]', 'testserver']

# Reverse proxies and the production hostname, e.g.
#   CSRF_TRUSTED_ORIGINS=https://fpms.example.com
CSRF_TRUSTED_ORIGINS = _env_list('CSRF_TRUSTED_ORIGINS')

if not DEBUG:
    if SECRET_KEY == _DEV_SECRET_KEY:
        raise ImproperlyConfigured(
            'Set a unique SECRET_KEY in the environment when DEBUG=False.')
    if not ALLOWED_HOSTS:
        raise ImproperlyConfigured(
            'Set ALLOWED_HOSTS in the environment when DEBUG=False.')


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_extensions',
    'rest_framework',
    # this line here help with authentication when using the rest_framework auth token .
    'rest_framework.authtoken',
    'administration',
    'workcentre',
    'django_filters',
    'workflow',
    'work_instructions',
    'quality_control',
    'psutil',
    'rest_framework_simplejwt',
    'reports',
    'inventory',
    'corsheaders',  # Add this line

]

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # Sits outside WhiteNoise so it controls the cache policy of the static
    # bytes WhiteNoise serves.
    'FPMS.middleware.StaticCacheHeadersMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    # Must sit below GZipMiddleware so the ETag is hashed from the plain
    # body (Django pads gzip output with random bytes to prevent BREACH,
    # which would otherwise change the hash on every response).
    'django.middleware.http.ConditionalGetMiddleware',
    'FPMS.middleware.ApiRevalidateCacheMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'administration.middleware.JWTAutoRefreshMiddleware',
    # Activates the request language from Accept-Language / ?lang= so API
    # validation messages and error text match the UI language.
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'administration.middleware.ActivityLogMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'corsheaders.middleware.CorsMiddleware',  # Should be at the top
    'django.middleware.common.CommonMiddleware',  # After CorsMiddleware
]

# ---------------------------------------------------------------------------
# Static file serving: WhiteNoise is optional. When the package is installed
# (see requirements.txt) it serves collected static files straight from the
# WSGI process and compresses them, so `/static/` works with DEBUG=False and
# without a separate web server. Set USE_WHITENOISE=0 to opt out.
# ---------------------------------------------------------------------------
_WHITENOISE_AVAILABLE = importlib.util.find_spec('whitenoise') is not None
_USE_WHITENOISE_ENV = os.environ.get('USE_WHITENOISE')
_WHITENOISE_ENABLED = _WHITENOISE_AVAILABLE and (
    _USE_WHITENOISE_ENV is None
    or _USE_WHITENOISE_ENV.lower() in ('1', 'true', 'yes'))
if _WHITENOISE_ENABLED:
    MIDDLEWARE.insert(2, 'whitenoise.middleware.WhiteNoiseMiddleware')

# CORS: cross-origin requests are never open by default. Development allows the
# Vite dev server; production must list explicit origins (or serve the SPA from
# the same origin as the API and leave this empty).
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = _env_list('CORS_ALLOWED_ORIGINS') or (
    ['http://localhost:5173', 'http://127.0.0.1:5173'] if DEBUG else [])

# Cookies/auth headers are needed by the SPA and the admin session.
CORS_ALLOW_CREDENTIALS = True

# ---------------------------------------------------------------------------
# HTTPS hardening: set HTTPS=1 on the production deployment. HSTS is only sent
# when HTTPS=1. Set USE_X_FORWARDED_PROTO=1 behind a trusted reverse proxy that
# overwrites X-Forwarded-Proto (never trust the header from clients directly).
# ---------------------------------------------------------------------------
HTTPS = _env_bool('HTTPS', False)
if HTTPS:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(
        os.environ.get('SECURE_HSTS_SECONDS', '31536000'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = _env_bool('SECURE_HSTS_PRELOAD', False)
    SECURE_REFERRER_POLICY = 'same-origin'
if _env_bool('USE_X_FORWARDED_PROTO', False):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

ROOT_URLCONF = 'FPMS.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'FPMS.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases

if os.environ.get('DB_ENGINE') == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': os.environ.get(
                'DB_NAME', os.path.join(BASE_DIR, 'db.sqlite3')),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.environ.get('DB_NAME', 'fpms'),
            'USER': os.environ.get('DB_USER', 'root'),
            'PASSWORD': os.environ.get('DB_PASSWORD', ''),
            'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
            'PORT': os.environ.get('DB_PORT', '3306'),
            # Django still defaults the client to utf8mb3; use utf8mb4 so
            # Arabic text and emoji round-trip safely.
            'OPTIONS': {'charset': 'utf8mb4'},
            # Reuse database connections instead of opening one per request.
            'CONN_MAX_AGE': int(os.environ.get('DB_CONN_MAX_AGE', '60')),
            'CONN_HEALTH_CHECKS': True,
        }
    }


# Password validation
# https://docs.djangoproject.com/en/5.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.1/topics/i18n/

LANGUAGE_CODE = 'en-us'

# Arabic is the product default; English remains the technical fallback.
LANGUAGES = [
    ('ar', 'العربية'),
    ('en', 'English'),
]

LOCALE_PATHS = [os.path.join(BASE_DIR, 'locale')]

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.1/howto/static-files/

# Point STATIC_URL at a CDN origin in production, e.g.
#   STATIC_URL=https://cdn.example.com/static/
STATIC_URL = os.environ.get('STATIC_URL', '/static/')
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# When set, collected assets use hashed names so they can be cached forever.
USE_MANIFEST_STATIC = os.environ.get(
    'USE_MANIFEST_STATIC', '').lower() in ('1', 'true', 'yes')
if USE_MANIFEST_STATIC:
    _static_backend = (
        'whitenoise.storage.CompressedManifestStaticFilesStorage'
        if _WHITENOISE_ENABLED
        else 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage'
    )
elif _WHITENOISE_ENABLED:
    _static_backend = 'whitenoise.storage.CompressedStaticFilesStorage'
else:
    _static_backend = 'django.contrib.staticfiles.storage.StaticFilesStorage'

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': _static_backend},
}

# ---------------------------------------------------------------------------
# Cache: LocMemCache by default, Redis when REDIS_URL is provided.
# Example: REDIS_URL=redis://127.0.0.1:6379/1
# ---------------------------------------------------------------------------
CACHE_TTL = int(os.environ.get('CACHE_TTL', '60'))
REDIS_URL = os.environ.get('REDIS_URL')
if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
            'TIMEOUT': CACHE_TTL,
            'OPTIONS': {'db': int(os.environ.get('REDIS_DB', '0'))},
        }
    }
else:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'fpms-locmem',
            'TIMEOUT': CACHE_TTL,
            'OPTIONS': {'MAX_ENTRIES': 2000},
        }
    }

# ---------------------------------------------------------------------------
# Background jobs: database-backed queue (see administration.jobs).
# Run `python manage.py run_worker` next to the web process.
# Set BACKGROUND_JOBS_EAGER=1 to execute queued jobs inline (tests/demo).
# ---------------------------------------------------------------------------
BACKGROUND_JOBS_EAGER = os.environ.get(
    'BACKGROUND_JOBS_EAGER', '').lower() in ('1', 'true', 'yes')
BACKGROUND_JOBS_POLL_INTERVAL = float(
    os.environ.get('BACKGROUND_JOBS_POLL_INTERVAL', '2'))
# Retry policy: each failure waits RETRY_BASE * 2^(attempt-1) seconds, capped
# at five minutes, until MAX_ATTEMPTS runs have been used.
BACKGROUND_JOBS_MAX_ATTEMPTS = int(
    os.environ.get('BACKGROUND_JOBS_MAX_ATTEMPTS', '3'))
BACKGROUND_JOBS_RETRY_BASE = float(
    os.environ.get('BACKGROUND_JOBS_RETRY_BASE', '2'))
# A job still "running" after this many seconds is assumed orphaned by a
# crashed worker and is queued again (or failed once attempts are exhausted).
BACKGROUND_JOBS_STALE_AFTER = int(
    os.environ.get('BACKGROUND_JOBS_STALE_AFTER', '900'))
# Finished jobs older than this are removed by `manage.py prune_jobs`.
BACKGROUND_JOBS_RETENTION_DAYS = int(
    os.environ.get('BACKGROUND_JOBS_RETENTION_DAYS', '30'))

# Default primary key field type
# https://docs.djangoproject.com/en/5.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_USER_MODEL = 'administration.User'

# REST_FRAMEWORK = {
#     'DEFAULT_AUTHENTICATION_CLASSES': [
#         'rest_framework_simplejwt.authentication.JWTAuthentication',
#     ],
#     'DEFAULT_PERMISSION_CLASSES': [
#         'rest_framework.permissions.IsAuthenticated',
#     ],
# }
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        # 'rest_framework.authentication.SessionAuthentication',  # Useful for admin interface
    ),
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
    ),
    # Pagination is opt-in: clients that send "page" or "page_size" get the
    # paginated {"count", "next", "previous", "results"} shape, while every
    # existing call keeps receiving a plain list.
    'DEFAULT_PAGINATION_CLASS': 'FPMS.pagination.OptInPagination',
}
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=60),
    'ROTATE_REFRESH_TOKENS': True,
    # token_blacklist app is not installed; blacklisting after rotation
    # makes /api/token/refresh/ fail with a missing table error.
    'BLACKLIST_AFTER_ROTATION': False,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}
