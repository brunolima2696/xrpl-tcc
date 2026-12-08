# Cenários — rede `v12`

Endpoint: `http://127.0.0.1:7005`. Gerado em 2026-12-08T01:57:35.885189+00:00.

| ID | condição | esperado | obtido | ok |
|---|---|---|---|---|
| X01 | Tomador com credencial aceita pelo domínio do LoanBroker privado. | tesSUCCESS | tesSUCCESS | sim |
| X02 | O Tomador não possui credencial. | tecNO_AUTH | tecNO_AUTH | sim |
| X03 | A credencial é de Emissor não reconhecido pelo domínio. | tecNO_AUTH | tecNO_AUTH | sim |
| X04 | A credencial está expirada. | tecEXPIRED | tecEXPIRED | sim |
| X05 | Troca do DomainID do LoanBroker com empréstimo ativo. | tesSUCCESS | tesSUCCESS | sim |
| X06 | Remoção do DomainID do LoanBroker privado. | tesSUCCESS | tesSUCCESS | sim |

6 de 6 cenários conforme o esperado.
