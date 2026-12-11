# Configurações de teste do Django

from .settings import *

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Configurações de armazenamento para testes
STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.InMemoryStorage',
    },
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

# Desliga o APM nos testes, independentemente das variáveis de ambiente
ELASTIC_APM = {
    **ELASTIC_APM,
    'ENABLED': False,
}
