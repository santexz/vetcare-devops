# Imagem do VetCare em dois estágios.
# 1) dependencias: transforma o requirements.txt em pacotes prontos (wheels)
# 2) final: imagem limpa que só instala esses pacotes e copia o código

FROM python:3.12-slim AS dependencias
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

FROM python:3.12-slim AS final
ARG VERSAO=local
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    VETCARE_VERSAO=${VERSAO} PORTA=8000
RUN groupadd --system vetcare && useradd --system --gid vetcare --home /app vetcare
WORKDIR /app
COPY --from=dependencias /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels
COPY --chown=vetcare:vetcare . .
RUN chmod +x docker-entrypoint.sh && chown vetcare:vetcare /app
USER vetcare
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/saude/vivo', timeout=2)" || exit 1
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "app:app"]
