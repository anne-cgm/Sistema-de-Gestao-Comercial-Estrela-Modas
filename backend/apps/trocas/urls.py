from django.urls import path

from . import views

urlpatterns = [
    path('trocas/', views.trocas, name='trocas'),
    path('trocas/consultar-qr/', views.consultar_peca_qr, name='consultar_peca_qr'),
    path('trocas/cupom/<int:troca_id>/', views.cupom_credito, name='cupom_credito'),
]