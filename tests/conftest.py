"""Fixtures dos testes do VetCare.

Cada teste cria a aplicação com um banco SQLite temporário (pasta tmp do pytest)
e os mesmos dados de demonstração do seed.py, sem tocar no banco de ninguém.
"""

import os
import sys

import pytest

# Permite importar app.py, seed.py etc. a partir da raiz do projeto
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import criar_app  # noqa: E402
from seed import semear  # noqa: E402


@pytest.fixture
def fabrica_app(tmp_path, monkeypatch):
    """Devolve uma função que cria o app para um ambiente e um modo de seed."""

    def _criar(ambiente="local", versao="teste-1", modo="demonstracao", senha_admin=None):
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'teste.db'}")
        monkeypatch.setenv("VETCARE_AMBIENTE", ambiente)
        monkeypatch.setenv("VETCARE_VERSAO", versao)
        app = criar_app()
        app.config["TESTING"] = True
        with app.app_context():
            semear(modo, senha_admin)
        return app

    return _criar


@pytest.fixture
def cliente(fabrica_app):
    return fabrica_app().test_client()


def entrar(cliente, email, senha="123456"):
    """Faz login pelo formulário, como um usuário faria."""
    return cliente.post("/login", data={"email": email, "senha": senha})
