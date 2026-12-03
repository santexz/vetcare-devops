#!/bin/sh
# Ponto de entrada do contêiner do VetCare.
# No Docker Compose (SEED_NA_INICIALIZACAO=1), cria as tabelas e os dados antes de
# iniciar o servidor. No Kubernetes essa tarefa fica com o Job do Helm.
set -e

if [ "${SEED_NA_INICIALIZACAO:-0}" = "1" ]; then
  python seed.py
fi

exec "$@"
