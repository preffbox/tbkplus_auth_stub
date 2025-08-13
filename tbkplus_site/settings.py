"""
Django settings for tbkplus_site project.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from django.urls import reverse_lazy

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-fallback-key-change-me')
DEBUG = os.getenv('DEBUG', 'True') == 'True'

# ВАЖНО: этот флаг будем использовать для включения/выключения ЛК
ENABLE_ACCOUNTS = os.getenv('ENABLE_ACCOUNTS', 'False').lower() == 'true'

ALLOWED_HOSTS = ['192.168.1.141', 'localhost', '109.197.140.91', '127.0.0.1', '0.0.0.0', 'tbkplus.ru', 'www.tbkplus.ru']

# === CSRF / cookies / proxy ===
# DEV: доверенные источники для локальной разработки
if DEBUG:
    CSRF_TRUSTED_ORIGINS = [
        'http://127.0.0.1:8000',
        'http://127.0.0.1:8001',
        'http://localhost:8000',
        'http://localhost:8001',
        'http://192.168.1.141:8000',
        'http://192.168.1.141:8001',
    ]
else:
    CSRF_TRUSTED_ORIGINS = [
        'https://tbkplus.ru',
        'https://www.tbkplus.ru',
    ]
    SESSION_COOKIE_DOMAIN = '.tbkplus.ru'
    CSRF_COOKIE_DOMAIN = '.tbkplus.ru'
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    CSRF_COOKIE_SAMESITE = 'Lax'

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'core',
    'widget_tweaks',
    'orders',
    'accounts.apps.AccountsConfig',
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

ROOT_URLCONF = 'tbkplus_site.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.debug',
                # === добавили наш процессор флагов ===
                'core.context_processors.flags',
            ],
        },
    },
]

WSGI_APPLICATION = 'tbkplus_site.wsgi.application'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = reverse_lazy('accounts:role_redirect')
LOGOUT_REDIRECT_URL = '/'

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

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Moscow'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = '/home/tbkplus_vvs/tbkplus/static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = '/home/tbkplus_vvs/tbkplus/media/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'mail.hosting.reg.ru'
EMAIL_PORT = 465
EMAIL_USE_SSL = True
EMAIL_USE_TLS = False
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
SERVER_EMAIL = EMAIL_HOST_USER

AUTHENTICATION_BACKENDS = [
    'accounts.backends.EmailPriorityBackend',      # ← новое имя класса
    'django.contrib.auth.backends.ModelBackend',
]

SUPPORT_EMAIL = "v.vasilkov@tbkplus.ru"

# Через сколько минут разрешать повторную отправку письма активации
RESEND_COOLDOWN_MINUTES = 5
