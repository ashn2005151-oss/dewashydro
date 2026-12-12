"""
Django settings for gfpl_portal project.
Dewas Hydro - GFPL Management Portal
"""

import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

from django.core.exceptions import ImproperlyConfigured


# --------------------------------------------------
# BASE DIRECTORY
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / '.env.local')
load_dotenv(BASE_DIR / '.env')


# --------------------------------------------------
# SECURITY SETTINGS
# --------------------------------------------------

SECRET_KEY = os.getenv(
    'DJANGO_SECRET_KEY',
    'django-insecure-dev-key-change-in-production'
)

DEBUG = os.getenv(
    'DJANGO_DEBUG',
    'True'
).lower() in ('true', '1', 'yes')

if not DEBUG and (
    SECRET_KEY.startswith('django-insecure-')
    or len(SECRET_KEY) < 50
):
    raise ImproperlyConfigured(
        'Set a secure DJANGO_SECRET_KEY in production.'
    )

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        'DJANGO_ALLOWED_HOSTS',
        '127.0.0.1,localhost'
    ).split(',')
    if host.strip()
]

# Automatically allow Vercel deployment domains
for variable in (
    'VERCEL_URL',
    'VERCEL_BRANCH_URL',
    'VERCEL_PROJECT_PRODUCTION_URL'
):
    host = os.getenv(variable, '').strip()

    if host:
        host = host.replace('https://', '').replace('http://', '').split('/')[0]

        if host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(host)


CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        'CSRF_TRUSTED_ORIGINS',
        ''
    ).split(',')
    if origin.strip()
]

for host in ALLOWED_HOSTS:
    if host not in ('*',):
        origin = f'https://{host}'

        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)


# --------------------------------------------------
# APPLICATION DEFINITION
# --------------------------------------------------

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # GFPL Applications
    'accounts.apps.AccountsConfig',
    'security.apps.SecurityConfig',
    'orders.apps.OrdersConfig',
    'rm_monitoring.apps.RmMonitoringConfig',
    'dashboard.apps.DashboardConfig',
    'excel_sync.apps.ExcelSyncConfig',
]


# --------------------------------------------------
# MIDDLEWARE
# --------------------------------------------------

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# --------------------------------------------------
# URL CONFIGURATION
# --------------------------------------------------

ROOT_URLCONF = 'gfpl_portal.urls'

WSGI_APPLICATION = 'gfpl_portal.wsgi.application'


# --------------------------------------------------
# TEMPLATES
# --------------------------------------------------

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',

        'DIRS': [
            BASE_DIR / 'templates'
        ],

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


# --------------------------------------------------
# DATABASE CONFIGURATION
# PostgreSQL in production
# SQLite in local development
# --------------------------------------------------

DATABASE_URL = os.getenv('DATABASE_URL')

if DATABASE_URL:

    DATABASE_CONFIG = dj_database_url.parse(
        DATABASE_URL,
        conn_max_age=0
    )

    if not DEBUG and DATABASE_CONFIG['ENGINE'] == 'django.db.backends.postgresql':
        DATABASE_CONFIG.setdefault('OPTIONS', {})['sslmode'] = 'require'

    if not DEBUG and DATABASE_CONFIG['ENGINE'] == 'django.db.backends.sqlite3':
        raise ImproperlyConfigured(
            'SQLite is not supported in production. '
            'Configure PostgreSQL using DATABASE_URL.'
        )

    DATABASES = {
        'default': DATABASE_CONFIG
    }

else:

    if not DEBUG:
        raise ImproperlyConfigured(
            'DATABASE_URL is required for production PostgreSQL.'
        )

    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }


# --------------------------------------------------
# PASSWORD VALIDATION
# --------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'
    },
]


# --------------------------------------------------
# INTERNATIONALIZATION
# --------------------------------------------------

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True


# --------------------------------------------------
# STATIC FILES
# --------------------------------------------------

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static'
]

STATIC_ROOT = BASE_DIR / 'staticfiles'


# --------------------------------------------------
# MEDIA FILES
# --------------------------------------------------

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'


# --------------------------------------------------
# DEFAULT PRIMARY KEY
# --------------------------------------------------

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# --------------------------------------------------
# GFPL APPLICATION SETTINGS
# --------------------------------------------------

GFPL_DEFAULT_ACTION_PASSWORD = os.getenv(
    'GFPL_DEFAULT_ACTION_PASSWORD'
)

if not GFPL_DEFAULT_ACTION_PASSWORD:

    if not DEBUG:
        raise ImproperlyConfigured(
            'GFPL_DEFAULT_ACTION_PASSWORD is required in production.'
        )

    GFPL_DEFAULT_ACTION_PASSWORD = 'gfpl@2026'

GFPL_DUE_SOON_DAYS = 7


# --------------------------------------------------
# LOGIN SETTINGS
# --------------------------------------------------

LOGIN_URL = '/accounts/login/'

LOGIN_REDIRECT_URL = '/'

LOGOUT_REDIRECT_URL = '/accounts/login/'


# --------------------------------------------------
# SECURITY FOR PRODUCTION
# --------------------------------------------------

SECURE_PROXY_SSL_HEADER = (
    'HTTP_X_FORWARDED_PROTO',
    'https'
)

SESSION_COOKIE_SECURE = not DEBUG

CSRF_COOKIE_SECURE = not DEBUG

SECURE_SSL_REDIRECT = not DEBUG

SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
