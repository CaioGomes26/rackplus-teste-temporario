from core.settings_base import *

SECRET_KEY = 'django-insecure-kag5hq%@!c9vj%mqlg9)!_u@%*_yb36vkz-64gpth(-oxf@3$u'

DEBUG = True

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
