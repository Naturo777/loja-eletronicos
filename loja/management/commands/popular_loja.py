"""Popula a loja com catálogo, 6 meses de vendas, reposições, despesas, avaliações e feedbacks.

Os dados são fictícios e gerados com semente fixa, para o portfólio sempre mostrar o mesmo cenário.
Uso: python manage.py popular_loja [--limpar]
"""
import os
import random
import secrets
from datetime import datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from loja.models import (Avaliacao, Categoria, Despesa, Feedback, ItemPedido, MovimentoEstoque, Pedido,
                         Produto)
from loja.servicos import calcular_frete

D = Decimal
CATEGORIAS = [
    ("Smartphones", "smartphone"), ("Notebooks", "notebook"), ("Tablets", "tablet"), ("Áudio", "audio"),
    ("Smart TVs", "tv"), ("Games", "game"), ("Wearables", "relogio"), ("Acessórios", "acessorio"),
]
# nome, categoria, custo, venda, estoque inicial, mínimo, destaque, popularidade
PRODUTOS = [
    ("Smartphone Orion S12 128 GB", "Smartphones", 1290, 1899, 40, 8, True, 9),
    ("Smartphone Orion S12 Pro 256 GB", "Smartphones", 2150, 3199, 25, 6, True, 6),
    ("Smartphone Vela A5 64 GB", "Smartphones", 620, 999, 60, 10, False, 10),
    ("Smartphone Kairo X Fold", "Smartphones", 5200, 7499, 8, 3, False, 1),
    ("Notebook Atlas 14 Core i5 16 GB", "Notebooks", 2700, 3899, 20, 5, True, 5),
    ("Notebook Atlas 16 Ryzen 7 32 GB", "Notebooks", 4300, 5999, 12, 4, False, 3),
    ("Notebook Pena Air 13 8 GB", "Notebooks", 1850, 2699, 18, 5, False, 4),
    ("Tablet Lume Tab 11 128 GB", "Tablets", 980, 1499, 22, 5, True, 5),
    ("Tablet Lume Tab Kids 8", "Tablets", 390, 649, 30, 6, False, 4),
    ("Fone Eco Buds Pro com cancelamento de ruído", "Áudio", 210, 399, 80, 15, True, 10),
    ("Headphone Eco Studio 700", "Áudio", 480, 849, 25, 6, False, 4),
    ("Caixa de som Pulse Go à prova d'água", "Áudio", 160, 299, 45, 10, False, 7),
    ("Soundbar Pulse Cinema 2.1", "Áudio", 620, 1099, 14, 4, False, 2),
    ("Smart TV Horizon 50\" 4K", "Smart TVs", 1750, 2599, 15, 4, True, 4),
    ("Smart TV Horizon 65\" QLED", "Smart TVs", 3400, 4799, 7, 3, False, 2),
    ("Console Nebula One 1 TB", "Games", 2900, 3999, 10, 4, True, 4),
    ("Controle sem fio Nebula", "Games", 180, 349, 40, 10, False, 6),
    ("Headset gamer Raio 7.1", "Games", 150, 299, 35, 8, False, 5),
    ("Smartwatch Pulso Fit 3", "Wearables", 320, 599, 35, 8, True, 6),
    ("Pulseira inteligente Pulso Band", "Wearables", 95, 189, 50, 10, False, 6),
    ("Carregador turbo USB-C 65 W", "Acessórios", 55, 129, 120, 20, False, 9),
    ("Power bank 20.000 mAh", "Acessórios", 75, 169, 70, 15, False, 7),
    ("Cabo USB-C trançado 2 m", "Acessórios", 12, 49, 200, 30, False, 8),
    ("Mouse sem fio Silencio", "Acessórios", 38, 89, 90, 15, False, 6),
    ("Teclado mecânico Tecla K2", "Acessórios", 160, 329, 30, 8, False, 3),
    ("Webcam Visio Full HD", "Acessórios", 110, 229, 25, 6, False, 3),
]
DESCRICOES = {
    "Smartphones": "Tela AMOLED, câmera tripla com modo noturno e bateria para o dia todo. Acompanha carregador e capa.",
    "Notebooks": "Leve, com SSD rápido, tela Full HD antirreflexo e bateria de longa duração para estudo e trabalho.",
    "Tablets": "Tela ampla para estudar, assistir e desenhar, com bateria de longa duração e som estéreo.",
    "Áudio": "Som limpo com graves encorpados, conexão Bluetooth estável e bateria de longa duração.",
    "Smart TVs": "Imagem 4K com HDR, apps de streaming já instalados e comando por voz.",
    "Games": "Desempenho de nova geração para jogar com baixa latência e muita imersão.",
    "Wearables": "Monitora passos, sono e batimentos, com notificações do celular no pulso.",
    "Acessórios": "Acessório essencial com acabamento resistente e garantia de 12 meses.",
}
NOMES = ("Ana Souza, Bruno Lima, Carla Mendes, Diego Rocha, Elisa Prado, Felipe Nunes, Gabriela Reis, Henrique Alves, "
         "Isabela Costa, João Pedro Dias, Karina Melo, Lucas Teixeira, Mariana Lopes, Natália Freitas, Otávio Ramos, "
         "Paula Moreira, Rafael Cardoso, Sabrina Pinto, Thiago Barros, Vanessa Duarte").split(", ")
CIDADES = [("Rio de Janeiro", "RJ", 30), ("Niterói", "RJ", 8), ("Belford Roxo", "RJ", 5), ("Duque de Caxias", "RJ", 6),
           ("São Paulo", "SP", 18), ("Campinas", "SP", 5), ("Belo Horizonte", "MG", 8), ("Vitória", "ES", 4),
           ("Salvador", "BA", 5), ("Recife", "PE", 4), ("Curitiba", "PR", 4), ("Porto Alegre", "RS", 3)]
COMENTARIOS = {
    5: ["Excelente! Chegou antes do prazo e funciona perfeitamente.", "Superou minhas expectativas, recomendo.",
        "Ótimo custo-benefício, bem embalado.", "Produto de qualidade, atendimento nota 10."],
    4: ["Muito bom, só a entrega demorou um pouco.", "Gostei bastante, bateria dura bem.",
        "Bom produto, faltou um manual em português mais completo."],
    3: ["Cumpre o que promete, mas esperava um acabamento melhor.", "Razoável pelo preço."],
    2: ["Veio com a caixa amassada, mas o produto funciona.", "A bateria dura menos do que o anunciado."],
    1: ["Precisei acionar a garantia na primeira semana."],
}
FEEDBACKS = [
    ("elogio", 5, "A assistente virtual tirou minha dúvida sobre frete na hora. Compra muito tranquila!"),
    ("elogio", 5, "Entrega rápida e o rastreio pelo site é bem claro. Voltarei a comprar."),
    ("elogio", 4, "Site fácil de usar no celular, consegui comparar os produtos rapidinho."),
    ("sugestao", 4, "Seria ótimo ter a opção de retirar na loja."),
    ("sugestao", 3, "Poderiam mostrar fotos reais dos produtos e vídeos de demonstração."),
    ("reclamacao", 2, "Meu pedido atrasou dois dias e não recebi aviso por e-mail."),
    ("elogio", 5, "Atendimento pelo WhatsApp foi rápido e resolveu minha troca sem complicação."),
]
ETAPAS = ["pago", "separacao", "enviado", "transito", "entregue"]
TRANSPORTADORAS = ["Correios", "Jadlog", "Loggi"]


class Command(BaseCommand):
    help = "Cria dados de demonstração da loja (catálogo, vendas, estoque, despesas, avaliações) e o administrador."

    def add_arguments(self, parser):
        parser.add_argument("--limpar", action="store_true", help="Apaga os dados da loja antes de popular")
        parser.add_argument("--dias", type=int, default=365)

    @transaction.atomic
    def handle(self, *args, limpar=False, dias=365, **opts):
        rnd = random.Random(42)
        if limpar:
            for m in (ItemPedido, Pedido, MovimentoEstoque, Avaliacao, Feedback, Despesa, Produto, Categoria):
                m.objects.all().delete()
        if Produto.objects.exists():
            self.stdout.write("A loja já tem dados. Use --limpar para recriar.")
            self._admin()
            return

        cats = {n: Categoria.objects.create(nome=n, slug=slugify(n), icone=ic) for n, ic in CATEGORIAS}
        produtos = []
        for i, (nome, cat, custo, venda, est, minimo, dest, pop) in enumerate(PRODUTOS, start=1):
            p = Produto.objects.create(
                categoria=cats[cat], nome=nome, slug=slugify(nome)[:50], sku=f"NX-{i:04d}",
                descricao=DESCRICOES[cat], preco_custo=D(custo), preco_venda=D(venda) - D("0.10"),
                estoque=0, estoque_minimo=minimo, destaque=dest)
            p._pop, p._lote = pop, est
            produtos.append(p)

        agora = timezone.localtime()
        inicio = (agora - timedelta(days=dias)).date()
        tz = timezone.get_current_timezone()

        def momento(dia, h0=8, h1=22):
            return timezone.make_aware(datetime.combine(dia, time(rnd.randint(h0, h1 - 1), rnd.randint(0, 59))), tz)

        def mover(p, tipo, qtd, motivo, quando):
            p.estoque += qtd if tipo == "entrada" else -qtd
            MovimentoEstoque.objects.create(produto=p, tipo=tipo, quantidade=qtd, saldo_apos=p.estoque,
                                            motivo=motivo, criado_em=quando)

        for p in produtos:  # estoque inicial
            mover(p, "entrada", p._lote, "Estoque inicial", momento(inicio, 7, 8))

        pesos = [p._pop for p in produtos]
        n_pedido = 0
        receita_mes = {}
        for d in range(dias + 1):
            dia = inicio + timedelta(days=d)
            mes = dia.month
            sazonal = {11: 1.6, 12: 1.9, 1: 0.8, 2: 0.75}.get(mes, 1.0)
            fds = 1.25 if dia.weekday() >= 5 else 1.0
            # Um mês fraco (fevereiro) dá déficit; Black Friday e Natal dão lucro alto.
            n = max(0, int(rnd.gauss(3.6 * sazonal * fds, 1.6)))
            for _ in range(n):
                quando = momento(dia)
                if quando > timezone.now():
                    continue
                escolhidos = {}
                for _ in range(rnd.choices([1, 2, 3], [70, 22, 8])[0]):
                    p = rnd.choices(produtos, pesos)[0]
                    escolhidos[p] = escolhidos.get(p, 0) + rnd.choices([1, 2], [88, 12])[0]
                escolhidos = {p: q for p, q in escolhidos.items() if p.estoque >= q}
                if not escolhidos:
                    continue
                cidade, uf, _ = rnd.choices(CIDADES, [c[2] for c in CIDADES])[0]
                nome = rnd.choice(NOMES)
                subtotal = sum(p.preco_venda * q for p, q in escolhidos.items())
                frete = calcular_frete(uf, subtotal)
                idade = (agora.date() - dia).days
                if rnd.random() < 0.03:
                    status, prazo = "cancelado", 7
                else:
                    prazo = rnd.choice([5, 6, 7])
                    frac = idade / prazo
                    status = ("pago" if frac < 0.15 else "separacao" if frac < 0.35 else "enviado" if frac < 0.6
                              else "transito" if frac < 1 else "entregue")
                    if status == "entregue" and idade <= 12 and rnd.random() < 0.08:
                        status = "transito"  # alguns atrasos reais para o painel de entregas
                n_pedido += 1
                prev = dia + timedelta(days=prazo if status != "cancelado" else 7)
                ped = Pedido.objects.create(
                    codigo=f"PED-{(n_pedido * 7919 + 40961) % 16**6:06X}",
                    cliente_nome=nome, email=slugify(nome).replace("-", ".") + "@exemplo.com",
                    telefone=f"(21) 9{rnd.randint(1000, 9999)}-{rnd.randint(1000, 9999)}",
                    endereco=f"Rua das Flores, {rnd.randint(10, 999)}", cidade=cidade, uf=uf,
                    frete=frete, custo_frete=((frete or D("22.00")) * D("0.85")).quantize(D("0.01")),
                    status=status, canal=rnd.choices(["site", "whatsapp"], [82, 18])[0], criado_em=quando,
                    previsao_entrega=prev,
                    transportadora=rnd.choice(TRANSPORTADORAS) if status in ("enviado", "transito", "entregue") else "",
                    codigo_rastreio=f"BR{rnd.randint(10**8, 10**9 - 1)}NX" if status in ("enviado", "transito", "entregue") else "",
                    entregue_em=(prev - timedelta(days=rnd.choice([0, 0, 1, 2, -1]))) if status == "entregue" else None,
                )
                if ped.entregue_em and ped.entregue_em > agora.date():
                    ped.entregue_em = agora.date()
                    ped.save(update_fields=["entregue_em"])
                if status != "cancelado":
                    receita_mes[dia.strftime("%Y-%m")] = receita_mes.get(dia.strftime("%Y-%m"), 0) + float(subtotal)
                for p, q in escolhidos.items():
                    ItemPedido.objects.create(pedido=ped, produto=p, quantidade=q,
                                              preco_unitario=p.preco_venda, custo_unitario=p.preco_custo)
                    mover(p, "saida", q, f"Venda {ped.codigo}", quando)
                    if status == "cancelado":
                        mover(p, "entrada", q, f"Cancelamento {ped.codigo}", quando + timedelta(hours=3))
            # Reposição: o comprador repõe quando o estoque cai abaixo do mínimo (com atraso de fornecedor),
            # e deixa alguns itens zerarem perto do fim, para o painel mostrar alertas reais.
            for p in produtos:
                fim_proximo = (agora.date() - dia).days < 12
                if p.estoque <= p.estoque_minimo and rnd.random() < (0.15 if fim_proximo else 0.45):
                    mover(p, "entrada", int(p._lote * rnd.uniform(0.8, 1.3)), "Reposição de fornecedor", momento(dia, 9, 11))

        for p in produtos:
            p.save(update_fields=["estoque"])

        # Despesas fixas e variáveis (sem elas não há déficit em mês fraco)
        mes_atual = inicio.replace(day=1)
        while mes_atual <= agora.date():
            for desc, cat, valor in [("Aluguel do galpão", "aluguel", 9000), ("Folha de pagamento", "pessoal", 30500),
                                     ("Plataforma, hospedagem e ERP", "plataforma", 2400)]:
                Despesa.objects.create(descricao=desc, categoria=cat, valor=D(valor), data=mes_atual.replace(day=5))
            mkt = {11: 16000, 12: 13000, 1: 9000, 2: 11000}.get(mes_atual.month, 8000)
            Despesa.objects.create(descricao="Anúncios e marketing digital", categoria="marketing",
                                   valor=D(mkt + rnd.randint(-400, 400)), data=mes_atual.replace(day=10))
            Despesa.objects.create(descricao="Impostos sobre vendas (Simples Nacional)", categoria="impostos",
                                   valor=D(round(receita_mes.get(mes_atual.strftime("%Y-%m"), 0) * 0.06, 2)), data=mes_atual.replace(day=20))
            if mes_atual.month == 2:
                Despesa.objects.create(descricao="Manutenção da câmara fria e do galpão", categoria="outros",
                                       valor=D(4200), data=mes_atual.replace(day=14))
            mes_atual = (mes_atual + timedelta(days=32)).replace(day=1)
        Despesa.objects.filter(data__gt=agora.date()).delete()

        # Avaliações de quem comprou
        for item in ItemPedido.objects.filter(pedido__status="entregue").select_related("pedido", "produto"):
            if rnd.random() < 0.12:
                nota = rnd.choices([5, 4, 3, 2, 1], [55, 28, 10, 5, 2])[0]
                a = Avaliacao.objects.create(produto=item.produto, nome=item.pedido.cliente_nome.split()[0],
                                             nota=nota, comentario=rnd.choice(COMENTARIOS[nota]))
                Avaliacao.objects.filter(id=a.id).update(
                    criado_em=min(item.pedido.criado_em + timedelta(days=9), agora - timedelta(hours=rnd.randint(1, 20))))
        for i, (tipo, nota, msg) in enumerate(FEEDBACKS):
            nome = NOMES[(i * 3) % len(NOMES)]
            f = Feedback.objects.create(nome=nome, email=slugify(nome).replace("-", ".") + "@exemplo.com",
                                        tipo=tipo, nota=nota, mensagem=msg,
                                        resposta="Obrigado pelo retorno! Já estamos trabalhando nisso." if tipo != "elogio" else "")
            Feedback.objects.filter(id=f.id).update(criado_em=timezone.now() - timedelta(days=3 + i * 6))

        self.stdout.write(self.style.SUCCESS(
            f"{len(produtos)} produtos, {Pedido.objects.count()} pedidos, {Avaliacao.objects.count()} avaliações, "
            f"{Despesa.objects.count()} despesas."))
        self._admin()

    def _admin(self):
        """Cria o administrador. A senha vem de ADMIN_PASSWORD no .env; sem ela, é gerada e gravada no .env."""
        User = get_user_model()
        usuario = os.getenv("ADMIN_USER", "admin")
        if User.objects.filter(username=usuario).exists():
            self.stdout.write(f"Administrador '{usuario}' já existe.")
            return
        senha = os.getenv("ADMIN_PASSWORD")
        if not senha:
            senha = secrets.token_urlsafe(12)
            env = Path(settings.BASE_DIR) / ".env"
            with env.open("a", encoding="utf-8") as f:
                f.write(f"\nADMIN_USER={usuario}\nADMIN_PASSWORD={senha}\n")
            self.stdout.write(f"Senha do administrador gerada e salva em {env.name} (ADMIN_PASSWORD).")
        User.objects.create_superuser(usuario, f"{usuario}@nexo.local", senha)
        self.stdout.write(self.style.SUCCESS(f"Administrador '{usuario}' criado."))
