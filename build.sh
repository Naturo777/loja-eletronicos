#!/usr/bin/env bash
# Build do Render: instala dependências, junta os arquivos estáticos e cria o banco
# de demonstração. O banco gerado aqui vai junto no deploy, então toda vez que o
# serviço reinicia a loja volta a este estado inicial.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py popular_loja --limpar
python manage.py atualizar_planilha || echo "Planilha não gerada no build (opcional)."
