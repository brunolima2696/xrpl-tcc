#!/usr/bin/env bash
# Monta nodes-pistis/<nó>/{xrpld.cfg,validators.txt} a partir de hosts-pistis.txt,
# validators-pistis.txt (chaves públicas, versionado) e do seed local, quando o nó valida.
#   ./render-config.sh val-3     validador (precisa de nodes-pistis/val-3/validation_seed)
#   ./render-config.sh obs       observador da vps (não valida)
set -euo pipefail
cd "$(dirname "$0")"
NODE="${1:?uso: ./render-config.sh <nó>|obs}"

python3 -I - "$NODE" <<'PY'
import pathlib, sys
node = sys.argv[1]
amendments = {
    "MPTokensV1": "950AE2EA4654E47F04AA8739C0B214E242097E802FD372D24047A89AB1F5EC38",
    "Credentials": "1CB67D082CF7D9102412D34258CEDB400E659352D3B207348889297A6D90F5EF",
    "PermissionedDomains": "A730EB18A9D4BB52502C898589558B4CCEB4BE10044500EE5581137A2E80E849",
    "SingleAssetVault": "81BD2619B6B3C8625AC5D0BC01DE17F06C3F0AB95C7C87C93715B87A4FD240D8",
    "LendingProtocol": "565B90CA1AB2B9D42208ED10884188C64F9E19083DECB9634AAF06EB03299509",
    "DID": "DB432C3A09D9D5DFC7859F39AE5FF767ABC59AED0A9FB441E83B814D8946C109",
    "PistisLending": "9A2A9E9A873B720E10EDD64A2677B5AE1C40CA7A72756A05DDC71463FD5C249C",
    # XLS-66.7.2 (Private Loan Broker), para comparar com o PistisLending na mesma rede.
    "LendingProtocolV1_1": "A360E2BFD775A5B0DCE1C36C16DF31B72735A57584FD163655D2F9564F8E7AC8",
    "LendingProtocolV1_2": "5AE2B8F0B54FFB81E7B27BD7005C8401D9555E4F399369CA22D041F22815C824",
}
hosts = {}
for line in pathlib.Path("hosts-pistis.txt").read_text().splitlines():
    fields = line.split("#", 1)[0].split()
    if fields:
        hosts[fields[0]] = fields[1]
keys = [line.strip() for line in pathlib.Path("validators-pistis.txt").read_text().splitlines()
        if line.strip() and not line.startswith(("#", "["))]
if len(keys) != len(hosts):
    sys.exit(f"validators-pistis.txt tem {len(keys)} chaves; hosts-pistis.txt tem {len(hosts)} nós.")
# Nós da vps (mesmo IP do val-1) falam entre si pela rede Docker; só o val-1 publica a porta de peer.
vps_ip = hosts["val-1"]
local = [name for name, ip in hosts.items() if ip == vps_ip]
external = [ip for name, ip in hosts.items() if ip != vps_ip]
if node == "obs":
    peers = [f"{name} 51235" for name in local] + [f"{ip} 51235" for ip in external]
    validation = "# observador: não valida\n"
elif node in hosts:
    if node in local:
        peers = [f"{name} 51235" for name in local if name != node] + ["obs 51235"]
        peers += [f"{ip} 51235" for ip in external]
    else:
        peers = [f"{vps_ip} 51235"] + [f"{ip} 51235" for ip in external if ip != hosts[node]]
    seed_file = pathlib.Path("nodes-pistis", node, "validation_seed")
    if not seed_file.exists():
        sys.exit(f"{seed_file} não existe: rode ./validator-key.sh {node} nesta máquina.")
    validation = f"[validation_seed]\n{seed_file.read_text().strip()}\n"
else:
    sys.exit(f"{node} não está em hosts-pistis.txt")
template = pathlib.Path("node.cfg.template").read_text()
cfg = (template.replace("__PEERS__", "\n".join(peers)).replace("__VALIDATION__", validation)
       .replace("__NETWORK_ID__", "777")
       .replace("__AMENDMENTS__", "\n".join(f"{h} {name}" for name, h in amendments.items())))
out = pathlib.Path("nodes-pistis", node)
out.mkdir(parents=True, exist_ok=True)
(out / "xrpld.cfg").write_text(cfg)
(out / "validators.txt").write_text("[validators]\n" + "\n".join(keys) + "\n")
print(f"{out}/xrpld.cfg: {len(peers)} peers fixos, {len(keys)} validadores na UNL")
PY
chmod 700 "nodes-pistis/$NODE"; chmod 600 "nodes-pistis/$NODE"/*
