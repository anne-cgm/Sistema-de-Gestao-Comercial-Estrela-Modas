from django.urls import path

from . import views


urlpatterns = [
    path('produtos/', views.produtos, name='produtos'),
    path('produtos/novo/', views.novo_produto, name='novo_produto'),
    path('produtos/<int:produto_id>/', views.produto_detalhes, name='produto_detalhes'),
    path('<int:produto_id>/remover/', views.remover_produto, name='remover_produto'),
]