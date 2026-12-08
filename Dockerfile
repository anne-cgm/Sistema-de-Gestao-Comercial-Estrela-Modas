# Receita da imagem

# Escolhe a imagem base do Python
FROM python:3.14-alpine

# Atualiza os pacotes do sistema operacional
RUN apk upgrade --no-cache

# Define a pasta de trabalho dentro do container
WORKDIR /app 

#Configura variáveis de ambiente
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

#Copia arquivos do projeto para imagem 
COPY requirements.txt requirements.txt

#Executa comandos durante a construção
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --upgrade "setuptools>=78.1.1" \
    && pip install --no-cache-dir -r requirements.txt \
    && python -m pip uninstall --yes pip setuptools

COPY . .

# Executa a aplicação sem privilégios e permite gravação nos arquivos enviados.
RUN addgroup -S app \
    && adduser -S -G app -h /home/app app \
    && mkdir -p /app/media \
    && chown -R app:app /app
USER app

# Documenta a porta utilizada pela aplicação
EXPOSE 8000

#Define o comando executado ao iniciar o container 
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
