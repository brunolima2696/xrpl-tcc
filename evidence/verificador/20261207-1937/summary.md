# Fluxo do Verificador — nó local

Endpoint `http://127.0.0.1:5005` (`3.4.0-rc1`). Gerado em 2026-12-07T22:37:57.648138+00:00.

| ID | cenário | verificações | ok |
|---|---|---|---|
| S1 | Preparação: contas, metodologia, lista de status, DIDs, domínios, Vault e LoanBroker | 17/17 | sim |
| S2 | Depositante: VC, atestação pelo Verificador, aceite e depósito | 14/14 | sim |
| S3 | Tomador: VC, atestação, VP ao Loan Broker, LoanSet, pagamento e LoanDelete | 12/12 | sim |
| S4 | Rebaixamento: reemissão com limite menor; VC antiga recusada | 20/20 | sim |
| S5 | Revogação: sync_attestations apaga a Credential e o ledger recusa o LoanSet | 11/11 | sim |
| S6 | Emissor fora da política do Verificador | 3/3 | sim |
| S7 | Credential emitida direto por quem não está no domínio | 5/5 | sim |
| P01 | Confidencialidade: nenhum valor da avaliação nos artefatos públicos do fluxo de referência | 5/5 | sim |
| P02 | Confidencialidade: o URI conduz apenas ao recibo, e a VC não é pública | 5/5 | sim |
| P03 | Confidencialidade: o Originador lê a VC pela VP e a prova do Emissor protege o conteúdo | 3/3 | sim |
| D1 | Consulta do Depositante a partir do VaultID | 6/6 | sim |

Códigos do ledger nos LoanSet montados sem o gate off-chain:

- S5: `tecNO_PERMISSION` (LoanSet sem o gate após a revogação, hash `61D4CE2AAC006678B2F537BD94BCFCD557082DCFA42838D09D2AFD8CD97F99F0`)
- S7: `tecNO_PERMISSION` (LoanSet sem o gate com Credential do Emissor, hash `B22A8CF2048E77B00B93676CB7B5D6AE704E2F2F9EC4AB2B4481C1C3DAEEE49C`)

Observações:

- S1: fork atual: o LoanSet não leva VaultID
- S6: Context separado (estado, pedidos e caixas próprios) com a seed do papel Emissor trocada pela de um segundo Emissor e a do Tomador por um Tomador novo; Verificador e política são os da execução
- P03: VP assinada pelo Tomador com a VC alterada (limite 999 XRP) e prova do Emissor original.

11 de 11 cenários conforme o esperado.
