import os
from pathlib import Path
from dotenv import load_dotenv
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env", override=True)




SECRET_KEY = "django-insecure-change-this-before-deployment"
DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "restaurant",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "foodproject.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "restaurant.context_processors.cart_context",
                "restaurant.dashboard_context.foodie_dashboard",
            ],
        },
    },
]

WSGI_APPLICATION = "foodproject.wsgi.application"
ASGI_APPLICATION = "foodproject.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-in"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "home"
LOGOUT_REDIRECT_URL = "login"

AUTH_USER_MODEL = "restaurant.Customer"


SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin-allow-popups"

#EMAIL_CONFIGURATION

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True

EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD= os.getenv("EMAIL_HOST_PASSWORD")
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

CONTACT_EMAIL = 'foodie@gmail.com'

JAZZMIN_SETTINGS = {
    
    "site_title": "Foodie Admin",
    "site_header": "Foodie",
    "site_brand": "Foodie",

    "login_logo": "images/logo.jpeg",
    "site_logo": "images/foodie_logo.png",
    "site_logo_classes": "img-circle",

    "custom_css": "css/admin.css",

    "welcome_sign": "Welcome to Foodie Restaurant Management",
    "copyright": "Foodie Restaurant",

    "search_model": ["restaurant.MenuItem", "restaurant.Order"],

    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": [],
    "hide_models": [],

    "order_with_respect_to": [
        "restaurant",
        "auth",
    ],
    
    "icons": {
        "restaurant.menuitem": "fas fa-utensils",
        "restaurant.category": "fas fa-list",
        "restaurant.order": "fas fa-shopping-bag",
        "restaurant.orderitem": "fas fa-receipt",
        "restaurant.area": "fas fa-map",
        "restaurant.location": "fas fa-location-dot",
        "restaurant.contactmessage": "fas fa-envelope",
        "restaurant.customer": "fas fa-users",
        "restaurant.reservation": "fas fa-calendar-alt",
        "auth": "fas fa-user-shield",
        "auth.user": "fas fa-user",
        "auth.group": "fas fa-users-cog",
    },

    
    "show_ui_builder": False,
    "changeform_format": "horizontal_tabs",
}




JAZZMIN_UI_TWEAKS = {
    "theme": "flatly",

    "navbar": "navbar-white navbar-light",
    "sidebar": "sidebar-dark-primary",

    "accent": "accent-orange",
    "brand_colour": "navbar-orange",

    "navbar_fixed": True,
    "sidebar_fixed": True,
    "footer_fixed": False,
    "actions_sticky_top": True,

    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": True,
}

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = "gemini-3.5-flash-lite"
RAZORPAY_API_KEY= os.getenv("RAZORPAY_API_KEY")
RAZORPAY_API_SECRET= os.getenv("RAZORPAY_API_SECRET")
