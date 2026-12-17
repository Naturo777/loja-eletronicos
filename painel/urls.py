from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "painel"
urlpatterns = [
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    path("sair/", auth_views.LogoutView.as_view(next_page="painel:entrar"), name="sair"),
    path("", views.visao_geral, name="visao_geral"),
    path("mercadoria/", views.mercadoria_view, name="mercadoria"),
    path("mercadoria/<int:produto_id>/", views.mercadoria_view, name="mercadoria_produto"),
    path("mercadoria/<int:produto_id>/velas.json", views.api_velas, name="api_velas"),
    path("mercadoria/<int:produto_id>/estoque/", views.repor_estoque, name="repor_estoque"),
    path("entregas/", views.entregas, name="entregas"),
    path("entregas/<int:pedido_id>/", views.atualizar_entrega, name="atualizar_entrega"),
    path("entregas/<int:pedido_id>/correios/", views.consultar_correios, name="consultar_correios"),
    path("avaliacoes/", views.avaliacoes, name="avaliacoes"),
    path("avaliacoes/<int:avaliacao_id>/moderar/", views.moderar_avaliacao, name="moderar_avaliacao"),
    path("feedback/<int:feedback_id>/responder/", views.responder_feedback, name="responder_feedback"),
    path("atendimento/", views.atendimento, name="atendimento"),
    path("planilha/", views.baixar_planilha, name="planilha"),
]
