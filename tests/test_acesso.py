"""Login e regras de permissão por perfil."""

from conftest import entrar


def test_pagina_de_login_abre(cliente):
    resposta = cliente.get("/login")
    assert resposta.status_code == 200
    assert "Entrar" in resposta.get_data(as_text=True)


def test_rota_protegida_redireciona_para_login(cliente):
    resposta = cliente.get("/agenda")
    assert resposta.status_code == 302
    assert "/login" in resposta.headers["Location"]


def test_administrador_entra(cliente):
    resposta = entrar(cliente, "admin@vetcare.vet")
    assert resposta.status_code == 302
    assert cliente.get("/agenda").status_code == 200


def test_senha_errada_e_recusada(cliente):
    resposta = entrar(cliente, "admin@vetcare.vet", senha="senha-errada")
    assert resposta.status_code == 200
    assert "não conferem" in resposta.get_data(as_text=True)
    assert cliente.get("/agenda").status_code == 302


def test_recepcao_recebe_403_no_prontuario(cliente):
    entrar(cliente, "recepcao@vetcare.vet")
    assert cliente.get("/prontuarios").status_code == 403


def test_veterinario_recebe_403_na_gestao_de_usuarios(cliente):
    entrar(cliente, "helena@vetcare.vet")
    assert cliente.get("/admin/usuarios").status_code == 403
