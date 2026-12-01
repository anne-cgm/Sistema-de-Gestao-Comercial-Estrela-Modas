from django.urls import path

from . import api, views


urlpatterns = [
    path('api/clientes/', api.api_clientes, name='api_clientes'),
    path('api/clientes/<int:pk>/', api.api_cliente_detalhe, name='api_cliente_detalhe'),
    path('api/clientes/<int:pk>/credito/', api.api_credito_cliente, name='api_credito_cliente'),
    path('api/debitos/', api.api_debitos, name='api_debitos'),
    path('api/debitos/<int:pk>/pagamentos/', api.api_debito_pagamentos, name='api_debito_pagamentos'),
    path('clientes/', views.clientes, name='clientes'),
    path('clientes/<int:pk>/', views.cliente_detalhes, name='cliente_detalhes'),
    path('clientes/<int:pk>/excluir/', views.excluir_cliente, name='excluir_cliente'),
    path('clientes/novo/', views.novo_cliente, name='novo_cliente'),
    path('debitos/', views.debitos, name='debitos'),
]
