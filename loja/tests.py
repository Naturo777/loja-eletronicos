from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone

from assistente.responder import _pedido_texto
from loja import correios, servicos
from loja.models import EventoRastreio, Pedido

CRED = dict(CORREIOS_USUARIO="nexo", CORREIOS_CODIGO_ACESSO="segredo", CORREIOS_CARTAO_POSTAGEM="0076543210",
            CORREIOS_API_URL="https://api.teste")
CODIGO = "AB123456785BR"


def resposta(status=200, dados=None):
    r = mock.Mock(status_code=status)
    r.json.return_value = dados or {}
    return r


def ev(codigo, tipo, descricao, quando, cidade="Rio de Janeiro", uf="RJ"):
    return {"codigo": codigo, "tipo": tipo, "descricao": descricao, "dtHrCriado": quando,
            "unidade": {"endereco": {"cidade": cidade, "uf": uf}}}


TOKEN = resposta(200, {"token": "tok", "expiraEm": "2099-01-01T00:00:00"})
POSTADO = ev("PO", "01", "Objeto postado", "2026-12-10T10:00:00")
TRANSITO = ev("RO", "01", "Objeto em transferência - por favor aguarde", "2026-12-11T08:00:00", "Cajamar", "SP")
ENTREGUE = ev("BDE", "01", "Objeto entregue ao destinatário", "2026-12-12T15:30:00", "Niterói", "RJ")


def rastro(*eventos):
    return resposta(200, {"objetos": [{"codObjeto": CODIGO, "eventos": list(reversed(eventos))}]})


@override_settings(**CRED)
class CorreiosTests(TestCase):
    def setUp(self):
        cache.clear()
        self.pedido = Pedido.objects.create(
            codigo="PED-ABC123", cliente_nome="Ana", email="ana@ex.com", telefone="21999999999",
            endereco="Rua A, 1", cidade="Niterói", uf="RJ", status="enviado", transportadora="Correios",
            codigo_rastreio=CODIGO, previsao_entrega=timezone.localdate() + timedelta(days=3),
            criado_em=timezone.now(), frete=Decimal("0"),
        )

    @mock.patch("loja.correios.requests.get")
    @mock.patch("loja.correios.requests.post", return_value=TOKEN)
    def test_avanca_para_transito_e_grava_eventos(self, post, get):
        get.return_value = rastro(POSTADO, TRANSITO)
        self.assertEqual(servicos.sincronizar_correios(self.pedido), 2)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.status, "transito")
        self.assertEqual(EventoRastreio.objects.first().local, "Cajamar/SP")
        # autenticação por cartão de postagem com Basic auth
        self.assertTrue(post.call_args.args[0].endswith("/token/v1/autentica/cartaopostagem"))
        self.assertEqual(post.call_args.kwargs["auth"], ("nexo", "segredo"))
        self.assertIn(f"/srorastro/v1/objetos/{CODIGO}", get.call_args.args[0])

    @mock.patch("loja.correios.requests.get")
    @mock.patch("loja.correios.requests.post", return_value=TOKEN)
    def test_entrega_marca_data_e_nao_duplica(self, post, get):
        get.return_value = rastro(POSTADO, TRANSITO, ENTREGUE)
        servicos.sincronizar_correios(self.pedido)
        self.assertEqual(servicos.sincronizar_correios(self.pedido, forcar=True), 0)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.status, "entregue")
        self.assertEqual(str(self.pedido.entregue_em), "2026-12-12")
        self.assertEqual(EventoRastreio.objects.count(), 3)
        self.assertEqual(post.call_count, 1)  # token reaproveitado do cache

    @mock.patch("loja.correios.requests.get")
    @mock.patch("loja.correios.requests.post", return_value=TOKEN)
    def test_nao_volta_status_e_respeita_intervalo(self, post, get):
        self.pedido.status = "transito"
        self.pedido.save()
        get.return_value = rastro(POSTADO)
        servicos.sincronizar_correios(self.pedido)
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.status, "transito")
        servicos.sincronizar_correios(self.pedido)  # dentro do intervalo: não consulta
        self.assertEqual(get.call_count, 1)

    @mock.patch("loja.correios.requests.get")
    @mock.patch("loja.correios.requests.post", return_value=TOKEN)
    def test_renova_token_vencido(self, post, get):
        get.side_effect = [resposta(401), rastro(POSTADO)]
        servicos.sincronizar_correios(self.pedido)
        self.assertEqual(post.call_count, 2)
        self.assertEqual(EventoRastreio.objects.count(), 1)

    @mock.patch("loja.correios.requests.post", return_value=resposta(401))
    def test_falha_na_pagina_do_cliente_nao_quebra(self, post):
        r = self.client.get("/rastrear/", {"codigo": "PED-ABC123", "email": "ana@ex.com"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "PED-ABC123")

    @mock.patch("loja.correios.requests.get")
    @mock.patch("loja.correios.requests.post", return_value=TOKEN)
    def test_paginas_e_lumi_mostram_movimentacao(self, post, get):
        get.return_value = rastro(POSTADO, TRANSITO)
        r = self.client.get("/rastrear/", {"codigo": "PED-ABC123", "email": "ana@ex.com"})
        self.assertContains(r, "Objeto em transferência")
        r = self.client.get("/oficina/rastreio/", {"codigo": "PED-ABC123", "email": "ana@ex.com"})
        self.assertContains(r, "Registro dos Correios")
        texto, _ = _pedido_texto("PED-ABC123")
        self.assertIn("Última atualização dos Correios", texto)
        self.assertIn("Cajamar/SP", texto)

    @mock.patch("loja.correios.requests.get")
    def test_ignora_outras_transportadoras_e_codigo_invalido(self, get):
        self.pedido.transportadora = "Jadlog"
        self.assertEqual(servicos.sincronizar_correios(self.pedido), 0)
        self.pedido.transportadora, self.pedido.codigo_rastreio = "Correios", "AB123456789BR"  # dígito verificador errado
        self.assertEqual(servicos.sincronizar_correios(self.pedido), 0)
        get.assert_not_called()

    @mock.patch("loja.correios.requests.get")
    @mock.patch("loja.correios.requests.post", return_value=TOKEN)
    def test_botao_do_painel(self, post, get):
        get.return_value = rastro(POSTADO, TRANSITO, ENTREGUE)
        get_user_model().objects.create_user("equipe", password="x", is_staff=True)
        self.client.login(username="equipe", password="x")
        r = self.client.get("/painel/entregas/")
        self.assertContains(r, "Consultar Correios")
        self.client.post(f"/painel/entregas/{self.pedido.id}/correios/")
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.status, "entregue")

    @override_settings(CORREIOS_USUARIO="")
    @mock.patch("loja.correios.requests.get")
    def test_sem_credenciais_fica_manual(self, get):
        self.assertFalse(correios.ativo())
        self.assertEqual(servicos.sincronizar_correios(self.pedido), 0)
        get.assert_not_called()


class CodigoTests(TestCase):
    def test_digito_verificador(self):
        self.assertTrue(correios.codigo_valido("ab123456785br"))
        self.assertFalse(correios.codigo_valido("AB123456789BR"))
        self.assertFalse(correios.codigo_valido("PED-ABC123"))
