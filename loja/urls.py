from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "loja"
urlpatterns = [
    path("", views.home, name="home"),
    path("produtos/", views.catalogo, name="catalogo"),
    path("produtos/categoria/<slug:categoria>/", views.catalogo, name="categoria"),
    path("produto/<slug:slug>/", views.produto, name="produto"),
    path("carrinho/", views.carrinho, name="carrinho"),
    path("carrinho/adicionar/<int:produto_id>/", views.carrinho_adicionar, name="carrinho_adicionar"),
    path("carrinho/atualizar/<int:produto_id>/", views.carrinho_atualizar, name="carrinho_atualizar"),
    path("finalizar/", views.checkout, name="checkout"),
    path("pedido/<str:codigo>/", views.pedido_confirmado, name="pedido_confirmado"),
    path("rastrear/", views.rastrear, name="rastrear"),
    path("avaliacoes/", views.avaliacoes, name="avaliacoes"),
    path("conta/entrar/", views.Entrar.as_view(), name="entrar"),
    path("conta/cadastrar/", views.cadastrar, name="cadastrar"),
    path("conta/sair/", auth_views.LogoutView.as_view(next_page="loja:home"), name="sair"),
    path("conta/", views.minha_conta, name="minha_conta"),
]
