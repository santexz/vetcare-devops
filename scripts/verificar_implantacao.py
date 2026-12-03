"""Verificação pós-implantação do VetCare.

Roda DENTRO do contêiner recém-publicado, chamado pelo pipeline com kubectl exec:

    kubectl exec -n vetcare-hml deploy/vetcare-hml-app -- \
        python scripts/verificar_implantacao.py \
        --ambiente homologacao --versao hml-3f9a1c2-4 --nivel completo

Usa só a biblioteca padrão do Python (nada de curl ou requests).

  basico   -> saúde, banco, ambiente, versão em execução e página de login
  completo -> básico + login com as contas de demonstração e regras de permissão

Termina com código 1 se qualquer item falhar, o que deixa o job vermelho.
"""

import argparse
import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("VERIFICAR_URL", f"http://127.0.0.1:{os.environ.get('PORTA', '8000')}")
SENHA_DEMO = "123456"

falhas = 0


def item(ok, descricao, detalhe=""):
    global falhas
    if ok:
        print(f"[OK] {descricao}")
    else:
        falhas += 1
        print(f"[FALHOU] {descricao}" + (f" ({detalhe})" if detalhe else ""))


def novo_navegador():
    """Cliente HTTP com cookies, para manter a sessão depois do login."""
    return urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )


def abrir(navegador, caminho, dados=None):
    """Devolve (status, corpo). Erros HTTP (403, 503...) também viram resposta."""
    corpo = urllib.parse.urlencode(dados).encode() if dados else None
    try:
        with navegador.open(BASE + caminho, data=corpo, timeout=10) as resposta:
            return resposta.status, resposta.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as erro:
        return erro.code, erro.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as erro:
        return 0, str(erro)


def entrar(email):
    navegador = novo_navegador()
    status, corpo = abrir(navegador, "/login", {"email": email, "senha": SENHA_DEMO})
    logado = status == 200 and "Sair do sistema" in corpo
    return navegador, logado


def verificacao_basica(ambiente, versao):
    print("Verificação básica")
    navegador = novo_navegador()

    status, corpo = abrir(navegador, "/saude/pronto")
    item(status == 200, "aplicação pronta (/saude/pronto devolve 200)", f"status {status}")
    try:
        saude = json.loads(corpo)
    except ValueError:
        saude = {}
    item(saude.get("banco") == "ok", "conexão com o PostgreSQL", f"banco={saude.get('banco')}")
    item(saude.get("ambiente") == ambiente, f"ambiente informado = {ambiente}",
         f"recebido {saude.get('ambiente')}")
    item(saude.get("versao") == versao, f"versão em execução = {versao}",
         f"recebido {saude.get('versao')}")

    status, corpo = abrir(navegador, "/login")
    item(status == 200 and "Entrar" in corpo, "página de login abre", f"status {status}")


def verificacao_completa():
    print("Verificação funcional (contas de demonstração)")

    admin, logado = entrar("admin@vetcare.vet")
    item(logado, "administrador consegue entrar")
    for caminho in ("/agenda", "/tutores", "/animais", "/prontuarios", "/pagamentos"):
        status, _ = abrir(admin, caminho)
        item(status == 200, f"administrador abre {caminho}", f"status {status}")

    recepcao, _ = entrar("recepcao@vetcare.vet")
    status, _ = abrir(recepcao, "/prontuarios")
    item(status == 403, "recepção é barrada no prontuário (403)", f"status {status}")

    veterinaria, _ = entrar("helena@vetcare.vet")
    status, _ = abrir(veterinaria, "/admin/usuarios")
    item(status == 403, "veterinária é barrada na gestão de usuários (403)", f"status {status}")


def main():
    parser = argparse.ArgumentParser(description="Verificação pós-implantação do VetCare")
    parser.add_argument("--ambiente", required=True)
    parser.add_argument("--versao", required=True)
    parser.add_argument("--nivel", choices=["basico", "completo"], default="basico")
    args = parser.parse_args()

    verificacao_basica(args.ambiente, args.versao)
    if args.nivel == "completo":
        verificacao_completa()

    if falhas:
        print(f"{falhas} verificação(ões) falharam.")
        sys.exit(1)
    print("Todas as verificações passaram.")


if __name__ == "__main__":
    main()
