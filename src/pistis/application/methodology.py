"""Issuer methodology: the catalog of credential types and the issuance rules of each type.

The Issuer publishes the catalog and one rules document per type at addresses that carry their
SHA-256 (documents.py); the catalog carries the address and digest of each rules document, and the
Issuer's DID points to the catalog. Issuance takes its defaults and ceilings (limit, term, validity)
from the rules of the published type, and the VC cites those rules in relatedResource.
"""

import json
from datetime import datetime, timezone

from src.pistis.infrastructure.config import settings

RIPPLE_EPOCH = 946684800
METHODOLOGY_DIR = settings.PROJECT_DIR / "data" / "emissor_de_credenciais"
CATALOG_FILE = METHODOLOGY_DIR / "metodologia-emissor-de-credenciais.json"
RULES_DIR = METHODOLOGY_DIR / "regras"


def bundled_rules():
    """credentialType -> rules document shipped with the project (data/emissor_de_credenciais/regras)."""
    rules = {}
    for path in sorted(RULES_DIR.glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        rules[document["credentialType"]] = document
    return rules


def catalog_types(catalog):
    try:
        return [entry for role in catalog["roles"] for entry in role["credenciais"]]
    except (KeyError, TypeError):
        raise ValueError("Catálogo inválido: use roles[].credenciais[] com credentialType.") from None


def publish(documents, role, catalog, rules=None):
    """Publish each type's rules, then the catalog with their addresses. Returns (catalog_url, per_type)."""
    rules = bundled_rules() if rules is None else rules
    published = {}
    for entry in catalog_types(catalog):
        kind = entry.get("credentialType")
        if kind not in rules:
            raise ValueError(f"Não há regras de emissão para {kind} em data/emissor_de_credenciais/regras.")
        address = documents.publish(role, rules[kind])
        entry.pop("cid", None)
        entry["uri"] = address["url"]
        entry["digestMultibase"] = address["digestMultibase"]
        published[kind] = {"uri": address["url"], "digestMultibase": address["digestMultibase"],
                           "parametros": rules[kind].get("parametros", {})}
    return documents.publish(role, catalog)["url"], published


def parameters(ctx, credential_type):
    """Ceilings of a type, from the methodology this Issuer published (state), else from the project."""
    published = ctx.state.read().get("methodology_rules", {})
    if credential_type in published:
        return published[credential_type]
    rules = bundled_rules()
    if credential_type not in rules:
        raise ValueError(f"A metodologia não define o tipo {credential_type}.")
    return {"uri": "", "digestMultibase": "", "parametros": rules[credential_type].get("parametros", {})}


def ripple_now():
    return int(datetime.now(timezone.utc).timestamp()) - RIPPLE_EPOCH


def expiration(value, validity_days, now=None):
    """Credential expiration (Ripple epoch): the class validity by default, never beyond it."""
    now = ripple_now() if now is None else now
    ceiling = now + int(validity_days) * 86400
    if not value:
        return ceiling
    expires = int(value)
    if expires <= now:
        raise ValueError("A expiração deve estar no futuro.")
    if expires > ceiling + 3600:
        raise ValueError(f"A expiração excede a validade de {validity_days} dias definida na metodologia para este tipo.")
    return expires
