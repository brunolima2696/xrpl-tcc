<div align="center" id="topo">

# <code><strong>PoC Pistis · Backend<br>XRP Ledger · Lending Protocol</strong></code>

![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![Docker Compose](https://img.shields.io/badge/Docker_Compose-v2-2496ED?style=for-the-badge&logo=docker)
![xrpl-py](https://img.shields.io/badge/xrpl--py-5.0.0-23292F?style=for-the-badge)
![XRP Ledger](https://img.shields.io/badge/XRP_Ledger-PistisLending-23292F?style=for-the-badge&logo=xrp)
![Status](https://img.shields.io/badge/Status-PoC_distribuída-yellow?style=for-the-badge)

</div>

Backend da Prova de Conceito (PoC) do Pistis, executado em serviços por papel e conectado a uma rede privada do XRP Ledger. O backend e os nós são hospedados em instâncias EC2 da AWS; a interface é mantida no repositório [pistis-frontend](https://github.com/brunolima2696/pistis-frontend) e publicada no Netlify. Este documento trata apenas do backend.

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
- [🧹 Limpeza](#-limpeza)
- [📄 Código-fonte](#-código-fonte)

---

# 📁 Estrutura do Projeto

```text
xrpl-tcc/
├── .github/workflows/             # Testes, imagem dos serviços e implantação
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
│   ├── fluxo/                    # Fluxo ponta a ponta pelos casos de uso
│   ├── scenarios/                # Cenários de avaliação do protocolo
│   ├── unit/                     # Testes unitários sem acesso à rede
│   ├── data/                     # Configuração e estado próprios dos testes
│   └── utils/                    # Suporte aos scripts
├── evidence/                     # Evidências por execução e cenário
├── docs/                         # Diagramas e documentação de apoio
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

- Instância EC2 Linux com Docker e Docker Compose v2, Git, Nginx e certificado HTTPS.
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

Transfira os arquivos privados para `deploy/services/env/` no host EC2 e crie `deploy/services/.env` com:

```dotenv
PISTIS_IMAGE_TAG=main
PISTIS_PUBLIC_DOMAIN=<dominio-da-implantacao>
PISTIS_CORS_ORIGINS=https://<site>.netlify.app
```

No Compose, confira os endpoints JSON-RPC, os hosts permitidos e o identificador da rede. O Originador usa `http://val-1:5005`; os demais serviços usam `http://obs:5005`. Esses nomes precisam ser resolvíveis no ambiente implantado. Os serviços recebem `PISTIS_ROLE` e não carregam o `.env` compartilhado da raiz.

Instale a configuração de proxy de `deploy/services/nginx/`, ajustando os domínios, e configure os certificados HTTPS. Publique apenas as interfaces necessárias; a API entre serviços, na porta 8090, não deve ser exposta à Internet.

Confira o endereço do servidor, os domínios e os caminhos de instalação no proxy, no workflow e no script de deploy para que correspondam à instância EC2 utilizada. Alterar apenas o `.env` não atualiza as referências fixas desses arquivos.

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
