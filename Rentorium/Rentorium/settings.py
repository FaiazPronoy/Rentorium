"""
Django settings for Rentorium.

Secrets are read from the environment, so nothing sensitive is ever committed.
DEBUG is off unless .env turns it on, so a server that misses a setting stays
safe. Copy .env.example to .env for local work; it turns DEBUG on.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


DOTENV = {}
_env_file = BASE_DIR / '.env'
if _env_file.exists():
    for _line in _env_file.read_text(encoding='utf-8').splitlines():
        _line = _line.strip()
        if _line and not _line.startswith('#') and '=' in _line:
            _k, _v = _line.split('=', 1)
            DOTENV[_k.strip()] = _v.strip().strip('"').strip("'")


def env(key, default=None):
    """Environment first, then .env, then the default."""
    return os.environ.get(key, DOTENV.get(key, default))


def env_bool(key, default=False):
    return str(env(key, str(default))).strip().lower() in ('1', 'true', 'yes', 'on')


# security
SECRET_KEY = env('DJANGO_SECRET_KEY', 'dev-only-key-change-me-before-deploying')
DEBUG = env_bool('DJANGO_DEBUG', False)
ALLOWED_HOSTS = [h for h in env('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,testserver').split(',') if h]

# Behind a host that terminates TLS for us (PythonAnywhere, Render and the
# like), Django sees plain HTTP unless it is told which header carries the
# real scheme. Without this, `request.is_secure()` is False, the secure
# cookies below are set but never sent back, and sign in silently fails.
# Only trust the header behind such a proxy: anywhere else a client could send it
# and pretend to be on HTTPS. Set DJANGO_BEHIND_PROXY=False on a server without one.
if env_bool('DJANGO_BEHIND_PROXY', not DEBUG):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Django checks the Origin of every POST over HTTPS against this list.
_public_hosts = [h for h in ALLOWED_HOSTS
                 if h not in ('localhost', '127.0.0.1', 'testserver')]
CSRF_TRUSTED_ORIGINS = [f'https://{h}' for h in _public_hosts]

if not DEBUG:
    # a live site on the development key would sign everyone's session with
    # a string that is in this repository, so refuse to start instead
    if SECRET_KEY.startswith('dev-only-key') or len(SECRET_KEY) < 40:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured(
            'Set DJANGO_SECRET_KEY to a long random value before turning DEBUG off.')
    # hosts that already force HTTPS at the proxy can switch this off
    SECURE_SSL_REDIRECT = env_bool('DJANGO_SSL_REDIRECT', True)
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    X_FRAME_OPTIONS = 'DENY'

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
SESSION_SAVE_EVERY_REQUEST = True

# apps
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    'authentication',
    'property',
    'pages',
    'agents',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'pages.bangla.BanglaMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'pages.security.SecurityHeadersMiddleware',
]

ROOT_URLCONF = 'Rentorium.urls'
WSGI_APPLICATION = 'Rentorium.wsgi.application'
ASGI_APPLICATION = 'Rentorium.asgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.template.context_processors.i18n',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'pages.context_processors.site_context',
            ],
            'builtins': ['pages.templatetags.icons', 'django.templatetags.i18n'],
        },
    },
]

# database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        # a different file for checks and backups; the default is the usual one
        'NAME': env('DJANGO_DB_PATH', BASE_DIR / 'db.sqlite3'),
        # A transaction that reads and then writes cannot wait for the lock, SQLite just
        # refuses it. IMMEDIATE takes the write lock at the start, where the timeout applies.
        'OPTIONS': {'timeout': 20, 'transaction_mode': 'IMMEDIATE'},
    }
}

# auth
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LOGIN_URL = 'signin'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# i18n/tz
LANGUAGE_CODE = 'en'
LANGUAGES = [('en', 'English'), ('bn', 'বাংলা')]
LOCALE_PATHS = [BASE_DIR / 'locale']
LANGUAGE_COOKIE_AGE = 60 * 60 * 24 * 365
LANGUAGE_COOKIE_SAMESITE = 'Lax'
TIME_ZONE = 'Asia/Dhaka'
USE_I18N = True
USE_TZ = True

# static
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'static_root'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


def _asset_version():
    """
    A stamp appended to the stylesheet and script URLs.

    Without it a browser that has already cached app.css keeps serving the old
    one after an update, which looks exactly like "the change did not work".
    Taking the newest modification time means it changes by itself whenever
    either file is edited, and stays stable otherwise.

    A server stamps from the copies collectstatic made, because those are what
    it serves. Stamping from the source files moved the stamp at git pull, before
    collectstatic ran, so a browser that came in between cached the old file
    under the new stamp.
    """
    folder = STATIC_ROOT if not DEBUG and STATIC_ROOT.exists() else BASE_DIR / 'static'
    stamps = []
    for rel in ('css/app.css', 'js/app.js', 'js/bn.js'):
        f = folder / rel
        if f.exists():
            stamps.append(int(f.stat().st_mtime))
    return str(max(stamps)) if stamps else '1'


ASSET_VERSION = _asset_version()

# Ownership papers live here, deliberately outside MEDIA_ROOT, so no web
# server ever maps a URL to them. See property/storage.py.
PRIVATE_MEDIA_ROOT = BASE_DIR / 'private_media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024      # 5 MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 15 * 1024 * 1024     # 15 MB
DATA_UPLOAD_MAX_NUMBER_FILES = 20

# email
# With no SMTP settings configured, mail is printed to the console, which is
# what you want while developing.
if env('EMAIL_HOST_USER'):
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = env('EMAIL_HOST', 'smtp.gmail.com')
    EMAIL_PORT = int(env('EMAIL_PORT', '587'))
    EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', True)
    EMAIL_HOST_USER = env('EMAIL_HOST_USER')
    EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', '')
else:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
    EMAIL_HOST_USER = 'no-reply@rentorium.local'

DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', EMAIL_HOST_USER)
SUPPORT_EMAIL = env('SUPPORT_EMAIL', EMAIL_HOST_USER)

# app config
SITE_NAME = 'Rentorium'
SITE_LEGAL_NAME = 'Rentorium'
SITE_TAGLINE = 'Homes, offices and land in Bangladesh, each checked by an agent before it goes live.'
SITE_ADDRESS = 'BRAC University, Merul Badda, Dhaka'
SITE_PHONE = env('SITE_PHONE', '')
SITE_EMAIL = env('SUPPORT_EMAIL', '')
SITE_HOURS = 'Saturday to Thursday, 9am to 7pm'
CURRENCY_SIGN = '৳'
PROPERTIES_PER_PAGE = 9
MAX_IMAGES_PER_PROPERTY = 8
MAX_COMPARE = 4

MESSAGE_STORAGE = 'django.contrib.messages.storage.session.SessionStorage'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}
