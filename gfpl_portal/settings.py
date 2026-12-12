"""
Django settings for gfpl_portal project.

Configured for persistent PostgreSQL storage in production, modular feature
apps, Django Forms validation, and server-rendered HTML/CSS templates.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env.local')
load_dotenv(BASE_DIR / '.env')

DEBUG_DEFAULT = 'False' if os.environ.get('VERCEL') else 'True'
DEBUG = os.environ.get('DJANGO_DEBUG', DEBUG_DEFAULT).strip().lower() in ('1', 'true', 'yes')

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured('DJANGO_SECRET_KEY must be set when DEBUG is disabled.')
    SECRET_KEY = 'django-insecure-gfpl-local-dev-key-change-before-production'
elif not DEBUG and (
    len(SECRET_KEY) < 50
    or len(set(SECRET_KEY)) < 5
    or SECRET_KEY.startswith('django-insecure-')
):
    raise ImproperlyConfigured('DJANGO_SECRET_KEY must be a long, randomly generated secret.')


def _environment_list(name, default=''):
    return [value.strip() for value in os.environ.get(name, default).split(',') if value.strip()]


ALLOWED_HOSTS = _environment_list('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost')
for vercel_host in ('VERCEL_URL', 'VERCEL_BRANCH_URL', 'VERCEL_PROJECT_PRODUCTION_URL'):
    host = os.environ.get(vercel_host, '').strip()
    if host:
        ALLOWED_HOSTS.append(host.removeprefix('https://').removeprefix('http://').split('/')[0])

CSRF_TRUSTED_ORIGINS = _environment_list('CSRF_TRUSTED_ORIGINS')
for host in ALLOWED_HOSTS:
    if host != '*':
        csrf_host = f'*{host}' if host.startswith('.') else host
        origin = f'https://{csrf_host}'
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)


# Application definition (Admin panel and DRF serializers intentionally omitted)
INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Modular GFPL domain apps
    'accounts.apps.AccountsConfig',
    'security.apps.SecurityConfig',
    'orders.apps.OrdersConfig',
    'rm_monitoring.apps.RmMonitoringConfig',
    'dashboard.apps.DashboardConfig',
    'excel_sync.apps.ExcelSyncConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'gfpl_portal.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'accounts.context_processors.sidebar_user_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'gfpl_portal.wsgi.application'

# Database: PostgreSQL via DATABASE_URL in production, SQLite for local development.
if os.environ.get('DJANGO_TEST_SQLITE') == '1':
    if not DEBUG:
        raise ImproperlyConfigured('DJANGO_TEST_SQLITE cannot be enabled in production.')
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'test_db.sqlite3',
        }
    }
elif os.environ.get('DATABASE_URL'):
    database_config = dj_database_url.parse(
        os.environ['DATABASE_URL'],
        conn_max_age=0,
    )
    if not DEBUG and database_config['ENGINE'] == 'django.db.backends.postgresql':
        database_config.setdefault('OPTIONS', {})['sslmode'] = 'require'
    if not DEBUG and database_config['ENGINE'] == 'django.db.backends.sqlite3':
        raise ImproperlyConfigured('SQLite is not supported for production deployments.')
    DATABASES = {'default': database_config}
elif os.environ.get('DATABASE_ENGINE') in ('mysql', 'django.db.backends.mysql'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.environ.get('DATABASE_NAME', os.environ.get('DB_NAME', '')),
            'USER': os.environ.get('DATABASE_USER', os.environ.get('DB_USER', '')),
            'PASSWORD': os.environ.get('DATABASE_PASSWORD', os.environ.get('DB_PASSWORD', '')),
            'HOST': os.environ.get('DATABASE_HOST', os.environ.get('DB_HOST', 'localhost')),
            'PORT': os.environ.get('DATABASE_PORT', os.environ.get('DB_PORT', '3306')),
            'OPTIONS': {'charset': 'utf8mb4'},
            'CONN_MAX_AGE': 0,
        }
    }
else:
    if not DEBUG:
        raise ImproperlyConfigured(
            'Set DATABASE_URL to a persistent database; SQLite is for local development only.'
        )
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Upload safety limits (10 MB)
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Application-specific constants
GFPL_DEFAULT_ACTION_PASSWORD = os.environ.get('GFPL_DEFAULT_ACTION_PASSWORD')
if not GFPL_DEFAULT_ACTION_PASSWORD:
    if not DEBUG:
        raise ImproperlyConfigured(
            'GFPL_DEFAULT_ACTION_PASSWORD must be set when DEBUG is disabled.'
        )
    GFPL_DEFAULT_ACTION_PASSWORD = 'gfpl@2026'
GFPL_DUE_SOON_DAYS = 7

LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/accounts/login/'

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
