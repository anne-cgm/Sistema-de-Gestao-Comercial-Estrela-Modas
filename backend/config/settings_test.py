# Configurações de teste do Django

from .settings import *

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Nos testes, não exigir o manifesto de arquivos estáticos.
STORAGES = {
    **STORAGES,
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

# Desliga o APM nos testes, independentemente das variáveis de ambiente
ELASTIC_APM = {
    **ELASTIC_APM,
    'ENABLED': False,
}
