"""Cenários do XLS-66.7.2 (Private Loan Broker), para comparação com o PistisLending no Cap. 5.

Rodam só na rede v12 (network_id 779): LendingProtocolV1_1 e V1_2 ativos e PistisLending desligado.
A política de Tomadores fica no LoanBroker privado (DomainID), e não no Vault, e o Vault é fechado
(exigência da V1_1): depósito na subscrição, LoanSet na fase de investimento. Cada cenário espelha
um cenário da rede Pistis, indicado em `pistis`.
"""

from tests.scenarios.evidence import created
from tests.scenarios.fixtures import (
    TYPE_B, TYPE_DEP, credential_accept, credential_create, create_vault, deposit_tx, domain_tx, drops,
    issue, new_accounts, originate, wait_close_time_after,
)

TF_LOAN_BROKER_PRIVATE = 0x00010000
ZERO_ID = "0" * 64


def private_fixture(ctx):
    """Depositante habilitado, Vault fechado e LoanBroker privado cujo DomainID aceita (emissor_1, B)."""
    new_accounts(ctx, "emissor_1", "emissor_externo", "loan_broker", "depositante", "tomador")
    xrp = ctx.network["xrp"]
    dep_out, bor_out, alt_out, _ = ctx.batch([
        ("domínio de Depositantes", domain_tx(ctx, [("emissor_1", TYPE_DEP)]), "loan_broker"),
        ("domínio de Tomadores", domain_tx(ctx, [("emissor_1", TYPE_B)]), "loan_broker"),
        ("segundo domínio de Tomadores", domain_tx(ctx, [("emissor_externo", TYPE_B)]), "loan_broker"),
        ("emissor_1 emite DEPOSITOR para depositante",
         credential_create("emissor_1", ctx.addr("depositante"), TYPE_DEP), "emissor_1"),
    ])
    ctx.send("depositante aceita DEPOSITOR", credential_accept(ctx.addr("emissor_1"), TYPE_DEP), "depositante")
    fx = {"depositor_domain": created(dep_out["meta"], "PermissionedDomain")[0],
          "borrower_domain": created(bor_out["meta"], "PermissionedDomain")[0],
          "second_domain": created(alt_out["meta"], "PermissionedDomain")[0]}
    fx["vault_id"], fx["subscription"] = create_vault(ctx, "loan_broker", fx["depositor_domain"])
    broker_out, _ = ctx.batch([
        ("LoanBrokerSet privado com DomainID", {
            "TransactionType": "LoanBrokerSet", "VaultID": fx["vault_id"], "Flags": TF_LOAN_BROKER_PRIVATE,
            "DomainID": fx["borrower_domain"], "DebtMaximum": drops(xrp["debt_max"]),
            "CoverRateMinimum": 10000, "CoverRateLiquidation": 25000, "ManagementFeeRate": 0}, "loan_broker"),
        ("VaultDeposit", deposit_tx(fx["vault_id"], xrp["deposit"]), "depositante"),
    ])
    fx["broker_id"] = created(broker_out["meta"], "LoanBroker")[0]
    ctx.send("LoanBrokerCoverDeposit", {"TransactionType": "LoanBrokerCoverDeposit",
             "LoanBrokerID": fx["broker_id"], "Amount": drops(xrp["cover"])}, "loan_broker")
    broker = ctx.ledger.entry(index=fx["broker_id"]) or {}
    ctx.check("LoanBroker privado com o domínio de Tomadores",
              bool(broker.get("Flags", 0) & TF_LOAN_BROKER_PRIVATE) and broker.get("DomainID") == fx["borrower_domain"],
              {k: broker.get(k) for k in ("Flags", "DomainID")})
    ctx.objects["fixture"] = dict(fx)
    return fx


def investment_phase(ctx, fx):
    wait_close_time_after(ctx, fx["subscription"], "início da fase de investimento")


def broker_domain(ctx, fx, domain_id, label):
    return ctx.send(label, {"TransactionType": "LoanBrokerSet", "VaultID": fx["vault_id"],
                            "LoanBrokerID": fx["broker_id"], "DomainID": domain_id}, "loan_broker", expect=None)


def x01(ctx):
    fx = private_fixture(ctx)
    issue(ctx, "emissor_1", "tomador", TYPE_B)
    investment_phase(ctx, fx)
    outcome = originate(ctx, fx)
    ctx.obtained = outcome["code"]
    if outcome["code"] == "tesSUCCESS":
        loan = ctx.objects["LoanSet"]["loan"]
        fields = {k: loan.get(k) for k in ("CredentialIssuer", "CredentialType")}
        ctx.objects["par_no_loan"] = fields
        ctx.check("o Loan não registra a credencial que autorizou a originação",
                  fields == {"CredentialIssuer": None, "CredentialType": None}, fields)


def rejection(prepare):
    def run(ctx):
        fx = private_fixture(ctx)
        prepare(ctx)
        investment_phase(ctx, fx)
        ctx.obtained = originate(ctx, fx)["code"]
    return run


def x04(ctx):
    expiration = None

    def prepare(ctx):
        nonlocal expiration
        expiration = ctx.ledger.close_time() + 20
        issue(ctx, "emissor_1", "tomador", TYPE_B, expiration=expiration)
    rejection(prepare)(ctx)
    ctx.objects["expiration"] = expiration


def x05(ctx):
    fx = private_fixture(ctx)
    issue(ctx, "emissor_1", "tomador", TYPE_B)
    investment_phase(ctx, fx)
    loan = originate(ctx, fx)
    if loan["code"] != "tesSUCCESS":
        ctx.obtained = f"LoanSet {loan['code']}"
        return
    outcome = broker_domain(ctx, fx, fx["second_domain"], "LoanBrokerSet troca o DomainID com empréstimo ativo")
    ctx.obtained = outcome["code"]
    broker = ctx.ledger.entry(index=fx["broker_id"]) or {}
    ctx.check("o LoanBroker passou a referenciar o segundo domínio",
              broker.get("DomainID") == fx["second_domain"], broker.get("DomainID"))


def x06(ctx):
    fx = private_fixture(ctx)
    issue(ctx, "emissor_1", "tomador", TYPE_B)
    outcome = broker_domain(ctx, fx, ZERO_ID, "LoanBrokerSet remove o DomainID (valor zero)")
    ctx.obtained = outcome["code"]
    broker = ctx.ledger.entry(index=fx["broker_id"]) or {}
    ctx.check("o LoanBroker ficou sem DomainID", "DomainID" not in broker, broker.get("DomainID"))
    investment_phase(ctx, fx)
    after = originate(ctx, fx, label="LoanSet após a remoção")
    ctx.objects["loanset_apos_remocao"] = after["code"]
    ctx.check("sem DomainID, o LoanBroker privado não origina (tecNO_AUTH)", after["code"] == "tecNO_AUTH",
              after["code"])


def scenario(sid, pistis, condition, expected, run):
    return {"id": sid, "condition": condition, "criterion": f"Comparação com {pistis}.",
            "description": f"{condition} Espelha {pistis} da rede Pistis.",
            "expected": {"v12": expected}, "run": run}


PRIVATE_BROKER_SCENARIOS = [
    scenario("X01", "A01/A03", "Tomador com credencial aceita pelo domínio do LoanBroker privado.",
             "tesSUCCESS", x01),
    scenario("X02", "C01", "O Tomador não possui credencial.", "tecNO_AUTH", rejection(lambda ctx: None)),
    scenario("X03", "C05", "A credencial é de Emissor não reconhecido pelo domínio.", "tecNO_AUTH",
             rejection(lambda ctx: issue(ctx, "emissor_externo", "tomador", TYPE_B))),
    scenario("X04", "C03", "A credencial está expirada.", "tecEXPIRED", x04),
    scenario("X05", "C10", "Troca do DomainID do LoanBroker com empréstimo ativo.", "tesSUCCESS", x05),
    scenario("X06", "C11", "Remoção do DomainID do LoanBroker privado.", "tesSUCCESS", x06),
]
