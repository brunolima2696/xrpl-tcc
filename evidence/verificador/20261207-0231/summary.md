# Fluxo do Verificador — nó local

Endpoint `http://127.0.0.1:5005` (`3.4.0-rc1`). Gerado em 2026-12-07T05:31:56.207861+00:00.

| ID | cenário | verificações | ok |
|---|---|---|---|
| S1 | Preparação: contas, metodologia, lista de status, DIDs, domínios, Vault e LoanBroker | 17/17 | sim |
| S2 | Depositante: VC, atestação pelo Verificador, aceite e depósito | 14/14 | sim |
| S3 | Tomador: VC, atestação, VP ao Loan Broker, LoanSet, pagamento e LoanDelete | 12/12 | sim |
| S4 | Rebaixamento: reemissão com limite menor; VC antiga recusada | 20/20 | sim |
| S5 | Revogação: sync_attestations apaga a Credential e o ledger recusa o LoanSet | 11/11 | sim |
| S6 | Emissor fora da política do Verificador | 3/3 | sim |
| S7 | Credential emitida direto por quem não está no domínio | 5/5 | sim |

Códigos do ledger nos LoanSet montados sem o gate off-chain:

- S5: `tecNO_PERMISSION` (LoanSet sem o gate após a revogação, hash `4C8A8A442057294D719E203E92AB79B73BF6D02E7F3FE94DBB1335C32B4D0C65`)
- S7: `tecNO_PERMISSION` (LoanSet sem o gate com Credential do Emissor, hash `858BCCB672C5A69CDB1655F1517F68BE6368DAC9FBA3E780CC9F0F8E49CC6671`)

Observações:

- S1: fork atual: o LoanSet não leva VaultID
- S6: Context separado (estado, pedidos e caixas próprios) com a seed do papel Emissor trocada pela de um segundo Emissor e a do Tomador por um Tomador novo; Verificador e política são os da execução

7 de 7 cenários conforme o esperado.
