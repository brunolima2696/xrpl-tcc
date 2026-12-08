<div align="center" id="topo">

# <code><strong>PoC Pistis · Backend<br>XRP Ledger · Lending Protocol</strong></code>

![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![Docker Compose](https://img.shields.io/badge/Docker_Compose-v2-2496ED?style=for-the-badge&logo=docker)
![xrpl-py](https://img.shields.io/badge/xrpl--py-5.0.0-23292F?style=for-the-badge)
![XRP Ledger](https://img.shields.io/badge/XRP_Ledger-PistisLending-23292F?style=for-the-badge&logo=xrp)
![Status](https://img.shields.io/badge/Status-PoC_distribuída-yellow?style=for-the-badge)

</div>

Backend da Prova de Conceito (PoC) do Pistis, executado em serviços por papel e conectado a uma rede privada do XRP Ledger. Os serviços, o validador `val-1` e o observador rodam numa VPS, e os validadores `val-2` a `val-5`, em instâncias EC2 da AWS, um por máquina; a interface é mantida no repositório [pistis-frontend](https://github.com/brunolima2696/pistis-frontend) e publicada no Netlify. Este documento trata apenas do backend.

O protótipo utiliza Vault privado e políticas independentes para Depositantes e Tomadores. A extensão `PistisLending` associa `BorrowerDomainID` ao Vault, valida o credenciamento do Tomador em `LoanSet` e registra `CredentialIssuer` e `CredentialType` no Loan. O `LoanSet` identifica o Vault indiretamente pelo `LoanBrokerID`, sem receber `VaultID`.

A aplicação distingue cinco papéis: Originador, Depositante, Tomador, Emissor de Credenciais e Verificador. O nome técnico `loan_broker` permanece nos caminhos, nas variáveis e nos identificadores do protocolo.

DIDs no formato `did:xrpl:777:<conta>` identificam os participantes. O documento DID fica inteiro no ledger, em `DIDDocument`, com limite de 1024 bytes sob o `PistisLending`. Metodologias, listas de status, políticas do Verificador e recibos são publicados pelos serviços em endereços HTTPS terminados no `digestMultibase` SHA-256 do conteúdo.

O Emissor emite uma VC de resultado assinada com `eddsa-jcs-2022`, cifrada para a chave X25519 do titular e entregue diretamente a ele, sem publicação. O titular apresenta a VC em uma VP ao Verificador, que confere as provas, a validade, a revogação, sua política de emissores aceitos e os tetos da metodologia. Se aprovada, cria a `Credential` no ledger, cuja `URI` aponta para um recibo público assinado com o identificador e o resumo da VC, sem os valores da avaliação.

O Tomador apresenta também a VC ao Originador, que verifica sua correspondência com a atestação e obtém os limites de valor e prazo antes de negociar o empréstimo. Essa verificação da aplicação não substitui a autorização imposta pelo ledger. A análise de crédito utiliza valores de demonstração e não integra o escopo do protótipo.

---

# 📑 Índice

- [📁 Estrutura do Projeto](#-estrutura-do-projeto)
- [🧬 Dependências do Projeto](#-dependências-do-projeto)
- [🚀 Instalação](#-instalação)
- [▶ Como Executar](#-como-executar)
- [🔌 API](#-api)
- [💻 Modo local](#-modo-local)
- [📊 Reproduzir a avaliação do Cap. 5](#-reproduzir-a-avaliação-do-cap-5)
- [🧹 Limpeza](#-limpeza)
- [📄 Código-fonte](#-código-fonte)

---

# 📁 Estrutura do Projeto

```text
xrpl-tcc/
├── .github/workflows/             # Testes, imagem dos serviços e implantação
├── docker/                       # Modo local: nó standalone e fechamento de ledgers
├── deploy/network/               # Redes privadas 777 (PoC), 778 (linha de base) e 779 (XLS-66.7.2)
├── deploy/services/
│   ├── compose.yaml              # Cinco serviços por papel e volumes próprios
│   ├── Dockerfile                # Imagem Python do backend
│   ├── deploy.sh                 # Atualização dos serviços no servidor
│   ├── split-env.py              # Separa configuração e segredos por papel
│   ├── fund-accounts.py          # Financiamento das cinco contas
│   └── nginx/                    # Proxy reverso para as APIs públicas
├── data/                         # Políticas, metodologia e regras de emissão
├── src/
│   ├── pistis/
│   │   ├── application/
│   │   │   ├── loan_broker/       # Originador: domínios, Vault e originação
│   │   │   ├── depositante/      # Credenciamento, depósito e saque
│   │   │   ├── tomador/          # Credenciamento, empréstimo e pagamento
│   │   │   ├── emissor_de_credenciais/ # Emissão e revogação de VCs
│   │   │   └── verificador/      # Atestação no ledger e sincronização
│   │   ├── infrastructure/      # Configuração, RPC, criptografia e persistência
│   │   └── web/                 # API pública e API interna entre serviços
│   └── xrpl/extensions/          # Campos de Pistis no codec do xrpl-py
├── tests/
│   ├── loan_broker/              # Operações individuais do Originador
│   ├── depositante/              # Operações individuais do Depositante
│   ├── tomador/                  # Operações individuais do Tomador
│   ├── emissor_de_credenciais/    # Operações individuais do Emissor
│   ├── verificador/              # Operações individuais do Verificador
│   ├── fluxo/                    # Fluxo ponta a ponta do Verificador (S1–S7, P01–P03, D1)
│   ├── scenarios/                # Cenários do protocolo (A, C, BASE, X), redes e métricas
│   ├── unit/                     # Testes unitários sem acesso à rede
│   ├── data/                     # Configuração e estado próprios dos testes
│   └── utils/                    # Suporte aos scripts
├── evidence/                     # Evidências das execuções citadas na monografia
├── docs/                         # Diagramas e documentação de apoio
├── scripts/project.py            # Rotinas do Makefile do modo local
├── Makefile                      # Modo local: ambiente, nó, contas e API
└── requirements.txt              # Versões das bibliotecas Python
```

[⬆ Voltar ao topo](#topo)

---

# 🧬 Dependências do Projeto

| Tecnologia | Uso |
|---|---|
| [xrpl-module](https://github.com/brunolima2696/xrpl-module) | Fork do `rippled` com o amendment `PistisLending` |
| Python 3.12 | Versão utilizada na imagem do backend e no workflow de testes |
| `xrpl-py` 5.0.0 | Contas, assinatura e serialização de transações |
| PyNaCl | Assinaturas Ed25519 e cifragem sealed box X25519 das VCs |
| `requests` | Chamadas JSON-RPC, comunicação entre serviços e leitura de documentos |
| `python-dotenv` | Leitura da configuração nas ferramentas administrativas e nos testes |

As versões estão fixadas em [requirements.txt](requirements.txt). A API utiliza o servidor HTTP da biblioteca padrão. O codec acrescenta os campos `BorrowerDomainID` e `CredentialIssuer`; `CredentialType` já existe no protocolo.

A imagem do backend é publicada no GHCR como `ghcr.io/brunolima2696/pistis-services`. A imagem modificada do `rippled` é distribuída separadamente pelo repositório do fork; não é necessário compilá-la para executar os serviços.

[⬆ Voltar ao topo](#topo)

---

# 🚀 Instalação

## Pré-requisitos

- Servidor Linux com Docker e Docker Compose v2, Git, Nginx e certificado HTTPS.
- Rede privada XRPL já configurada, com `PistisLending` e suas dependências habilitados, validadores e observador acessíveis aos serviços.
- Rede Docker `pistis-network_pistis` disponível no host dos serviços, conforme o Compose versionado.
- Python com as dependências do projeto para executar ferramentas administrativas e testes.
- Acesso ao GHCR e ao servidor de implantação por SSH.

O Compose de `deploy/services/` inicia as APIs, não os validadores. A configuração dos nós e do consenso pertence à infraestrutura da rede XRPL.

## Preparar configuração e contas

Clone o repositório do backend e prepare um ambiente Python para as ferramentas administrativas:

```bash
git clone https://github.com/brunolima2696/xrpl-tcc.git
cd xrpl-tcc
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Preencha as seeds e os endereços das cinco contas no `.env` privado de administração. As contas devem ser Ed25519, pois suas chaves também assinam os documentos. Depositante e Tomador usam ainda chaves X25519 próprias, em `DEPOSITANTE_ENCRYPTION_KEY` e `TOMADOR_ENCRYPTION_KEY`. Os comandos de geração constam no `.env.example`.

Configure duas políticas independentes:

- `data/rules.json`: pares Verificador–tipo aceitos pelos domínios de Depositantes e Tomadores.
- `data/verificador/politica.json`: pares Emissor de Credenciais–tipo cujas VCs o Verificador aceita atestar.

A metodologia e as regras por tipo ficam em `data/emissor_de_credenciais/`. Os endereços das políticas devem corresponder às contas da implantação.

Gere os arquivos privados de cada serviço:

```bash
python deploy/services/split-env.py
```

O comando cria `deploy/services/env/<papel>.env`, contendo a seed do próprio papel, os endereços públicos dos participantes e o token compartilhado entre serviços. Os titulares recebem também sua chave X25519. A seed gênese e as seeds dos outros papéis não entram nesses arquivos. Use `--api-tokens` para exigir também um token próprio na API pública de cada papel. Não versione nem publique esses arquivos.

## Configurar a implantação

Transfira os arquivos privados para `deploy/services/env/` no host dos serviços e crie `deploy/services/.env` com:

```dotenv
PISTIS_IMAGE_TAG=main
PISTIS_PUBLIC_DOMAIN=<dominio-da-implantacao>
PISTIS_CORS_ORIGINS=https://<site>.netlify.app
```

No Compose, confira os endpoints JSON-RPC, os hosts permitidos e o identificador da rede. O Originador usa `http://val-1:5005`; os demais serviços usam `http://obs:5005`. Esses nomes precisam ser resolvíveis no ambiente implantado. Os serviços recebem `PISTIS_ROLE` e não carregam o `.env` compartilhado da raiz.

Instale a configuração de proxy de `deploy/services/nginx/`, ajustando os domínios, e configure os certificados HTTPS. Publique apenas as interfaces necessárias; a API entre serviços, na porta 8090, não deve ser exposta à Internet.

Confira o endereço do servidor, os domínios e os caminhos de instalação no proxy, no workflow e no script de deploy para que correspondam ao servidor utilizado. Alterar apenas o `.env` não atualiza as referências fixas desses arquivos.

[⬆ Voltar ao topo](#topo)

---

# ▶ Como Executar

Os comandos de administração abaixo são executados no host dos serviços, com a rede XRPL já operacional.

## 1. Iniciar os serviços

```bash
cd deploy/services
docker compose pull
docker compose up -d
docker compose ps
```

Os cinco serviços usam a mesma imagem e volumes separados:

| Serviço | Papel | Porta HTTP no host | Nó XRPL |
|---|---|---|---|
| `loan-broker` | Originador | `127.0.0.1:8081` | `val-1:5005` |
| `depositante` | Depositante | `127.0.0.1:8082` | `obs:5005` |
| `tomador` | Tomador | `127.0.0.1:8083` | `obs:5005` |
| `emissor-de-credenciais` | Emissor de Credenciais | `127.0.0.1:8084` | `obs:5005` |
| `verificador` | Verificador | `127.0.0.1:8085` | `obs:5005` |

As portas de loopback são internas ao host; o acesso externo ocorre pelo proxy HTTPS em `https://<servico>.<dominio>/poc-pistis/`. A comunicação entre serviços utiliza a porta 8090 na rede Docker e exige `PISTIS_PEER_TOKEN`.

Para verificar um serviço:

```bash
curl https://<servico>.<dominio>/poc-pistis/health
```

Essa rota verifica a vida da API, não o consenso nem a disponibilidade do nó XRPL.

## 2. Financiar as contas

Em uma sessão administrativa com acesso RPC à rede privada, execute a partir da raiz do projeto:

```bash
python deploy/services/fund-accounts.py --url <url-json-rpc> --amount 1000
```

O script transfere 1.000 XRP de teste da conta gênese para cada um dos cinco papéis e informa o resultado validado. Repetir o comando transfere o valor novamente. A `GENESIS_SEED` fica no ambiente administrativo, nunca nos serviços.

## 3. Roteiro de execução pela interface

Com os serviços disponíveis, as contas financiadas e a interface publicada apontando para as APIs, execute as quatro etapas abaixo. As operações da interface chamam o backend do papel correspondente. Confirme as operações quando solicitado e aguarde a conclusão antes de prosseguir. Se um identificador ainda não aparecer, use **Atualizar contexto**.

O exemplo utiliza cobertura de **100 XRP**, depósito de **500 XRP** e empréstimo de **100 XRP**, em uma parcela e sem juros. Esses valores deixam margem para reservas e taxas nas contas financiadas com 1.000 XRP. Use contas e objetos próprios do experimento, sem repetir a criação de objetos já registrados.

### 3.1. Configuração de identidade

1. **Emissor de Credenciais → DID → Publicar metodologia:** utilize o catálogo do projeto deixando o arquivo vazio, ou envie o catálogo desejado. A operação publica as regras por tipo e o catálogo que as referencia.
2. **Emissor de Credenciais → DID → Publicar lista de status:** publique a lista de revogação antes da primeira emissão.
3. **Emissor de Credenciais → DID → Publicar DID:** deixe o arquivo vazio para gerar o documento da conta com as referências à metodologia e à lista de status.
4. **Verificador → Política → Consultar política:** confira os pares Emissor–tipo configurados em `politica.json`. Eles devem incluir o Emissor e os tipos utilizados neste roteiro.
5. **Verificador → Política → Publicar política:** publique o documento que declara quais VCs o Verificador aceita atestar.
6. **Verificador → DID → Publicar DID:** gere o documento com a chave de assinatura e a referência à política publicada.
7. **Depositante e Tomador → DID → Publicar DID:** realize a operação em cada papel, deixando o arquivo vazio para gerar o documento com a chave Ed25519 e a chave X25519 do titular.
8. **Originador → DID → Publicar DID:** registre também sua identidade. Esse registro não é requisito para a criação do empréstimo.

### 3.2. Configuração do Lending Protocol

1. **Originador → Política:** confira ou edite as regras de Depositantes e Tomadores e clique em **Salvar regras**. Informe o **Verificador**, não o Emissor da VC, como emissor on-chain. Para este exemplo, aceite `PISTIS:DEPOSITOR:v1` para o Depositante e `PISTIS:CREDIT-ELIG:B:v1` para o Tomador. Salvar o JSON não altera domínios já criados.
2. **Originador → Domínios → Criar domínio do Depositante:** selecione o par Verificador–`PISTIS:DEPOSITOR:v1` e confirme.
3. **Originador → Domínios → Criar domínio do Tomador:** selecione o par Verificador–`PISTIS:CREDIT-ELIG:B:v1` e confirme.
4. **Originador → Vault → Criar Vault privado:** confira `DomainID` e `BorrowerDomainID`; mantenha o limite do Vault em **100.000 XRP** e crie o objeto.
5. **Originador → LoanBroker → Registrar LoanBroker:** confira o `VaultID` e mantenha o **Limite total de crédito** em **10.000 XRP**.
6. **Originador → Cobertura → Depositar cobertura:** confira o `LoanBrokerID` e informe **100 XRP**.

### 3.3. Autorização e consulta do Depositante

1. **Depositante → Consultar Vault:** informe ou confira o `VaultID` e consulte os pares aceitos pelos domínios antes de solicitar a credencial.
2. **Depositante → DID → Consultar e baixar DID e metodologia do Emissor:** informe a conta do Emissor de Credenciais e consulte sua metodologia. Essa conta é distinta da conta do Verificador listada no domínio.
3. **Depositante → Solicitar VC:** selecione o Emissor e o tipo `PISTIS:DEPOSITOR:v1`. A VP de evidências é opcional; deixe o arquivo vazio para o teste mínimo e clique em **Solicitar VC**.
4. **Emissor de Credenciais → Verificar Pedidos → Verificar pedidos:** abra o pedido do Depositante e clique em **Usar pedido na emissão**.
5. **Emissor de Credenciais → Emitir VC:** confira o solicitante e o tipo; deixe a expiração vazia para utilizar a validade da metodologia e clique em **Emitir VC**. A VC cifrada é entregue ao Depositante, sem criar Credential no ledger.
6. **Depositante → VCs recebidas → Consultar VCs recebidas:** selecione a VC emitida e clique em **Solicitar atestação ao Verificador**. O serviço obtém o desafio e envia a VP assinada automaticamente.
7. **Verificador → Credenciais → Pedidos de atestação:** selecione a apresentação do Depositante e clique em **Verificar e criar Credential**. Aguarde o registro da atestação no ledger.
8. **Depositante → Credenciais Pendentes → Consultar credenciais pendentes:** selecione a Credential emitida pelo Verificador e clique em **Aceitar credencial**.
9. **Depositante → Depósito → Depositar:** confira o `VaultID`, informe **500 XRP** e confirme.
10. **Depositante → Verificar Credenciais:** confira a Credential aceita. A consulta de carteira pode ser realizada novamente após a originação, para exibir o empréstimo e o recibo disponíveis.

### 3.4. Autorização do Tomador e ciclo do empréstimo

1. **Tomador → Consultar Vault:** confira o `VaultID` e a política de Tomadores antes de solicitar a VC.
2. **Tomador → DID → Consultar e baixar DID e metodologia do Emissor:** informe a conta do Emissor e confira a metodologia para a classe B.
3. **Tomador → Solicitar VC:** selecione o Emissor e `PISTIS:CREDIT-ELIG:B:v1`; deixe a VP opcional vazia e solicite a VC.
4. **Emissor de Credenciais → Verificar Pedidos:** abra o pedido do Tomador e clique em **Usar pedido na emissão**.
5. **Emissor de Credenciais → Emitir VC:** confira os dados. Para o exemplo, deixe expiração, limite recomendado, prazo máximo e data da avaliação vazios, utilizando os padrões da metodologia: classe B, limite de **500 XRP**, prazo máximo de **180 dias** e validade de **60 dias**. Clique em **Emitir VC**.
6. **Tomador → VCs recebidas → Consultar VCs recebidas:** selecione a VC e clique em **Solicitar atestação ao Verificador**.
7. **Verificador → Credenciais → Pedidos de atestação:** selecione a apresentação do Tomador e clique em **Verificar e criar Credential**.
8. **Tomador → Credenciais Pendentes:** consulte, selecione a Credential e clique em **Aceitar credencial**.
9. **Originador → Verificação do Tomador → Gerar desafio:** confira a conta do Tomador e o `VaultID`.
10. **Tomador → Apresentar Credencial → Apresentar credencial:** deixe os campos vazios para utilizar a última VC recebida e o desafio aberto do Originador. Execute esta etapa antes de o desafio expirar.
11. **Originador → Verificação do Tomador → Verificações recebidas:** selecione a apresentação e clique em **Verificar apresentação selecionada**. Confira a aprovação, o limite e o prazo obtidos da VC.
12. **Originador → Originação → Criar Proposta:** confira o `LoanBrokerID` e a conta do Tomador; informe **100 XRP**, **1 parcela**, intervalo **01:00:00** em `DD:HH:MM` e juros **0%**. Clique em **Preparar e assinar proposta**. O intervalo de um dia define o vencimento da parcela única.
13. **Tomador → Originação → Consultar Propostas:** selecione a proposta recebida, revise os termos e clique em **Aceitar proposta selecionada**. Essa operação acrescenta a assinatura do Tomador e submete `LoanSet` ao ledger.
14. **Tomador → Consultar Empréstimo → Consultar empréstimo:** confira o `LoanID`, os valores e os campos `CredentialIssuer` e `CredentialType` registrados.
15. **Depositante → Consultar carteira → Consultar carteira:** confira `VaultID` e `LoanBrokerID` e consulte o empréstimo e o recibo atual da atestação. Os limites dessa consulta estão descritos na seção API.
16. **Tomador → Pagamento → Pagar empréstimo:** confira o `LoanID` e informe **100 XRP** para quitar o empréstimo do exemplo, sem juros ou taxas contratuais. Consulte novamente o Loan para confirmar a ausência de saldo e parcelas pendentes.
17. **Tomador → Encerramento → Encerrar empréstimo:** exclua o Loan quitado. A liquidez permanece no Vault; não é necessário realizar saque ao final do roteiro.

O roteiro usa o Originador como primeiro signatário, mas a interface também permite iniciar a proposta pelo Tomador e aceitá-la pelo Originador. Enquanto uma proposta aguarda aceite, não realize outra transação da conta que a preparou.

Pedidos, VCs cifradas, desafios, VPs e propostas circulam pela API interna entre os papéis. Cada parte mantém sua cópia das propostas. A transação parcialmente assinada não é registrada no ledger; só a operação completa é submetida.

A verificação do Tomador pelo Originador pode ser reutilizada durante `PISTIS_VERIFICATION_MAX_AGE` (padrão: 3.600 segundos). Antes de assinar a proposta, o Originador reconfere o status da VC, o vínculo com a atestação e os limites de valor e prazo. O desafio da VP tem uso único e validade de `PISTIS_CHALLENGE_TTL` (padrão: 300 segundos).

O Emissor revoga VCs pela lista de status e atualiza o DID. A reemissão revoga as VCs anteriores do mesmo titular e papel, inclusive de outro tipo. O Verificador executa manualmente `sync_attestations` para excluir as Credentials cujas VCs foram revogadas ou expiraram. Até a sincronização, uma revogação da VC não equivale à exclusão da Credential; a expiração registrada é aplicada pelo próprio ledger. Empréstimos já originados continuam sujeitos às suas regras de pagamento e encerramento.

## Atualizar a implantação

O workflow [services-image.yml](.github/workflows/services-image.yml) executa testes unitários, constrói a imagem e publica as tags `main` e `sha-<commit>` no GHCR. É acionado manualmente ou por pushes no `main` que alterem os caminhos definidos no workflow; uma mudança apenas no README não dispara esse build.

Após o build, o job de deploy conecta ao host por SSH e executa `deploy/services/deploy.sh`. O script atualiza o código por avanço direto, baixa a imagem e recria os serviços necessários. O destino SSH é fixo no workflow e utiliza o secret `VPS_SSH_KEY` do environment `producao`.

Para atualizar manualmente, com o código e a configuração já preparados no servidor:

```bash
cd deploy/services
docker compose pull
docker compose up -d
docker compose ps
```

Use `PISTIS_IMAGE_TAG=sha-<commit>` para selecionar uma revisão publicada. Alterações de segredos, proxy, certificados ou infraestrutura exigem administração própria; não são provisionadas pelo build da imagem.

## Persistência

Cada serviço monta seu volume em `/data`, com estado, caixas de entrada, documentos e logs próprios. Os caminhos abaixo são internos a esse volume:

| Arquivo | Conteúdo |
|---|---|
| `/data/state.json` | Identificadores e referências mantidos pelo serviço |
| `/data/proposals.jsonl` | Cópia das propostas do Originador ou Tomador |
| `/data/loan_broker/rules.json` | Regras usadas pelo Originador |
| `/data/emissor_de_credenciais/pending.jsonl` | Pedidos e preparação das emissões |
| `/data/emissor_de_credenciais/issued.jsonl` | VCs emitidas e situação de revogação |
| `/data/emissor_de_credenciais/upload/<pedido>.vp.json` | VP opcional anexada ao pedido |
| `/data/<titular>/vcs.jsonl` | VCs cifradas recebidas pelo titular |
| `/data/<papel>/documentos/<digest>.json` | Documentos públicos publicados pelo papel |
| `/data/verificador/politica.json` | Política de emissores e tipos aceitos |
| `/data/<papel>/challenges.jsonl`, `presentations.jsonl`, `verifications.jsonl` | Desafios, apresentações e verificações do Originador ou Verificador |
| `/data/verificador/attestations.jsonl` | Registro das atestações e seus recibos |
| `/data/<papel>/logfile.jsonl` | Logs de operações |
| `/data/http-logfile.jsonl` | Logs de acesso HTTP |
| `/data/<papel>/download/` | Documentos baixados pelo serviço |

Os nomes iguais em volumes diferentes não representam arquivos compartilhados. Os serviços consultam o estado público do Originador pela API interna. A persistência do ledger é independente dos volumes do backend; preserve ambos e as configurações privadas para retomar o experimento.

[⬆ Voltar ao topo](#topo)

---

# 🔌 API

| Rota | Função |
|---|---|
| `GET /poc-pistis/api/context?role=<papel>` | Contas, estado público, políticas e identidade do papel |
| `POST /poc-pistis/api/<papel>/<operacao>` | Executa a operação; corpo JSON com valores em texto |
| `GET /poc-pistis/documentos/<digest>` | Documento público, sem token, conferível pelo resumo |
| `GET /poc-pistis/health` | Verificação de vida da API, sem token |

Os papéis nas URLs são `loan-broker`, `depositante`, `tomador`, `emissor-de-credenciais` e `verificador`. Cada serviço executa apenas operações do próprio papel. As respostas das operações usam `{"result": ...}` ou `{"error": ...}`.

| Papel | Operações principais |
|---|---|
| Todos | `upload_did`, `consult_did`, `download_did`, `consult_account`, `consult_logs` |
| Originador | `consult_rules`, `save_rules`, `create_depositante_domain`, `create_tomador_domain`, `create_private_vault`, `set_loan_broker`, `deposit_cover`, `consult_domain`, `consult_vault` |
| Originador | `issue_challenge`, `list_presentations`, `verify_presentation`, `prepare_loan`, `list_proposals`, `accept_proposal`, `discard_proposal` |
| Emissor | `upload_methodology`, `publish_status_list`, `list_requests`, `consult_request`, `download_vp`, `issue_credential`, `consult_credentials`, `revoke_credential` |
| Verificador | `consult_policy`, `publish_policy`, `issue_challenge`, `list_presentations`, `verify_and_attest`, `list_attestations`, `sync_attestations`, `revoke_attestation` |
| Depositante e Tomador | `request_credential`, `list_vcs`, `download_vc`, `request_attestation`, `pending_credentials`, `accept_credential`, `active_credentials`, `consult_vault`, `consult_issuer` |
| Depositante | `deposit`, `withdraw`, `consult_portfolio` |
| Tomador | `present_credential`, `prepare_loan`, `list_proposals`, `sign_submit_loan`, `discard_proposal`, `consult_loan`, `pay_loan`, `delete_loan` |

O pedido de VC pode incluir uma VP de evidências, opcional e privada do Emissor. A VP usada na atestação é outra apresentação, produzida pelo titular sobre o desafio do Verificador. No Tomador há ainda uma apresentação específica ao Originador.

`verify_and_attest` registra a Credential com o Verificador como emissor e a URI do recibo. Uma atestação já existente para a mesma VC não gera nova transação; outra VC do mesmo titular e tipo exige exclusão e recriação da Credential, seguida de novo aceite pelo titular.

`consult_portfolio` lê as políticas, os emissores e metodologias e os empréstimos do `LoanBrokerID` informado ou recuperado do estado. Atualmente não descobre todos os Originadores apenas pelo `VaultID` e busca o recibo na Credential atual: uma exclusão impede essa leitura e uma substituição pode apontar para uma VC posterior à originação. A operação não reconstrói a atestação histórica de cada Loan.

| Variável | Uso |
|---|---|
| `PISTIS_ROLE` | Papel exclusivo do serviço |
| `PISTIS_JSON_RPC_URL` | Nó XRPL consultado pelo serviço |
| `PISTIS_DID_NETWORK_ID` | Identificador da rede nos DIDs; deve corresponder à instância |
| `PISTIS_PUBLIC_DOMAIN` | Domínio dos documentos e serviços publicados |
| `PISTIS_CORS_ORIGINS` | Origens do frontend autorizadas para chamadas do navegador |
| `PISTIS_API_TOKEN` | Quando definido, exige `Authorization: Bearer <token>` |
| `PISTIS_ALLOWED_HOSTS` | Hosts aceitos pela API, além dos endereços de loopback na porta do serviço |
| `PISTIS_PEER_TOKEN` | Token compartilhado da API interna |
| `PISTIS_PEER_<PAPEL>_URL` | Endereço interno do serviço de outro papel |
| `PISTIS_COUNTERPARTY_PREFIX` | Prefixo de assinatura da contraparte; padrão `53545800` |

Se `fixCleanup3_4_0` estiver ativo na rede, configure `PISTIS_COUNTERPARTY_PREFIX=43505400`. As seeds permanecem nos serviços; a API não implementa sessões individuais de usuários. Sem `PISTIS_API_TOKEN`, quem alcança a API pode operar a conta do papel. CORS restringe o navegador, mas não substitui autenticação nem bloqueia clientes sem o cabeçalho `Origin`.

As operações e parâmetros estão em [src/pistis/web/api.py](src/pistis/web/api.py) e nos casos de uso de `src/pistis/application/`.

[⬆ Voltar ao topo](#topo)

---


# 💻 Modo local

Para desenvolver ou conferir a lógica sem a rede distribuída, o modo local executa um nó standalone com a mesma imagem do `xrpld` e a API num único processo, com as cinco contas do `.env` da raiz. Requer Docker, Python e GNU Make.

```bash
make env     # cria a .venv, instala as dependências e copia .env.example para .env
make up      # nó standalone (docker/compose.yaml) e o serviço que fecha os ledgers
make fund    # 10.000 XRP da gênese para cada um dos cinco papéis
make run     # API em http://localhost:8080/poc-pistis/api/ (PORT=<n> troca a porta)
```

`make help` lista os comandos; `make stop`, `make down`, `make reset` e `make purge` param ou limpam o ambiente, os dois últimos com confirmação. O modo local fecha ledgers por solicitação e não se presta a medir latência.

## Fluxo do Verificador

`tests/fluxo/verificador.py` percorre o modelo inteiro num nó, chamando as operações da API. O script cria em memória contas Ed25519 novas para os cinco papéis e chaves X25519 para os titulares; do `.env` usa só `GENESIS_SEED`. Seeds e chaves privadas não vão para disco nem para a saída.

```bash
PYTHONPATH=. .venv/bin/python -m tests.fluxo.verificador            # nó em PISTIS_JSON_RPC_URL (padrão 127.0.0.1:5005)
```

| Cenário | Resultado esperado |
|---|---|
| S1 preparação | Metodologia, lista de status, DIDs, domínios com o Verificador, Vault privado, LoanBroker e cobertura |
| S2 Depositante | VC → atestação → `Credential` com `Issuer` = Verificador e `URI` = recibo → aceite → `VaultDeposit` |
| S3 Tomador | VC → atestação → aceite → VP ao Originador → `LoanSet` (Loan com `CredentialIssuer` = Verificador) → `LoanPay` → `LoanDelete` |
| S4 rebaixamento | Reemissão com limite menor revoga a VC antiga; Verificador e Originador recusam a antiga; proposta acima do novo limite recusada |
| S5 revogação | `revoke_credential` → `sync_attestations` apaga a `Credential` → `LoanSet` sem a verificação do Originador recusado pelo ledger (`tecNO_PERMISSION`) |
| S6 Emissor fora da política | O Verificador recusa a VC de um segundo Emissor |
| S7 `Credential` de quem não está no domínio | `LoanSet` sem a verificação do Originador recusado pelo ledger (`tecNO_PERMISSION`) |
| P01 exposição | Nenhum valor da avaliação (limite, prazo, data) no estado, nos metadados, nos DIDs e nos documentos públicos |
| P02 recibo | O `URI` da `Credential` aponta o recibo; o recibo não contém a avaliação e a VC não é publicada |
| P03 apresentação | O Originador lê a VC só pela VP do titular; uma VP adulterada é recusada |
| D1 consulta do Depositante | Domínios, política e DID do Verificador, Emissor e metodologia, par e recibo de cada empréstimo |

O script grava as evidências em `evidence/verificador/<AAAAMMDD-HHMM>/` e termina com código diferente de zero se alguma verificação falhar.

[⬆ Voltar ao topo](#topo)

---

# 📊 Reproduzir a avaliação do Cap. 5

A avaliação da monografia combina três execuções: os cenários do protocolo (`tests/scenarios`), o fluxo do Verificador (`tests/fluxo/verificador.py`) e as métricas (`tests/scenarios/metrics.py`). Cada execução grava `evidence/<rede>/<AAAAMMDD-HHMM>/`, com um JSON por cenário (transações, códigos, hashes, ledgers e verificações) e um `summary.md`. O diretório `evidence/` guarda só as execuções citadas no texto.

## Imagens

| Rede | Imagem do `xrpld` | Origem |
|---|---|---|
| PoC (777) e linha de base (778) | `ghcr.io/brunolima2696/xrpld@sha256:289c42c4…` | `xrpl-module`, commit `7b675588a`; a 778 veta o `PistisLending` |
| XLS-66.7.2 (779) | `ghcr.io/brunolima2696/xrpld@sha256:2f5bf67b…` | `xrpl-module`, branch `pistis-on-develop` (commit `250b73a14`): `develop` do `rippled` (`d91e7475b`) com a extensão inerte e `LendingProtocolV1_2` suportada |
| Modo local | a mesma da PoC | `docker/compose.yaml` |

## Redes

| Perfil (`--network`) | Rede | Como subir | RPC esperado |
|---|---|---|---|
| `pistis` | 777, 5 validadores (um por máquina) e observador | [`deploy/network/README.md`](deploy/network/README.md) | túneis `5005` (val-1), `5015`, `5025`, `5045`, `5055` (val-2…val-5) e `5035` (obs) |
| `baseline` | 778, 3 validadores, sem `PistisLending` | `./gen-keys.sh baseline` e `compose.baseline.yaml` | `6005` |
| `v12` | 779, 3 validadores, XLS-66.7.2 | `./gen-keys.sh v12` e `compose.v12.yaml` | `7005` |
| `devnet` | Devnet pública do XRP Ledger | nada a subir | `s.devnet.rippletest.net` |
| `local` | nó único do modo local (`make up`) | [Modo local](#-modo-local) | `5005` |

O perfil `local` usa os resultados esperados da rede Pistis e dispensa os túneis: o próprio nó responde pelo observador no A04, e não há comparação de hash entre nós. É o caminho mais curto para conferir a lógica; a rede de cinco validadores acrescenta o consenso.

Túneis para a rede da PoC, a partir de uma máquina com acesso SSH à vps (as VMs só aceitam SSH vindo dela):

```bash
ssh -f -N -L 5005:127.0.0.1:5005 -L 5035:127.0.0.1:5035 vps
ssh -f -N -J vps -L 5015:127.0.0.1:5005 ubuntu@<val-2>     # idem 5025, 5045 e 5055 para val-3, val-4 e val-5
```

## Comandos

Com a `.venv` ativa e o `GENESIS_SEED` da rede no `.env`, na raiz do projeto:

```bash
PYTHONPATH=. python -m tests.scenarios.run --network pistis        # A01–A07, C01–C11 (ou --network local)
PYTHONPATH=. python -m tests.scenarios.run --network baseline      # C01–C07 aceitos e BASE01
PYTHONPATH=. python -m tests.scenarios.run --network devnet         # C01–C07 aceitos
PYTHONPATH=. python -m tests.scenarios.run --network v12            # X01–X06
PYTHONPATH=. python -m tests.fluxo.verificador                      # S1–S7, P01–P03, D1 no nó de PISTIS_JSON_RPC_URL
for i in 1 2 3 4 5; do PYTHONPATH=. python -m tests.scenarios.run --network pistis --only A01; sleep 61; done
PYTHONPATH=. python -m tests.scenarios.metrics --since <primeira rodada> --network pistis
```

As rodadas de A01 (C01 na linha de base, X01 na 779) alimentam as métricas: latência de `LoanSet` da submissão à validação, taxas das transações do Tomador, reserva e tamanho serializado do Vault, do LoanBroker e do Loan. O `sleep 61` separa os diretórios, nomeados por minuto. Rode as métricas logo depois das rodadas, enquanto o nó ainda guarda o ledger de cada `LoanSet`.

## Cenários, texto e evidências

| Cenários | Seção do Cap. 5 | Evidência |
|---|---|---|
| A01–A07, C01–C11 na rede da PoC | Cenários de autorização e de rejeição; quadro de resultados do protocolo | `evidence/pistis/20261207-1916` |
| C01–C07 e BASE01 na linha de base | idem | `evidence/baseline/20261207-0222` |
| C01–C07 na Devnet | idem | `evidence/devnet/20261207-0242` |
| X01–X06 no XLS-66.7.2 | Comparação com o XLS-66 atual e o XLS-66.7.2 | `evidence/v12/20261207-2249` |
| S1–S7, P01–P03, D1 | Cenários do fluxo com o Verificador e de confidencialidade; quadro de resultados da aplicação | `evidence/verificador/20261207-1937` |
| Rodadas de A01, C01 e X01 | Quadro de métricas | `evidence/pistis/20261207-1937` a `-1946`; `evidence/baseline/20261207-0311` a `-0323`; `evidence/v12/20261207-2257` a `-2307` |

Os resultados (códigos e verificações) são determinísticos para a mesma imagem e os mesmos amendments; hashes, números de ledger e latências mudam a cada execução.

[⬆ Voltar ao topo](#topo)

---


# 🧹 Limpeza

No host do backend, a partir de `deploy/services/`:

| Comando | Efeito |
|---|---|
| `docker compose stop` | Para os serviços, preservando containers, volumes e imagens |
| `docker compose up -d` | Inicia ou recria os serviços conforme a configuração e as imagens disponíveis |
| `docker compose down` | Remove containers e rede gerenciada pelo Compose; preserva os volumes e imagens |

A rede `pistis-network_pistis` é externa ao Compose dos serviços e não é removida por ele. Esses comandos não param os nós XRPL nem apagam o ledger.

Remover os volumes do backend elimina pedidos, VCs recebidas, propostas, atestações, documentos e logs dos papéis, mas não desfaz os objetos já existentes no ledger. Não use `down -v` como reinicialização do experimento sem planejar a recuperação desses vínculos. Faça backup dos volumes e dos arquivos privados antes de qualquer exclusão; uma atualização de imagem não exige apagar volumes.

[⬆ Voltar ao topo](#topo)

---

# 📄 Código-fonte

- [Backend Pistis / xrpl-tcc](https://github.com/brunolima2696/xrpl-tcc)
- [Fork do rippled / xrpl-module](https://github.com/brunolima2696/xrpl-module)

[⬆ Voltar ao topo](#topo)
