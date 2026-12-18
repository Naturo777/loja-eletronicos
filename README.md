# Nexo Eletrônicos · loja virtual full stack (Django)

Loja de eletrônicos completa, feita como projeto de portfólio: vitrine para o cliente, painel do administrador com contabilidade, acompanhamento de mercadoria e de entregas, assistente virtual com IA integrado ao WhatsApp e uma planilha Excel que se atualiza todo dia.

> A loja é fictícia. Marcas, produtos, clientes e pedidos são dados de demonstração gerados por um script.

## O que tem

**Loja (cliente)**
- Carrossel automático com 8 produtos no topo da página inicial (troca a cada 3,5 s, setas, pontos, teclado e deslizar no celular)
- Conta do cliente: criar conta, entrar e ver "Meus pedidos" (pelo e-mail da compra); o checkout já vem preenchido
- Catálogo com categorias, busca, ordenação e paginação
- Imagem de cada produto: ilustrações vetoriais originais (SVG) geradas por código, que podem ser trocadas por foto no admin
- Página de produto com avaliações (nota de 1 a 5, distribuição por estrelas, formulário para avaliar)
- Carrinho na sessão, frete por UF com frete grátis acima de R$ 499, checkout que baixa o estoque
- Rastreio do pedido por código + e-mail, com linha do tempo da entrega e a movimentação real dos Correios (API Rastro)
- Aba de avaliações e feedback da loja (elogio, sugestão, reclamação) com respostas da equipe
- Assistente virtual "Lumi" (chat flutuante) e atalho para o WhatsApp
- **Oficina da Lumi** (`/oficina/`): atendimento guiado num cenário 2D de garagem-oficina. A Lumi, uma lâmpada atrás da bancada, pergunta o nome, mostra os produtos por seção, projeta o pedido numa tela holográfica (itens, frete pela UF, total e valor no Pix) e, ao confirmar, deixa o carrinho pronto e leva ao checkout. Fora dos botões ela responde pela mesma API do chat; xingamentos pausam o atendimento. No celular, a conversa ocupa a tela e a tela holográfica vira um cartão
- **Área de rastreio** (`/oficina/rastreio/`): com o código do pedido e o e-mail, a linha do tempo da entrega aparece como um circuito: ilhas de solda ligadas por trilhas de cobre, acesas até a etapa atual, com um LED verde piscando onde o pacote está

**App da Lumi (PWA)**, instalável no Android, iPhone, iPad, Windows, macOS e Linux
- Abre direto na Oficina; no celular a cena vira um recorte da bancada (Lumi e terminal de rastreio) com a conversa embaixo, no tablet em pé a cena inteira fica em cima, e no celular deitado cena e conversa ficam lado a lado
- A tela holográfica vira uma gaveta no celular, que não cobre a conversa
- Mesma métrica de atendimento da Cake: entrega e frete só entram depois de confirmar o pedido
- Barra de navegação (Oficina, Loja, Rastreio, Carrinho), funciona sem internet nas páginas já abertas
- "Seus pedidos neste aparelho" no rastreio e avisos push quando o pedido muda de etapa

**Painel do administrador** (`/painel/`, só para usuários da equipe)
- **Contabilidade:** receita, custos, lucro ou déficit e ticket médio de 7, 30 ou 90 dias, comparados ao período anterior; demonstrativo do resultado; lucros e déficits por mês; receita por categoria; despesas por categoria
- **Acompanhamento de mercadoria:** gráfico de velas diárias do estoque (abertura, máxima, mínima, fechamento), média móvel de 7 dias, linha de estoque mínimo, volume de vendas por dia, lista de acompanhamento por categoria com variação semanal, alertas (esgotado, abaixo do mínimo, entrega atrasada), histórico de movimentos e reposição de estoque
- **Entregas:** pedidos por etapa, atrasados, pontualidade dos últimos 30 dias, atualização de status e código de rastreio
- **Avaliações:** moderação das avaliações e resposta aos feedbacks
- **Atendimento:** conversas do chat e do WhatsApp, com simulador de mensagens
- **Planilha:** download do Excel do dia

**Planilha diária (Excel)**, só para o administrador. Abas:
`Resumo` · `Estoque` (com destaque para esgotado e abaixo do mínimo) · `Resultado diário` (lucro ou déficit por dia, 180 dias) · `Resultado mensal` · `Histórico de vendas` · `Despesas`

Funciona em celular, tablet e computador (layout responsivo; no celular o menu do painel vira uma barra inferior).

## Tecnologias

Python 3.12 · Django 6 · SQLite · JavaScript · Chart.js · HTML5 · CSS3 · openpyxl · API do Claude (Anthropic) · WhatsApp Cloud API (Meta)

## Como rodar

```powershell
git clone https://github.com/Naturo777/loja-eletronicos.git
cd loja-eletronicos
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py popular_loja --limpar
python manage.py runserver
```

No Linux ou macOS, use `source .venv/bin/activate` e `cp .env.example .env`.

Abra http://127.0.0.1:8000 para a loja e http://127.0.0.1:8000/painel/ para o painel.

**Login do administrador:** o comando `popular_loja` cria o usuário definido em `ADMIN_USER` (padrão `admin`). Se `ADMIN_PASSWORD` estiver vazio no `.env`, ele gera uma senha aleatória e grava no próprio `.env`. Nenhuma senha fica no código.

`popular_loja` gera 12 meses de vendas com sazonalidade (Black Friday e Natal fortes, janeiro e fevereiro fracos), despesas mensais e reposições de estoque, para o painel ter meses de lucro e de déficit.

## Publicar no Render (plano gratuito)

O repositório já vem pronto para o [Render](https://render.com): `render.yaml` descreve o serviço e `build.sh` instala as dependências, junta os arquivos estáticos (servidos pelo WhiteNoise) e cria o banco de demonstração.

1. Crie uma conta no Render e conecte o GitHub.
2. Clique em **New > Blueprint** e escolha este repositório.
3. Preencha `ADMIN_PASSWORD` com a senha do painel. `ANTHROPIC_API_KEY` é opcional: deixe vazio para o assistente funcionar no modo demo.
4. Confirme. Em alguns minutos a loja fica em `https://nexo-eletronicos.onrender.com` (ou outro nome, se esse já estiver em uso).

**Como a demo se comporta no plano gratuito:** o serviço adormece depois de 15 minutos sem visitas e leva cerca de um minuto para acordar no próximo acesso. O disco não é permanente, então pedidos, contas e avaliações feitos no site somem quando ele reinicia. A loja sempre volta aos dados de demonstração gerados no build, o que é o comportamento desejado para um portfólio.

## Assistente virtual com IA

Sem configuração, a assistente roda em **modo demo**: responde por regras (produtos, frete, pagamento, trocas e status do pedido pelo código `PED-…`).

Para usar o Claude:

1. Faça login na sua conta do Claude Console: `ant auth login` (ou defina `ANTHROPIC_API_KEY` no `.env`).
2. No `.env`, defina `ASSISTENTE_IA=1`.

O modelo padrão é `claude-opus-5-5`, com o catálogo e as políticas da loja no prompt de sistema (em cache) e consulta ao pedido quando o cliente informa o código. Os *fallbacks* do lado do servidor estão ativados: se o modelo recusar uma mensagem, a API tenta outro modelo automaticamente. Se a API falhar, a resposta volta para o modo demo.

## Imagens dos produtos

Cada produto tem uma ilustração SVG própria em `static/img/produtos/`, desenhada por código em `loja/ilustracoes.py` (as marcas são fictícias, então não há fotos de fabricantes). Para gerar de novo:

```powershell
python manage.py gerar_imagens
```

Para usar uma foto real, abra o produto no admin (`/admin/`, ou "trocar foto" no painel de mercadoria) e envie um JPG, PNG ou WebP. A foto substitui a ilustração na loja e no painel; apagando a foto, a ilustração volta. As fotos enviadas ficam em `media/` (fora do Git).

## Rastreio pelos Correios

Pedidos enviados pelos **Correios** com um código válido (ex.: `AB123456785BR`, com dígito verificador) são atualizados pela **API Rastro** dos Correios:

- Quando o cliente abre **Rastrear pedido**, a **Oficina da Lumi** ou pergunta à Lumi pelo `PED-…`, a loja consulta os Correios (no máximo uma vez a cada `CORREIOS_INTERVALO_MIN` minutos por pedido), grava os eventos e mostra a movimentação.
- O status avança sozinho: postado → **Enviado**; qualquer movimentação depois da postagem → **Em trânsito**; evento de entrega → **Entregue**, com a data. O status nunca volta para trás e pedidos cancelados não são tocados.
- No painel (**Entregas**), o botão **Consultar Correios** força a consulta. Ao salvar um código válido dos Correios sem transportadora, ela vira "Correios".
- Se a API falhar, o cliente vê o último estado salvo e o erro vai para o log.

**Credenciais** (contrato dos Correios da loja). Desde 2025 a API Rastro só responde objetos postados com o contrato de quem consulta:

1. Entre no [CWS](https://cws.correios.com.br) com o usuário do Meu Correios do contrato e gere o **código de acesso** às APIs.
2. Confirme que a API Rastro está liberada para o contrato e o cartão de postagem.
3. No `.env`, preencha `CORREIOS_USUARIO`, `CORREIOS_CODIGO_ACESSO` e `CORREIOS_CARTAO_POSTAGEM`. Para testar em homologação, use `CORREIOS_API_URL=https://apihom.correios.com.br`.

Sem essas credenciais, nada muda: o rastreio continua sendo atualizado à mão no painel.

**Atualização automática** de todos os pedidos em trânsito, de hora em hora por exemplo:

```
0 * * * * /caminho/loja-eletronicos/.venv/bin/python /caminho/loja-eletronicos/manage.py atualizar_rastreio
```

No Windows, use o Agendador de Tarefas como no exemplo da planilha, com `atualizar_rastreio`.

## App da Lumi (PWA)

A loja inteira é um app instalável. O `manifest.webmanifest` abre o app na Oficina, e o service worker (`/sw.js`) guarda a Oficina, o rastreio e os arquivos estáticos para funcionar sem internet nas páginas já visitadas.

**Instalar:** no Chrome ou Edge (Android, Windows, macOS, Linux), aparece o botão **Instalar app** na Oficina ou o ícone de instalar na barra de endereço. No iPhone e no iPad, use **Compartilhar > Adicionar à Tela de Início** no Safari (o botão da Oficina mostra esse passo a passo).

O app precisa de HTTPS (o Render já entrega). Em `localhost` funciona sem HTTPS para testes.

**Avisos push** quando o pedido muda de etapa (pelo painel, pelos Correios ou pelo admin):

1. Gere as chaves: `python manage.py gerar_vapid`
2. Copie `VAPID_PUBLIC_KEY` e `VAPID_PRIVATE_KEY` para o `.env` e ajuste `VAPID_CONTATO`.
3. No rastreio, o cliente toca em **Avisar quando mudar**. No iPhone e no iPad, os avisos só funcionam com o app na Tela de Início (iOS 16.4 ou mais novo).

Sem as chaves, o botão de avisos não aparece e o resto do app funciona normalmente. Os pedidos guardados no aparelho ficam só no navegador do cliente (código e e-mail); o servidor confere o e-mail antes de mostrar ou inscrever um pedido.

Os ícones são desenhados por código: `python manage.py gerar_icones`.

## WhatsApp

O webhook fica em `/whatsapp/webhook/` e segue a WhatsApp Cloud API:

- `GET` verifica o webhook (`hub.verify_token`)
- `POST` confere a assinatura `X-Hub-Signature-256`, gera a resposta da assistente e envia pela Graph API

Para conectar:

1. Crie um app em Meta for Developers e adicione o produto WhatsApp.
2. Preencha `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN` e `WHATSAPP_APP_SECRET` no `.env`.
3. Exponha o servidor com HTTPS (por exemplo, com um túnel) e cadastre a URL do webhook, assinando o campo `messages`.

Sem token, as respostas ficam registradas no painel (Atendimento) e não são enviadas. O simulador do painel percorre o mesmo fluxo.

## Planilha que se atualiza todo dia

A planilha é gerada na primeira vez que o administrador a baixa em cada dia. Para gerar sozinha, agende o comando:

```powershell
python manage.py atualizar_planilha
```

**Windows (Agendador de Tarefas), todo dia às 6h:**

```powershell
schtasks /Create /SC DAILY /ST 06:00 /TN "Nexo planilha" /TR "C:\caminho\loja-eletronicos\.venv\Scripts\python.exe C:\caminho\loja-eletronicos\manage.py atualizar_planilha"
```

**Linux/macOS (cron):**

```
0 6 * * * /caminho/loja-eletronicos/.venv/bin/python /caminho/loja-eletronicos/manage.py atualizar_planilha
```

Os arquivos ficam em `relatorios/` (fora das pastas públicas e do Git) e só são entregues pela view protegida do painel.

## Segurança

- Painel, planilha e API de gráficos exigem usuário da equipe (`is_staff`); visitantes são levados ao login
- Segredos só no `.env` (ignorado pelo Git)
- CSRF em todos os formulários e no chat; o webhook do WhatsApp valida a assinatura HMAC
- Saída do painel por POST

## Estrutura

```
config/       configurações e URLs
loja/         modelos, vitrine, carrinho, checkout, rastreio, avaliações, script popular_loja
painel/       contabilidade, mercadoria (velas de estoque), entregas, planilha Excel
assistente/   assistente virtual (Claude ou demo) e webhook do WhatsApp
aplicativo/   app instalável (manifest, service worker, ícones) e avisos push
templates/    HTML da loja e do painel
static/       CSS, JavaScript e ícones
```

## Autor

Marcelo Falcão · [GitHub](https://github.com/Naturo777)
