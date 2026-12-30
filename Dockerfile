FROM python:3.12-slim
LABEL description="Quiz da Bussola Astrologica com painel do funil em /painel"
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY painel/ painel/
COPY site/ site/
RUN useradd --uid 10001 --create-home quiz && mkdir -p /app/dados && chown quiz:quiz /app/dados
USER quiz
ENV DIR_DADOS=/app/dados FORWARDED_ALLOW_IPS=*
VOLUME /app/dados
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1/health', timeout=4)"
# um processo so: o painel e os limites contam em memoria
CMD ["uvicorn", "app:app", "--app-dir", "painel", "--host", "0.0.0.0", "--port", "80", "--proxy-headers", "--no-access-log"]
