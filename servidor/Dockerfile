# Construa a partir da raiz do repositório: docker build -f servidor/Dockerfile .
FROM python:3.13-slim
WORKDIR /app
COPY servidor/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --system jogo
# do jogo, o servidor só usa as regras da partida e o protocolo (nada de tela)
COPY chessfight/__init__.py chessfight/ajustes.py chessfight/temas.py chessfight/partida.py ./chessfight/
COPY chessfight/online/__init__.py chessfight/online/protocolo.py ./chessfight/online/
COPY servidor/*.py ./servidor/
USER jogo
ENV PORT=8765
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/saude', timeout=3)"
CMD ["python", "-m", "servidor"]
