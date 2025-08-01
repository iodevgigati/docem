
from pathlib import Path
from datetime import timedelta
import environ
import os

BASE_DIR = Path(__file__).resolve().parent.parent
env_path = os.path.join(BASE_DIR, ".env")

env = environ.Env()
environ.Env.read_env(env_file=env_path)




# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env('SECRET_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env.bool('DEBUG', default=False)

ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS', default=['127.0.0.1', 'localhost'])


# Application definition

INSTALLED_APPS = [
    "jazzmin",

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Terceiros
    'rest_framework',
    'drf_yasg',
    'simple_history',
    'import_export',
    "crum",
    "adminsortable2",

    # Apps da aplicação
    'cakes',
    'supplies',
    'stock',
    'production',
    'customers',
    'crm',
    'order',
    'catalog',
    'suppliers',
    'showcase',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'simple_history.middleware.HistoryRequestMiddleware',
]

ROOT_URLCONF = 'confectionery.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            os.path.join(BASE_DIR, 'core', 'templates'),
            os.path.join(BASE_DIR, 'supplies', 'dashboards', 'templates'),  # ← adicionar isso
        ],

        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'confectionery.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

# Banco de dados com Docker (DATABASE_URL do .env)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env("POSTGRES_DB"),
        'USER': env("POSTGRES_USER"),
        'PASSWORD': env("POSTGRES_PASSWORD"),
        'HOST': env("POSTGRES_HOST", default="localhost"),
        'PORT': 5432,
    }
}



# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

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
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'pt-br'

TIME_ZONE = 'America/Sao_Paulo'

USE_I18N = True

USE_TZ = True

LANGUAGE_CODE = 'pt-br'




# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')  
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'static'),
]



# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
}



SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': False,
    'BLACKLIST_AFTER_ROTATION': False,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
}


SWAGGER_SETTINGS = {
    'USE_SESSION_AUTH': False,
    'SECURITY_DEFINITIONS': {
        'Bearer': {
            'type': 'apiKey',
            'name': 'Authorization',
            'in': 'header',
        },
    },
}


JAZZMIN_SETTINGS = {
    # Identidade visual
    "site_title": "Painel Confeitaria",
    "site_header": "Administração de Bolos",
    "site_brand": "Confectionery",
    # "site_logo": "img/logo.png",  # Ative se desejar exibir uma logo
    "site_icon": "",  # Ex: "images/favicon.ico"
    "welcome_sign": "Bem-vindo à Confeitaria 🎂",
    "copyright": "Confectionery 2025",

    # Estilo customizado
    "custom_css": "css/admin_custom.css",

    # Layout do painel
    "show_sidebar": False,
    "navigation_expanded": True,
    "show_navbar": True,
    "show_ui_builder": True,

    # Ordem dos apps (usada se a sidebar estiver ativa)
    "order_with_respect_to": [
        "cakes",
        "catalog",
        "order",
        "production",
        "stock",
        "supplies",
        "suppliers",
        "customers",
        "auth",
    ],

    # Ícones por app/modelo
    "icons": {
        # 🔐 Autenticação
        "auth.User": "fas fa-user",
        "auth.Group": "fas fa-users-cog",

        # ⚖️ Comuns
        "commons.UnitOfMeasure": "fas fa-balance-scale",

        # 🧁 Suprimentos
        "supplies.SupplyItem": "fas fa-boxes",
        "supplies.SupplyBatch": "fas fa-barcode",

        # 🚚 Fornecedores
        "suppliers.Supplier": "fas fa-truck-loading",

        # 🎂 Bolos
        "cakes.Cake": "fas fa-birthday-cake",
        "cakes.CakeSize": "fas fa-ruler-horizontal",
        "cakes.CakeImage": "fas fa-image",
        "cakes.CakeComposition": "fas fa-blender",
        "cakes.NutritionalInfo": "fas fa-leaf",

        # 🗂️ Catálogo
        "catalog.CatalogProduct": "fas fa-tag",
        "catalog.CatalogProductItem": "fas fa-box-open",

        # 🛒 Pedidos
        "order.Order": "fas fa-shopping-cart",
        "order.OrderItem": "fas fa-box",
        "order.OrderStatusHistory": "fas fa-history",

        # 🏭 Produção
        "production.ProductionOrder": "fas fa-industry",
        "production.ProductionStep": "fas fa-tasks",
        "production.ProductionBatch": "fas fa-layer-group",
        "production.IntermediateProduct": "fas fa-box-open",

        # 📦 Estoque
        "stock.StockLocation": "fas fa-warehouse",
        "stock.StockItem": "fas fa-cubes",
        "stock.StockMovement": "fas fa-exchange-alt",
        "stock.StockThreshold": "fas fa-thermometer-half",
    },

    # Menu superior customizado
    "topmenu_links": [
        {"name": "Painel", "url": "admin:index", "icon": "fas fa-tachometer-alt"},

        {"name": "Produtos", "app": "cakes", "icon": "fas fa-birthday-cake"},
        {"name": "Catálogo", "app": "catalog", "icon": "fas fa-tags"},

        {
            "app": "order",
            "name": "Pedidos",
            "icon": "fas fa-shopping-basket",
            "children": [
                {"model": "order.order", "name": "Pedidos"},
                {"model": "order.orderstatushistory", "name": "Histórico de Status"},
            ],
        },

        {
            "app": "production",
            "name": "Produção",
            "icon": "fas fa-industry",
            "children": [
                {"model": "production.productionorder", "name": "Ordens"},
                {"model": "production.productionstep", "name": "Etapas"},
                {"model": "production.productionbatch", "name": "Lotes"},
                {"model": "production.intermediateproduct", "name": "Intermediários"},
            ],
        },

        {"name": "Estoque", "app": "stock", "icon": "fas fa-warehouse"},
        {"name": "Suprimentos", "app": "supplies", "icon": "fas fa-boxes"},

        {"name": "Fornecedores","app": "suppliers","icon": "fas fa-truck-loading"},

        {
            "app": "customers",
            "name": "Clientes",
            "icon": "fas fa-user-friends",
            "children": [
                {"model": "customers.customer", "name": "Lista de Clientes"},
            ],
        },

        {
            "name": "Usuários",
            "icon": "fas fa-users",
            "children": [
                {"model": "auth.user", "name": "Usuários"},
                {"model": "auth.group", "name": "Grupos"},
            ],
        },
    ],
}

#JAZZMIN_UI_TWEAKS = {
#     "theme": "litera",
#}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": True,
    "brand_small_text": False,
    "brand_colour": False,
    "accent": "accent-primary",
    "navbar": "navbar-white navbar-light",
    "no_navbar_border": False,
    "navbar_fixed": False,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": False,
    "sidebar": "sidebar-dark-primary",
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": False,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,
    "theme": "litera",
    "dark_mode_theme": None,
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success"
    }
}


MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
