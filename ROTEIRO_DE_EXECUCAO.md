# Roteiro de execução — VetCare DevOps (Windows)

Passo a passo para colocar a esteira no ar e tirar os prints do relatório.
Os comandos são para o **PowerShell**, dentro da pasta do repositório clonado.

> Dica para os prints: Win + Shift + S recorta só a área que interessa. Aumente a
> fonte do terminal (Ctrl + roda do mouse) e mantenha a janela sempre do mesmo tamanho.

---

## 0. Instalar as ferramentas (uma vez)

1. **Docker Desktop** — https://www.docker.com/products/docker-desktop
   Na instalação, deixe marcada a opção **WSL 2**. Reinicie o computador se ele pedir.
2. **Git** — https://git-scm.com/download/win (pode aceitar as opções padrão).
3. **Python 3.12** — https://www.python.org/downloads/ (marque *Add python.exe to PATH*).
4. **Helm** — no PowerShell:
   ```powershell
   winget install Helm.Helm
   ```
   Feche e abra o PowerShell de novo e confira com `helm version`.

Clone o repositório (troque `<usuario>` pelo seu usuário do GitHub):

```powershell
cd $HOME\Documents
git clone https://github.com/<usuario>/vetcare-devops.git
cd vetcare-devops
```

---

## 1. Testes e análise estática — Figura 3

```powershell
py -m pip install -r requirements-dev.txt
py -m ruff check .
py -m pytest -v
```

Print: `All checks passed!` e `13 passed`.

## 2. Docker Compose — Figuras 4 e 5

Abra o Docker Desktop e espere ele ficar verde (*Engine running*).

```powershell
docker compose up -d --build
docker compose ps
```

**Figura 4:** saída dos dois comandos, com `vetcare-app` e `vetcare-banco` como **healthy**
(se aparecer *starting*, espere uns 30 s e rode `docker compose ps` de novo).

**Figura 5:** abra http://localhost:8000, entre com `admin@vetcare.vet` / `123456`.
A faixa no topo mostra *Ambiente de Local · versão local-compose*.

Depois: `docker compose down` (libera a porta 8000).

## 3. Kubernetes — Figura 6

Docker Desktop → **Settings** (engrenagem) → **Kubernetes** → marque **Enable Kubernetes**
→ **Apply & restart**. Espere aparecer *Kubernetes running* no rodapé.

```powershell
kubectl config use-context docker-desktop
kubectl get nodes
```

Print: a tela de Settings com o Kubernetes ativo + o terminal com o nó `docker-desktop` **Ready**.

## 4. Traefik — Figura 7

```powershell
helm upgrade --install traefik traefik --repo https://traefik.github.io/charts --namespace traefik --create-namespace
kubectl get svc -n traefik
```

Print: serviço `traefik` do tipo **LoadBalancer**, EXTERNAL-IP **localhost**, portas 80 e 443.

## 5. Configuração do GitHub — Figuras 8, 9 e 10

O ruleset (Figura 8) e os environments (Figura 9) são configurados na página do
repositório, em **Settings**.

**Runner self-hosted (Figura 10):**

1. No GitHub: **Settings → Actions → Runners → New self-hosted runner → Windows**.
2. No PowerShell, rode os comandos que o GitHub mostrar (download e `config.cmd`), na pasta `C:\actions-runner`.
3. Durante o `config.cmd`:
   - *Enter the name of runner group*: Enter
   - *Enter the name of runner*: Enter (ou `vetcare-pc`)
   - *Enter any additional labels*: **`vetcare`**
   - *Enter name of work folder*: Enter
   - *Would you like to run the runner as service?*: **N** (precisa rodar com o seu usuário, que tem o kubectl e o Helm)
4. Inicie o runner e **deixe a janela aberta** enquanto os pipelines rodam:
   ```powershell
   cd C:\actions-runner
   .\run.cmd
   ```

Print: a página **Runners** com o runner **Idle** e as labels `self-hosted` e `vetcare`.

## 6. Teste da proteção — Figura 11

```powershell
git switch main
git commit --allow-empty -m "teste: push direto"
git push
```

Print: o erro **GH013: Repository rule violations found**. Depois, desfaça:

```powershell
git reset --hard origin/main
```

## 7. Primeira execução em desenvolvimento — Figuras 12 e 13

Quando os pipelines (`.github`) entrarem na branch `desenvolvimento`, o
**Pipeline · Desenvolvimento** dispara sozinho (o runner precisa estar rodando).

**Na primeira vez, o deploy falha com `ImagePullBackOff`** — é esperado (seção 9.1 do
relatório): o pacote da imagem nasce privado. Para resolver:

1. GitHub → seu perfil → **Packages → vetcare → Package settings → Change visibility → Public**.
2. Volte à execução do pipeline e clique em **Re-run failed jobs**.

**Figura 12:** a execução aberta, com o grafo todo verde.
**Figura 13:** http://dev.vetcare.127.0.0.1.nip.io logado, com a faixa **azul**.

## 8. Promoções — Figuras 14 a 19

| Figura | O que fazer |
| --- | --- |
| 14 | Abra o PR **desenvolvimento → homologacao**; print com os checks *Ordem de promoção* e *Testes* verdes e o botão de merge liberado. Faça o merge. |
| 15 | Abra um PR **desenvolvimento → main**; print do check *Ordem de promoção* vermelho. **Feche o PR sem fazer merge.** |
| 16 | No **Pipeline · Homologação**, abra o passo *Verificação pós-implantação (completo)* e tire o print dos itens `[OK]`. |
| 17 | PR **homologacao → preproducao** e merge. No **Pipeline · Pré-produção**, abra o job *Imagem Docker* e o passo do Trivy. |
| 18 | PR **preproducao → main** e merge. No **Pipeline · Produção**, quando ficar *Waiting*, clique em **Review deployments**, marque `producao` e tire o print **antes** de aprovar. |
| 19 | Aprove. Print do grafo todo verde e da página **Releases** com a `v1.0.N`. |

## 9. Produção e situação final — Figuras 20, 21 e 22

**Figura 20:** http://vetcare.127.0.0.1.nip.io — tela de login sem faixa e sem contas de teste.

Senha do administrador da produção:

```powershell
$s = kubectl get secret vetcare-prd-segredos -n vetcare-prd -o jsonpath="{.data.senha-admin}"
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($s))
```

**Figura 21:**

```powershell
helm list -A
kubectl get pods -A -l app.kubernetes.io/name=vetcare
```

**Figura 22:** página inicial do repositório → quadro **Deployments** (ou `/deployments`).

## 10. Atualização isolada e rollback — Figura 23

1. Altere um texto do painel (ex.: `templates/painel.html`) na branch `desenvolvimento`:
   ```powershell
   git switch desenvolvimento
   git pull
   # edite o arquivo e salve
   git commit -am "feat: ajusta texto do painel"
   git push
   ```
2. Espere o pipeline de desenvolvimento terminar. Só o ambiente dev muda de versão.
3. Volte a versão anterior:
   ```powershell
   helm history vetcare-dev -n vetcare-dev
   helm rollback vetcare-dev -n vetcare-dev
   helm history vetcare-dev -n vetcare-dev
   ```

Print: o último `helm history`, com a revisão mais recente descrita como **Rollback to N**.

---

## Se algo der errado

| Sintoma | O que fazer |
| --- | --- |
| `*.127.0.0.1.nip.io` não abre no navegador | Alguns roteadores bloqueiam esse DNS. Troque o DNS do Windows para 8.8.8.8 ou adicione no arquivo `C:\Windows\System32\drivers\etc\hosts` (como administrador) linhas como `127.0.0.1 dev.vetcare.127.0.0.1.nip.io`. |
| Job de implantação fica em *Queued* | O runner não está rodando: abra o PowerShell em `C:\actions-runner` e rode `.\run.cmd`. |
| `ImagePullBackOff` | Deixe o pacote **vetcare** público (passo 7) e use *Re-run failed jobs*. |
| Helm avisa que `--atomic` está obsoleto | Só um aviso do Helm 4 (o novo nome é `--rollback-on-failure`); o comportamento é o mesmo. |
| Porta 80 ocupada | Feche programas que usam a porta 80 (IIS, Skype antigo, XAMPP) e reinstale o Traefik. |
| Pods em *Pending* | Docker Desktop → Settings → Resources: dê pelo menos 4 GB de memória ao Docker. |
