# Fluxo do Verificador — nó local

Endpoint `http://127.0.0.1:5005` (`3.4.0-rc1`). Gerado em 2026-12-04T02:43:16.066358+00:00.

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

- S5: `tecNO_PERMISSION` (LoanSet sem o gate após a revogação, hash `AB1EE917519D28A1D042A0DF1B5CC3923AC3956AE7E02A99DBDADB8A5C95C68A`)
- S7: `tecNO_PERMISSION` (LoanSet sem o gate com Credential do Emissor, hash `837FAA526DE104583E3C831DDC1671BE70BEB415BAC63409A75877F86B430A1D`)

Observações:

- S1: fork atual: o LoanSet não leva VaultID
- S6: Context separado (estado, pedidos e caixas próprios) com a seed do papel Emissor trocada pela de um segundo Emissor e a do Tomador por um Tomador novo; Verificador e política são os da execução

7 de 7 cenários conforme o esperado.
