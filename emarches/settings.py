import os
from pathlib import Path

import django.conf.locale
from django.contrib.messages import constants as messages
from django.utils.translation import gettext_lazy as _
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

env_path = BASE_DIR / '.env'
load_dotenv(dotenv_path=env_path)

ENVIRONMENT = os.getenv('ENVIRONMENT', 'production')
SECRET_KEY = os.getenv("SECRET_KEY")
SECRET_KEY_FALLBACKS = [
        os.getenv("SECRET_KEY_FALLBACKS")
    ]

DEBUG = ENVIRONMENT != 'production'
SITE_HOST = os.getenv("SITE_HOST")

# DEBUG = True
ALLOWED_HOSTS = os.getenv("DOMAIN_NAMES").split(',')

ALLOWED_HOSTS += [
    os.getenv("IP_ADDRESS")
]

ALLOWED_HOSTS += [
    "127.0.0.1" 
]

SESSION_COOKIE_DOMAIN = ".emarches.com"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_DOMAIN = ".emarches.com"
CSRF_TRUSTED_ORIGINS = {"https://emarches.com", "https://www.emarches.com"}
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_SAMESITE = "Lax"

SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True


INSTALLED_APPS = [    
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.sites',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',

    'emarches',
    'base',
    'authy',
    'nas',
    'portal',
    'bdc',
    'insights',
    'bidding',
    'flows',
    'crm',
    'bos',

    'django_cleanup',
    'user_agents',
    # 'debug_toolbar',
    'parler',

    # TODO: "ics custom format"     -> "https://chatgpt.com/c/69b5e44d-6ca0-8331-aeb4-aec09baf9285",
    # TODO: "django-altcha"         -> "https://pypi.org/project/django-altcha/",
    # TODO: "django-blackbox"       -> "https://pypi.org/project/django-blackbox/",
    # TODO: "django-cron-django5"   -> "https://pypi.org/project/django-cron-django5/",
    # TODO: "djicons"               -> "https://pypi.org/project/djicons/",
    # TODO: "django-pg-audit"       -> "https://pypi.org/project/django-pg-audit/",
    # TODO: "streamlit-calendar"    -> "https://pypi.org/project/streamlit-calendar/",
    # TODO: "web-fragments"         -> "https://pypi.org/project/web-fragments/",

    # 'easy_pdf',

    'allauth',
    'allauth.account',
    'allauth.socialaccount',

    'allauth.socialaccount.providers.google',
    'allauth.socialaccount.providers.openid_connect',
    'allauth.socialaccount.providers.telegram',
    # 'allauth.socialaccount.providers.apple',
    # 'allauth.socialaccount.providers.facebook',
    # 'allauth.socialaccount.providers.github',
    # 'allauth.socialaccount.providers.twitter',
]

SITE_ID = 1

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    'django.middleware.locale.LocaleMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    # 'debug_toolbar.middleware.DebugToolbarMiddleware',
    # 'emarches.middleware.CustomLoggingMiddleware',

]

ROOT_URLCONF = 'emarches.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / "templates",
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',

                'base.context_processors.portal_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'emarches.wsgi.application'

# DATABASES, EMAIL_BACKEND & AUTH_PASSWORD_VALIDATORS
if ENVIRONMENT == 'production':
    DATABASES = {
        'default': {
            'ENGINE':   'django.db.backends.postgresql',
            'HOST':     os.getenv("DB_HOST"),
            'PORT':     os.getenv("DB_PORT"),
            'NAME':     os.getenv("DB_NAME"),
            'USER':     os.getenv("DB_USER"),
            'PASSWORD': os.getenv("DB_PASS"),
            'CONN_HEALTH_CHECKS': True,
        },
    }

    EMAIL_BACKEND       = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_USE_SSL       = False
    EMAIL_USE_TLS       = True
    EMAIL_HOST          = os.getenv("EMAIL_HOST")
    EMAIL_PORT          = os.getenv("EMAIL_PORT")
    EMAIL_HOST_USER     = os.getenv("EMAIL_HOST_USER")
    EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD")
    DEFAULT_FROM_EMAIL  = os.getenv("DEFAULT_FROM_EMAIL")

    AUTH_PASSWORD_VALIDATORS = [
        {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',},
        {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',},
        {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',},
        {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',},
    ]
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

    AUTH_PASSWORD_VALIDATORS = []


LANGUAGE_CODE   = 'en'
TIME_ZONE       = 'UTC'
USE_I18N        = True
USE_L10N        = True

TIME_ZONE   = 'Africa/Casablanca'
USE_TZ      = True

EXTRA_LANG_INFO = {
    'zg': {
        'bidi': False,
        'code': 'zg',
        'name': 'Tamazight',
        'name_local': 'ⵜⴰⵎⴰⵣⵉⵖⵜ',
    },
}

LANG_INFO = {**django.conf.locale.LANG_INFO, **EXTRA_LANG_INFO}
django.conf.locale.LANG_INFO = LANG_INFO

LANGUAGES = [
    ("en", _("English")),
    ("fr", _("French")),
    ("ar", _("Arabic")),
    ("zg", _("Amazigh")),
    ("es", _("Spanish")),
    ("de", _("German")),
    ]

PARLER_LANGUAGES = {
    1: (
        {"code": "en"},
        {"code": "fr"},
        {"code": "ar"},
        {"code": "zg"},
        {"code": "es"},
        {"code": "de"},
    ),
    "default": {
        "fallbacks": ["en"],
        "hide_untranslated": False,
    },
}




LOCALE_PATHS = [BASE_DIR / "locale", ]
USE_THOUSAND_SEPARATOR = True


STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_URL = '/static/'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]


SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APPS": [
            {
                "client_id": os.getenv("ALLAUTH_GOOGLE_CLIENT_ID"),
                "secret": os.getenv("ALLAUTH_GOOGLE_SECRET"),
            },
        ],
        "SCOPE": [
            "profile",
            "email",
        ],
        "AUTH_PARAMS": {
            "access_type": "online",
        },
        "VERIFIED_EMAIL": True,
        'EMAIL_AUTHENTICATION': True
    },

    # 'telegram': {
    #     'APP': {
    #             "client_id": os.getenv("ALLAUTH_TELEGRAM_ID"),
    #             "secret": os.getenv("ALLAUTH_TELEGRAM_KEY"),
    #     },
    # },

    # 'openid_connect': {
    #     'APPS': [
    #         {
    #             'provider_id': 'linkedin',
    #             'name': 'LinkedIn',
    #             'client_id': os.getenv("ALLAUTH_LINKEDIN_CLIENT_ID"),
    #             'secret': os.getenv("ALLAUTH_LINKEDIN_SECRET"),
    #             'settings': {
    #                 'server_url': 'https://www.linkedin.com/oauth',
    #             },
    #         },
    #     ],
    # },
}


LOGIN_REDIRECT_URL = 'bidding_team_recap'
# LOGIN_REDIRECT_URL = 'nas_profile_view'
# LOGOUT_REDIRECT_URL = 'account_login'
LOGOUT_REDIRECT_URL = 'base_home'

SOCIALACCOUNT_LOGIN_ON_GET = True
SOCIALACCOUNT_AUTO_SIGNUP = True
ACCOUNT_UNIQUE_EMAIL = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_EMAIL_VERIFICATION = "none"

ACCOUNT_ADAPTER = "authy.adapters.CustomAccountAdapter"
SOCIALACCOUNT_ADAPTER = "authy.adapters.SocialAccountAdapter"
ACCOUNT_SIGNUP_FIELDS = ['email*', 'username*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'
ACCOUNT_LOGIN_METHODS = {'email', 'username'}

ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_MAX_ATTEMPTS = 5
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_TIMEOUT = 900
ACCOUNT_EMAIL_NOTIFICATIONS = True

# CELERY THINGS
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'

CELERY_TASK_TIME_LIMIT = 20 * 60
CELERY_TASK_SOFT_TIME_LIMIT = 18 * 60
# -- CELERY THINGS --


MESSAGE_TAGS = {
        messages.DEBUG: 'secondary',
        messages.ERROR: 'danger',
 }


env_scraper_path = BASE_DIR / 'scraper/.env'
load_dotenv(dotenv_path=env_scraper_path)
FILES_MEDIA_ROOT = os.getenv("FILES_MEDIA_ROOT")
TENDERS_FILES_ROOT = os.getenv("TENDERS_FILES_ROOT")
LINK_PREFIX = os.getenv("LINK_PREFIX")
DL_PATH_PREFIX = os.getenv("DL_PATH_PREFIX")
EXTRA_PATH_PREFIX = os.getenv("EXTRA_PATH_PREFIX")

TENDER_FULL_PROGRESS_DAYS = 30
TENDERS_ITEMS_PER_PAGE = 10
TENDERS_DEFAULT_RESULTS_PAST = 60


INTERNAL_IPS = [
    '127.0.0.1',
]


# ---------------

from .loggino import JsonFormatter

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,  # Keep Django's default loggers

    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {asctime} {message}',
            'style': '{',
        },
        "json": {
            "()": JsonFormatter,
        },
    },

    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'portal_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(BASE_DIR, 'logs/portal.log'),
            'maxBytes': 1024*1024*64,
            'backupCount': 99,
            'formatter': 'json',
        },
        'request_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': os.path.join(BASE_DIR, 'logs/requests.log'),
            'maxBytes': 1024*1024*64,
            'backupCount': 99,
            'formatter': 'verbose',
        },
    },

    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['request_file', 'console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'portal': {
            'handlers': ['portal_file'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}


