"""Rotas de saúde usadas pelo Kubernetes e pelos pipelines."""

from app import criar_app


def test_vivo_responde_sem_banco(monkeypatch):
    # Endereço de um PostgreSQL que não existe: a liveness não pode depender do banco
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://x:y@127.0.0.1:1/inexistente")
    cliente = criar_app().test_client()

    resposta = cliente.get("/saude/vivo")

    assert resposta.status_code == 200
    assert resposta.get_json() == {"status": "ok"}


def test_pronto_informa_banco_ambiente_e_versao(fabrica_app):
    cliente = fabrica_app(ambiente="homologacao", versao="hml-abc1234-7").test_client()

    resposta = cliente.get("/saude/pronto")

    assert resposta.status_code == 200
    assert resposta.get_json() == {
        "ambiente": "homologacao",
        "banco": "ok",
        "status": "ok",
        "versao": "hml-abc1234-7",
    }
