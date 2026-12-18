import json
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone

from aplicativo.models import InscricaoPush
from loja.models import Pedido, Produto

VAPID = dict(VAPID_PUBLIC_KEY="BPublica", VAPID_PRIVATE_KEY="privada", VAPID_CONTATO="loja@nexo.example")
SUB = {"endpoint": "https://push.exemplo.com/abc", "keys": {"p256dh": "chave", "auth": "segredo"}}


def novo_pedido(**extra):
    dados = dict(codigo="PED-APP001", cliente_nome="Júlia", email="julia@ex.com", telefone="31999999999",
                 endereco="Rua A, 1", cidade="Belo Horizonte", uf="MG", status="pago",
                 previsao_entrega=timezone.localdate() + timedelta(days=5), criado_em=timezone.now(), frete=Decimal("0"))
    dados.update(extra)
    return Pedido.objects.create(**dados)


def post_json(client, url, dados):
    return client.post(url, json.dumps(dados), content_type="application/json")


class PwaTests(TestCase):
    def test_manifest_instalavel(self):
        r = self.client.get("/manifest.webmanifest")
        self.assertEqual(r["Content-Type"], "application/manifest+json")
        m = r.json()
        self.assertEqual(m["display"], "standalone")
        self.assertTrue(m["start_url"].startswith("/oficina/"))
        tamanhos = {i["sizes"] for i in m["icons"]}
        self.assertTrue({"192x192", "512x512"} <= tamanhos)
        self.assertTrue(any(i.get("purpose") == "maskable" for i in m["icons"]))

    def test_service_worker_na_raiz(self):
        r = self.client.get("/sw.js")
        self.assertEqual(r["Service-Worker-Allowed"], "/")
        self.assertIn("text/javascript", r["Content-Type"])
        self.assertContains(r, "showNotification")
        self.assertContains(r, "/app/offline/")

    def test_paginas_ligam_o_app(self):
        call_command("popular_loja", "--limpar", verbosity=0, stdout=open("/dev/null", "w"))
        for url in ["/oficina/", "/oficina/rastreio/", "/", "/app/offline/"]:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, url)
            self.assertContains(r, 'rel="manifest"', msg_prefix=url)
        self.assertContains(self.client.get("/oficina/"), 'class="app-nav"')


class FluxoCakeTests(TestCase):
    """A entrega só entra depois da confirmação: o estado escolhido com a Lumi chega ao checkout."""

    def setUp(self):
        call_command("popular_loja", "--limpar", verbosity=0, stdout=open("/dev/null", "w"))
        self.produto = Produto.objects.filter(ativo=True, estoque__gt=0).first()

    def test_estado_combinado_vai_para_o_checkout(self):
        r = post_json(self.client, "/oficina/carrinho/", {"uf": "MG", "itens": [{"id": self.produto.id, "quantidade": 1}]})
        self.assertEqual(r.status_code, 200)
        checkout = self.client.get(r.json()["checkout"])
        self.assertContains(checkout, '<option value="MG" selected>')

    def test_estado_invalido_e_ignorado(self):
        post_json(self.client, "/oficina/carrinho/", {"uf": "XX", "itens": [{"id": self.produto.id, "quantidade": 1}]})
        self.assertNotIn("checkout_uf", self.client.session)


class MeusPedidosTests(TestCase):
    def setUp(self):
        self.pedido = novo_pedido()

    def test_so_devolve_pedido_com_email_certo(self):
        r = post_json(self.client, "/app/pedidos/", {"pedidos": [
            {"codigo": "PED-APP001", "email": "julia@ex.com"},
            {"codigo": "PED-APP001", "email": "outra@ex.com"},
            {"codigo": "PED-NAOEXI", "email": "julia@ex.com"},
        ]})
        dados = r.json()["pedidos"]
        self.assertEqual([p["codigo"] for p in dados], ["PED-APP001"])
        self.assertEqual(dados[0]["status_texto"], "Pagamento confirmado")

    def test_json_invalido(self):
        r = self.client.post("/app/pedidos/", "{", content_type="application/json")
        self.assertEqual(r.status_code, 400)


@override_settings(**VAPID)
class PushTests(TestCase):
    def setUp(self):
        self.pedido = novo_pedido()

    def inscrever(self, email="julia@ex.com"):
        return post_json(self.client, "/app/push/inscrever/",
                         {"inscricao": SUB, "pedidos": [{"codigo": "PED-APP001", "email": email}]})

    def test_chave_publica(self):
        self.assertEqual(self.client.get("/app/push/chave/").json(), {"ativo": True, "chave": "BPublica"})

    def test_inscricao_exige_email_do_pedido(self):
        self.assertEqual(self.inscrever("intruso@ex.com").status_code, 404)
        self.assertEqual(self.inscrever().status_code, 200)
        self.assertEqual(list(InscricaoPush.objects.get().pedidos.all()), [self.pedido])

    def test_endpoint_precisa_ser_https(self):
        r = post_json(self.client, "/app/push/inscrever/", {
            "inscricao": {**SUB, "endpoint": "http://inseguro"}, "pedidos": [{"codigo": "PED-APP001", "email": "julia@ex.com"}]})
        self.assertEqual(r.status_code, 400)

    @mock.patch("pywebpush.webpush")
    def test_avisa_quando_o_status_muda(self, webpush):
        self.inscrever()
        with self.captureOnCommitCallbacks(execute=True):
            self.pedido.status = "enviado"
            self.pedido.save()
        webpush.assert_called_once()
        dados = json.loads(webpush.call_args.kwargs["data"])
        self.assertEqual(dados["titulo"], "Saiu na van da Nexo")
        self.assertIn("PED-APP001", dados["url"])
        self.assertEqual(webpush.call_args.kwargs["vapid_claims"], {"sub": "mailto:loja@nexo.example"})

    @mock.patch("pywebpush.webpush")
    def test_nao_avisa_sem_mudanca(self, webpush):
        self.inscrever()
        with self.captureOnCommitCallbacks(execute=True):
            self.pedido.cidade = "Contagem"
            self.pedido.save()
        webpush.assert_not_called()

    def test_aparelho_que_saiu_e_removido(self):
        from pywebpush import WebPushException

        self.inscrever()
        erro = WebPushException("sumiu", response=mock.Mock(status_code=410))
        with mock.patch("pywebpush.webpush", side_effect=erro), self.captureOnCommitCallbacks(execute=True):
            self.pedido.status = "separacao"
            self.pedido.save()
        self.assertFalse(InscricaoPush.objects.exists())

    def test_cancelar_um_pedido(self):
        self.inscrever()
        post_json(self.client, "/app/push/cancelar/", {"endpoint": SUB["endpoint"], "codigos": ["PED-APP001"]})
        self.assertFalse(InscricaoPush.objects.exists())

    @override_settings(VAPID_PRIVATE_KEY="")
    def test_desligado_sem_chaves(self):
        self.assertFalse(self.client.get("/app/push/chave/").json()["ativo"])
        self.assertEqual(self.inscrever().status_code, 503)
