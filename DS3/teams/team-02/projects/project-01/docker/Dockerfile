FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --system --uid 10001 --home-dir /app --shell /usr/sbin/nologin aegis
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY aegis/ aegis/
COPY app/ app/
COPY web/ web/
COPY colab/bundle_q/ents.json colab/bundle_q/ents.json
COPY data/raw/enterprise-attack-20.1.json data/raw/enterprise-attack-20.1.json
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod 555 /entrypoint.sh
USER aegis
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/salud', timeout=4).status==200 else 1)"
ENTRYPOINT ["/entrypoint.sh"]
