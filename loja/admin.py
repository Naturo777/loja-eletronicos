from django.contrib import admin
from django.utils.html import format_html

from .models import Avaliacao, Categoria, Despesa, EventoRastreio, Feedback, ItemPedido, MovimentoEstoque, Pedido, Produto


@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ("sku", "nome", "categoria", "preco_custo", "preco_venda", "estoque", "estoque_minimo", "ativo")
    list_filter = ("categoria", "ativo", "destaque")
    search_fields = ("nome", "sku")
    prepopulated_fields = {"slug": ("nome",)}
    readonly_fields = ("previa",)

    @admin.display(description="Imagem atual")
    def previa(self, obj):
        if not obj.pk:
            return "-"
        return format_html('<img src="{}" style="width:240px;border-radius:12px;background:#1a1724">', obj.imagem_url)


class ItemInline(admin.TabularInline):
    model = ItemPedido
    extra = 0


class EventoRastreioInline(admin.TabularInline):
    model = EventoRastreio
    extra = 0
    readonly_fields = ("data_hora", "codigo", "tipo", "descricao", "detalhe", "local")
    can_delete = False


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "cliente_nome", "cidade", "uf", "status", "canal", "criado_em")
    list_filter = ("status", "canal", "uf")
    search_fields = ("codigo", "cliente_nome", "email")
    inlines = [ItemInline, EventoRastreioInline]


admin.site.register([Categoria, Avaliacao, Feedback, Despesa, MovimentoEstoque])
admin.site.site_header = "Nexo Eletrônicos · Administração"
