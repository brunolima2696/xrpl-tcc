"""Métricas do quadro comparativo do Cap. 5, a partir das rodadas de referência gravadas em evidence/.

    PYTHONPATH=. python -m tests.scenarios.metrics [--since AAAAMMDD-HHMM] [--network pistis,baseline,v12]

Para cada rede, lê as rodadas do cenário de referência (A01 na rede Pistis, C01 na linha de base e X01
na rede do XLS-66.7.2) gravadas a partir de --since e informa a latência de LoanSet (da submissão à
validação), as taxas das transações do Tomador e, no nó da rede, a reserva e o tamanho serializado do
Vault, do LoanBroker e do Loan da última rodada, lidos no ledger em que o LoanSet foi validado. O nó
guarda só os ledgers recentes ([ledger_history]): rode as métricas logo depois das rodadas.
"""

import argparse
import json
import statistics
from pathlib import Path

from tests.scenarios.ledger import Ledger
from tests.scenarios.networks import NETWORKS

PROJECT_DIR = Path(__file__).resolve().parents[2]
REFERENCE = {"pistis": "A01", "baseline": "C01", "v12": "X01"}


def size(ledger, index, ledger_index):
    result = ledger.rpc("ledger_entry", index=index, binary=True, ledger_index=ledger_index)
    return len(result["node_binary"]) // 2 if "node_binary" in result else None


def measure(name, since):
    network = NETWORKS[name]
    root = PROJECT_DIR / "evidence" / name
    files = [d / f"{REFERENCE[name]}.json" for d in sorted(root.iterdir())
             if d.is_dir() and d.name >= since and (d / f"{REFERENCE[name]}.json").exists()]
    latencies, fees, objects, at = [], None, {}, "validated"
    for path in files:
        payload = json.loads(path.read_text())
        loanset = [t for t in payload["transacoes"] if t["tipo"] == "LoanSet"]
        if loanset and loanset[-1].get("codigo") == "tesSUCCESS" and loanset[-1].get("latencia_s") is not None:
            latencies.append(loanset[-1]["latencia_s"])
            at = loanset[-1]["ledger_index"]
        fees = {t["tipo"]: t.get("taxa_drops") for t in payload["transacoes"]
                if t["tipo"] == "LoanSet" or (t["tipo"] in ("CredentialCreate", "CredentialAccept")
                                              and "tomador" in t["etapa"])}
        fixture = payload["objetos"].get("fixture", {})
        objects = {"Vault": fixture.get("vault_id"), "LoanBroker": fixture.get("broker_id"),
                   "Loan": (payload["objetos"].get("LoanSet") or {}).get("loan_criado")}
    ledger = Ledger(network["url"], network["prefix"])
    info = ledger.rpc("server_info")["info"]["validated_ledger"]
    return {"rodadas": [p.parent.name for p in files], "latencia_loanset_s": latencies,
            "latencia_media_s": round(statistics.mean(latencies), 2) if latencies else None,
            "latencia_min_max_s": [min(latencies), max(latencies)] if latencies else None,
            "taxas_drops": fees, "reserva_base_xrp": info.get("reserve_base_xrp"),
            "reserva_incremento_xrp": info.get("reserve_inc_xrp"),
            "tamanho_bytes": {k: size(ledger, v, at) if v else None for k, v in objects.items()},
            "ledger_dos_tamanhos": at}


def main():
    parser = argparse.ArgumentParser(description="Métricas das rodadas de referência (Cap. 5).")
    parser.add_argument("--since", default="00000000-0000", help="primeiro diretório de evidência considerado")
    parser.add_argument("--network", default="pistis,baseline,v12", help="redes separadas por vírgula")
    args = parser.parse_args()
    out = {name: measure(name, args.since) for name in args.network.split(",")}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
