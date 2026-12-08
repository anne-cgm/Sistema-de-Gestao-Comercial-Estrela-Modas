from django.urls import path

from . import views


urlpatterns = [
    path('vendas/nova/', views.nova_venda, name='nova_venda'),
    path('api/clientes/buscar/', views.buscar_clientes, name='api_buscar_clientes'),
    path('api/produtos/buscar/', views.buscar_produtos, name='api_buscar_produtos'),
]
