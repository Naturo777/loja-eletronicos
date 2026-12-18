import json
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from loja.models import Categoria, ItemPedido, Pedido, Produto

from .conversa import CHAVE, encerrar_conversa


class OficinaDaLumiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Categoria.objects.create(nome="Áudio", slug="audio", icone="audio")
        cls.fone = Produto.objects.create(
            categoria=cat, nome="Fone Eco Buds Pro", slug="fone-eco-buds-pro", sku="NX-T1", descricao="Fone",
            preco_custo=Decimal("210"), preco_venda=Decimal("398.90"), estoque=3,
        )
        cls.esgotado = Produto.objects.create(
            categoria=cat, nome="Headphone Eco Studio", slug="headphone-eco-studio", sku="NX-T2", descricao="Fone",
            preco_custo=Decimal("480"), preco_venda=Decimal("848.90"), estoque=0,
        )

    def test_oficina_abre_com_catalogo(self):
        r = self.client.get(reverse("assistente:oficina"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'id="dados-oficina"')
        self.assertContains(r, "Fone Eco Buds Pro")

    def test_confirmar_coloca_itens_no_carrinho(self):
        r = self.client.post(
            reverse("assistente:oficina_carrinho"),
            json.dumps({"itens": [{"id": self.fone.id, "quantidade": 2}]}),
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["checkout"], reverse("loja:checkout"))
        self.assertEqual(self.client.session["carrinho"], {str(self.fone.id): 2})

    def test_quantidade_limitada_ao_estoque(self):
        r = self.client.post(
            reverse("assistente:oficina_carrinho"),
            json.dumps({"itens": [{"id": self.fone.id, "quantidade": 9}, {"id": self.esgotado.id, "quantidade": 1}]}),
            content_type="application/json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.session["carrinho"], {str(self.fone.id): 3})
        self.assertEqual(set(r.json()["faltou"]), {"Fone Eco Buds Pro", "Headphone Eco Studio"})

    def test_pedido_vazio_e_recusado(self):
        r = self.client.post(reverse("assistente:oficina_carrinho"), json.dumps({"itens": []}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_rastreio_mostra_etapas_do_circuito(self):
        agora = timezone.now()
        pedido = Pedido.objects.create(
            codigo="PED-ABC123", cliente_nome="Júlia", email="julia@exemplo.com", telefone="21999999999",
            endereco="Rua A, 1", cidade="Belo Horizonte", uf="MG", status="transito",
            transportadora="Nexo Log", codigo_rastreio="NX1BR", criado_em=agora,
            previsao_entrega=(agora + timedelta(days=5)).date(),
        )
        ItemPedido.objects.create(pedido=pedido, produto=self.fone, quantidade=1,
                                  preco_unitario=self.fone.preco_venda, custo_unitario=self.fone.preco_custo)
        r = self.client.get(reverse("assistente:oficina_rastreio"), {"codigo": "ped-abc123", "email": "JULIA@exemplo.com"})
        self.assertEqual(r.status_code, 200)
        estados = [e["estado"] for e in r.context["etapas"]]
        self.assertEqual(estados, ["feito", "feito", "feito", "atual", "proximo"])
        self.assertEqual([t["estado"] for t in r.context["trilhas"]], ["acesa", "acesa", "acesa", "corrente"])
        self.assertContains(r, 'aria-current="step"')

    def test_rastreio_codigo_errado(self):
        r = self.client.get(reverse("assistente:oficina_rastreio"), {"codigo": "PED-ZZZZZZ", "email": "x@y.com"})
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.context["pedido"])
        self.assertContains(r, "Não encontrei um pedido")


@override_settings(ASSISTENTE_IA=False)
class ConversaEmStandbyTest(TestCase):
    def falar(self, texto):
        return self.client.post(reverse("assistente:chat"), {"mensagem": texto}, content_type="application/json")

    def historico(self):
        return self.client.get(reverse("assistente:historico")).json()["mensagens"]

    def test_sem_conversa_historico_vazio(self):
        self.assertEqual(self.historico(), [])

    def test_conversa_continua_em_outra_pagina(self):
        self.falar("Qual o valor do frete?")
        self.client.get(reverse("loja:catalogo"))  # troca de página
        msgs = self.historico()
        self.assertEqual([m["papel"] for m in msgs], ["cliente", "assistente"])
        self.assertEqual(msgs[0]["texto"], "Qual o valor do frete?")

    def test_conversa_sobrevive_ao_login(self):
        self.falar("Qual o valor do frete?")
        User.objects.create_user("ana", password="senha-de-teste-123")
        self.client.login(username="ana", password="senha-de-teste-123")  # troca a chave da sessão
        self.assertEqual(len(self.historico()), 2)

    def test_reiniciar_apaga_a_conversa(self):
        self.falar("Qual o valor do frete?")
        self.client.post(reverse("assistente:reiniciar"))
        self.assertEqual(self.historico(), [])
        self.falar("Aceitam Pix?")
        self.assertEqual([m["texto"] for m in self.historico()][0], "Aceitam Pix?")

    def test_reiniciar_exige_post(self):
        self.assertEqual(self.client.get(reverse("assistente:reiniciar")).status_code, 405)

    def test_encerrar_conversa_ao_confirmar_pedido(self):
        self.falar("Qual o valor do frete?")
        self.assertIn(CHAVE, self.client.session)
        with mock.patch("loja.views.servicos") as servicos:
            servicos.itens_do_carrinho.return_value = [{"total": 10}]
            servicos.criar_pedido.return_value = mock.Mock(codigo="PED-TESTE1")
            with mock.patch("loja.views.CheckoutForm") as form:
                form.return_value.is_valid.return_value = True
                self.client.post(reverse("loja:checkout"), {})
        self.assertNotIn(CHAVE, self.client.session)
        self.assertEqual(self.historico(), [])

    def test_encerrar_sem_conversa_nao_falha(self):
        encerrar_conversa({})
