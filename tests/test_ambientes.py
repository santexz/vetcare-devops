"""Faixa de identificação do ambiente e seed por ambiente."""

import pytest

from extensions import db
from models import Tutor, Usuario


@pytest.mark.parametrize(
    ("ambiente", "texto", "classe"),
    [
        ("desenvolvimento", "Ambiente de Desenvolvimento", "faixa-desenvolvimento"),
        ("homologacao", "Ambiente de Homologação", "faixa-homologacao"),
        ("preproducao", "Ambiente de Pré-produção", "faixa-preproducao"),
    ],
    ids=["desenvolvimento", "homologacao", "preproducao"],
)
def test_faixa_do_ambiente(fabrica_app, ambiente, texto, classe):
    cliente = fabrica_app(ambiente=ambiente, versao="x-1234567-1").test_client()

    html = cliente.get("/login").get_data(as_text=True)

    assert texto in html
    assert classe in html
    assert "versão x-1234567-1" in html


def test_producao_sem_faixa_e_sem_contas_de_teste(fabrica_app):
    cliente = fabrica_app(ambiente="producao").test_client()

    html = cliente.get("/login").get_data(as_text=True)

    assert "faixa-ambiente" not in html
    assert "recepcao@vetcare.vet" not in html


def test_seed_minimo_cria_so_o_administrador(fabrica_app):
    app = fabrica_app(ambiente="producao", modo="minimo", senha_admin="Senha-Forte-123")

    with app.app_context():
        usuarios = Usuario.query.all()
        assert [u.email for u in usuarios] == ["admin@vetcare.vet"]
        assert usuarios[0].conferir_senha("Senha-Forte-123")
        assert db.session.query(Tutor).count() == 0
