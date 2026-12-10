# Imagem base do Python
FROM python:3.14-alpine

# Atualiza os pacotes do sistema
RUN apk upgrade --no-cache

# Diretório de trabalho
WORKDIR /app

# Variáveis de ambiente
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Copia as dependências
COPY requirements.txt .

# Instala as dependências do projeto
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --upgrade "setuptools>=78.1.1"

# Copia o projeto
COPY . .

# Prepara os arquivos estáticos
RUN python manage.py collectstatic --noinput

# Cria usuário sem privilégios e prepara diretórios
RUN addgroup -S app \
    && adduser -S -G app -h /home/app app \
    && mkdir -p /app/media \
    && chown -R app:app /app

# Executa como usuário sem privilégios
USER app

# Porta da aplicação
EXPOSE 8000

# Inicia Django com Gunicorn
CMD ["sh", "-c", "gunicorn --chdir /app/backend config.wsgi:application --bind 0.0.0.0:${PORT:-8000}"]
