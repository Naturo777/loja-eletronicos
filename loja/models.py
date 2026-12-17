from decimal import Decimal

from django.conf import settings
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Count
from django.templatetags.static import static
from django.urls import reverse


class Categoria(models.Model):
    nome = models.CharField(max_length=60)
    slug = models.SlugField(unique=True)
    icone = models.CharField(max_length=30, help_text="Nome do ícone em static/img/cat/")

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome


class Produto(models.Model):
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="produtos")
    nome = models.CharField(max_length=120)
    slug = models.SlugField(unique=True)
    sku = models.CharField(max_length=20, unique=True)
    descricao = models.TextField()
    preco_custo = models.DecimalField(max_digits=10, decimal_places=2)
    preco_venda = models.DecimalField(max_digits=10, decimal_places=2)
    estoque = models.PositiveIntegerField(default=0)
    estoque_minimo = models.PositiveIntegerField(default=5)
    imagem = models.FileField(
        "foto", upload_to="produtos/", blank=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
        help_text="Opcional. Sem foto, a loja usa a ilustração do produto.")
    destaque = models.BooleanField(default=False)
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def get_absolute_url(self):
        return reverse("loja:produto", args=[self.slug])

    @property
    def imagem_url(self):
        """Foto enviada no admin ou, se não houver, a ilustração gerada do produto."""
        if self.imagem:
            return self.imagem.url
        if (settings.BASE_DIR / "static" / "img" / "produtos" / f"{self.slug}.svg").exists():
            return static(f"img/produtos/{self.slug}.svg")
        return static(f"img/cat/{self.categoria.icone}.svg")

    @property
    def margem(self):
        if not self.preco_venda:
            return Decimal("0")
        return (self.preco_venda - self.preco_custo) / self.preco_venda * 100

    @property
    def situacao_estoque(self):
        if self.estoque == 0:
            return "esgotado"
        if self.estoque <= self.estoque_minimo:
            return "baixo"
        return "ok"

    def resumo_avaliacoes(self):
        r = self.avaliacoes.filter(aprovada=True).aggregate(media=Avg("nota"), total=Count("id"))
        return {"media": round(r["media"] or 0, 1), "total": r["total"]}


class MovimentoEstoque(models.Model):
    """Cada entrada (reposição) ou saída (venda, ajuste) de mercadoria."""

    ENTRADA, SAIDA = "entrada", "saida"
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name="movimentos")
    tipo = models.CharField(max_length=10, choices=[(ENTRADA, "Entrada"), (SAIDA, "Saída")])
    quantidade = models.PositiveIntegerField()
    saldo_apos = models.PositiveIntegerField(help_text="Estoque do produto depois do movimento")
    motivo = models.CharField(max_length=80)
    criado_em = models.DateTimeField()

    class Meta:
        ordering = ["criado_em", "id"]


class Avaliacao(models.Model):
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name="avaliacoes")
    nome = models.CharField(max_length=80)
    nota = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comentario = models.TextField(max_length=1000)
    aprovada = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]


class Feedback(models.Model):
    TIPOS = [("elogio", "Elogio"), ("sugestao", "Sugestão"), ("reclamacao", "Reclamação")]
    nome = models.CharField(max_length=80)
    email = models.EmailField()
    tipo = models.CharField(max_length=12, choices=TIPOS)
    nota = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    mensagem = models.TextField(max_length=2000)
    resposta = models.TextField(blank=True)
    publico = models.BooleanField(default=True, help_text="Mostrar na página de avaliações")
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]


class Pedido(models.Model):
    STATUS = [
        ("pago", "Pagamento confirmado"),
        ("separacao", "Em separação"),
        ("enviado", "Enviado"),
        ("transito", "Em trânsito"),
        ("entregue", "Entregue"),
        ("cancelado", "Cancelado"),
    ]
    codigo = models.CharField(max_length=12, unique=True)
    cliente_nome = models.CharField(max_length=100)
    email = models.EmailField()
    telefone = models.CharField(max_length=20)
    endereco = models.CharField(max_length=200)
    cidade = models.CharField(max_length=80)
    uf = models.CharField(max_length=2)
    frete = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    custo_frete = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    status = models.CharField(max_length=12, choices=STATUS, default="pago")
    transportadora = models.CharField(max_length=40, blank=True)
    codigo_rastreio = models.CharField(max_length=30, blank=True)
    previsao_entrega = models.DateField(null=True, blank=True)
    entregue_em = models.DateField(null=True, blank=True)
    canal = models.CharField(max_length=10, default="site", choices=[("site", "Site"), ("whatsapp", "WhatsApp")])
    rastreio_consultado_em = models.DateTimeField(null=True, blank=True,
                                                  help_text="Última consulta à API dos Correios")
    criado_em = models.DateTimeField()

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return self.codigo

    @property
    def subtotal(self):
        return sum((i.total for i in self.itens.all()), Decimal("0"))

    @property
    def total(self):
        return self.subtotal + self.frete

    @property
    def etapa(self):
        """Posição na linha do tempo de entrega (0 a 4); -1 se cancelado."""
        ordem = ["pago", "separacao", "enviado", "transito", "entregue"]
        return ordem.index(self.status) if self.status in ordem else -1


class EventoRastreio(models.Model):
    """Evento de rastreio vindo da API Rastro dos Correios."""
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="eventos_rastreio")
    codigo = models.CharField(max_length=5)
    tipo = models.CharField(max_length=3)
    descricao = models.CharField(max_length=200)
    detalhe = models.CharField(max_length=200, blank=True)
    local = models.CharField(max_length=120, blank=True)
    data_hora = models.DateTimeField()

    class Meta:
        ordering = ["-data_hora"]
        constraints = [models.UniqueConstraint(fields=["pedido", "codigo", "tipo", "data_hora"],
                                               name="evento_rastreio_unico")]

    def __str__(self):
        return f"{self.pedido.codigo} · {self.descricao}"


class ItemPedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey(Produto, on_delete=models.PROTECT, related_name="itens_vendidos")
    quantidade = models.PositiveIntegerField()
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    custo_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def total(self):
        return self.preco_unitario * self.quantidade


class Despesa(models.Model):
    CATEGORIAS = [
        ("aluguel", "Aluguel"),
        ("pessoal", "Pessoal"),
        ("marketing", "Marketing"),
        ("plataforma", "Plataforma e sistemas"),
        ("impostos", "Impostos"),
        ("outros", "Outros"),
    ]
    descricao = models.CharField(max_length=120)
    categoria = models.CharField(max_length=12, choices=CATEGORIAS)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    data = models.DateField()

    class Meta:
        ordering = ["-data"]
