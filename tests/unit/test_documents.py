"""Public documents addressed by their digest, and DID documents kept on the ledger (DIDSet DIDDocument).

Run: PYTHONPATH=. python -m unittest discover -s tests/unit -t .
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from nacl.public import PrivateKey
from xrpl.constants import CryptoAlgorithm
from xrpl.wallet import Wallet

from src.pistis.application import dids
from src.pistis.application.common import Context
from src.pistis.application.verificador import operations as verifier
from src.pistis.infrastructure import documents
from src.pistis.infrastructure.config import settings
from src.pistis.infrastructure.documents import Documents
from src.pistis.infrastructure.storage.json_store import JsonStore

WALLETS = {role: Wallet.create(CryptoAlgorithm.ED25519) for role in
           ("emissor_de_credenciais", "verificador", "tomador", "depositante", "loan_broker")}


def environment():
    values = {role.upper() + "_SEED": wallet.seed for role, wallet in WALLETS.items()}
    values.update(TOMADOR_ENCRYPTION_KEY=bytes(PrivateKey.generate()).hex(),
                  DEPOSITANTE_ENCRYPTION_KEY=bytes(PrivateKey.generate()).hex())
    return mock.patch.dict(os.environ, values)


class Response:
    def __init__(self, content):
        self.content = content

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        pass

    def iter_content(self, size):
        yield self.content


class DocumentsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.documents = Documents(lambda role: self.root / role / documents.FOLDER, service=False)

    def tearDown(self):
        self.tmp.cleanup()

    def test_address_carries_the_digest(self):
        published = self.documents.publish("emissor_de_credenciais", {"b": 1, "a": "é"})
        value = published["digestMultibase"]
        self.assertEqual(published["url"], f"https://emissor-de-credenciais.{settings.PUBLIC_DOMAIN}"
                                           f"/poc-pistis/documentos/{value}")
        self.assertEqual(value, documents.digest(documents.encode({"b": 1, "a": "é"})))
        self.assertEqual(self.documents.fetch(published["url"]), {"b": 1, "a": "é"})
        self.assertEqual(self.documents.publish("emissor_de_credenciais", {"b": 1, "a": "é"}), published)
        self.assertEqual(documents.served(self.root, settings.SERVICE_ROLES, value),
                         documents.encode({"b": 1, "a": "é"}))
        self.assertIsNone(documents.served(self.root, ("tomador",), value))

    def test_addresses_outside_the_roles_are_refused(self):
        value = self.documents.publish("verificador", {"x": 1})["digestMultibase"]
        host = f"verificador.{settings.PUBLIC_DOMAIN}"
        for url in (f"http://{host}/poc-pistis/documentos/{value}", f"https://example.com/poc-pistis/documentos/{value}",
                    f"https://{host}:8443/poc-pistis/documentos/{value}", f"https://{host}/poc-pistis/documentos/{value}?a",
                    f"https://{host}/outro/{value}", f"https://{host}/poc-pistis/documentos/zabc",
                    f"https://user@{host}/poc-pistis/documentos/{value}", "ipfs://bafy"):
            with self.assertRaises(ValueError, msg=url):
                self.documents.fetch(url)

    def test_altered_content_is_refused(self):
        published = self.documents.publish("verificador", {"x": 1})
        self.documents.path("verificador", published["digestMultibase"]).write_bytes(b'{"x":2}')
        with self.assertRaisesRegex(ValueError, "não confere com o hash"):
            self.documents.fetch(published["url"])

    def test_missing_document_is_downloaded_and_checked(self):
        content = documents.encode({"politica": 1})
        url = documents.address("verificador", documents.digest(content))
        with mock.patch("requests.get", return_value=Response(content)) as get:
            self.assertEqual(self.documents.fetch(url), {"politica": 1})
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], url)
        service = Documents(lambda role: self.root / role / documents.FOLDER, service=True,
                            peer_urls={"verificador": "http://verificador:8090"})
        with mock.patch("requests.get", return_value=Response(b'{"politica":2}')) as get:
            with self.assertRaisesRegex(ValueError, "não confere com o hash"):
                service.fetch(url)
        self.assertEqual(get.call_args.args[0], "http://verificador:8090/poc-pistis/documentos/"
                                                + documents.digest(content))
        local = Documents(lambda role: self.root / role / documents.FOLDER, remote=False)
        with mock.patch("requests.get") as get, self.assertRaisesRegex(ValueError, "indisponível"):
            local.fetch(url)
        get.assert_not_called()


class FakeLedger:
    """Keeps the DID objects written by DIDSet, as the ledger does (an empty field is removed)."""

    def __init__(self):
        self.dids = {}
        self.sent = []

    def send(self, transaction, wallet):
        self.sent.append(transaction)
        node = self.dids.setdefault(wallet.address, {"LedgerEntryType": "DID", "Account": wallet.address})
        for field in ("URI", "DIDDocument", "Data"):
            if field in transaction:
                if transaction[field]:
                    node[field] = transaction[field]
                else:
                    node.pop(field, None)
        return {"hash": "AB" * 32, "meta": {"TransactionResult": "tesSUCCESS", "AffectedNodes": []}}

    def rpc(self, method, **params):
        node = next((n for account, n in self.dids.items()
                     if dids.hashlib.sha512(bytes.fromhex("0049") + dids.decode_classic_address(account))
                     .digest()[:32].hex().upper() == params.get("index")), None)
        if method != "ledger_entry" or node is None:
            raise AssertionError((method, params))
        return {"node": dict(node), "ledger_hash": "EF" * 32}


class DidOnLedgerTest(unittest.TestCase):
    def setUp(self):
        self.env = environment()
        self.env.start()
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.ledger = FakeLedger()
        self.ctx = Context(ledger=self.ledger, state=JsonStore(root / "state.json"),
                           pending=JsonStore(root / "pending.json"), rules_file=root / "rules.json",
                           log_root=root, policy_file=root / "politica.json", role=None, peers=mock.Mock())
        self.ctx.role = None
        self.ctx.documents = Documents(lambda role: root / role / documents.FOLDER, remote=False)
        (root / "politica.json").write_text(json.dumps({"version": 1, "accepted": [
            {"issuer": WALLETS["emissor_de_credenciais"].address, "credentialTypes": ["PISTIS:DEPOSITOR:v1"]}]}),
            encoding="utf-8")

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def publish_issuer(self):
        dids.upload_methodology(self.ctx, "emissor_de_credenciais", {})
        status = self.ctx.documents.publish("emissor_de_credenciais", {"lista": 1})
        self.ctx.state.update(status_list_uri=status["url"])

    def test_document_goes_to_the_ledger_and_resolves_from_it(self):
        self.publish_issuer()
        result = dids.upload_did(self.ctx, "emissor_de_credenciais", {})
        [transaction] = self.ledger.sent
        self.assertEqual(transaction["TransactionType"], "DIDSet")
        self.assertEqual(transaction["URI"], "")
        self.assertEqual(bytes.fromhex(transaction["DIDDocument"]), documents.encode(result["document"]))
        self.assertLessEqual(result["bytes"], dids.MAX_DID_DOCUMENT_BYTES)
        resolved = dids.resolve(self.ctx, WALLETS["emissor_de_credenciais"].address)
        self.assertEqual(resolved["document"], result["document"])
        self.assertEqual(dids.status_list_uri(resolved["document"]), self.ctx.state.read()["status_list_uri"])
        catalog = self.ctx.documents.fetch(dids.methodology_uri(resolved["document"]))
        self.assertEqual(catalog["emissor"]["nome"], "Emissor de Credenciais Pistis (PoC)")

    def test_an_old_uri_pointer_is_removed(self):
        self.ledger.dids[WALLETS["tomador"].address] = {"LedgerEntryType": "DID", "Account": WALLETS["tomador"].address,
                                                        "URI": b"ipfs://bafy".hex().upper()}
        with self.assertRaisesRegex(ValueError, "DIDDocument"):
            dids.resolve(self.ctx, WALLETS["tomador"].address)
        dids.upload_did(self.ctx, "tomador", {})
        self.assertNotIn("URI", self.ledger.dids[WALLETS["tomador"].address])
        self.assertIn("keyAgreement", dids.resolve(self.ctx, WALLETS["tomador"].address)["document"])

    def test_every_role_fits_in_the_field(self):
        self.publish_issuer()
        verifier.publish_policy(self.ctx, {})
        for role in WALLETS:
            self.assertLessEqual(len(documents.encode(dids.build_did_document(self.ctx, role))),
                                 dids.MAX_DID_DOCUMENT_BYTES, role)

    def test_document_above_the_limit_is_refused(self):
        document = dids.build_did_document(self.ctx, "loan_broker")
        document["service"] = [{"id": "#extra", "type": "Custom", "serviceEndpoint": "https://x/" + "a" * 800}]
        with self.assertRaisesRegex(ValueError, "excede o limite de 1024"):
            dids.upload_did(self.ctx, "loan_broker", {"did_document": json.dumps(document)})
        self.assertEqual(self.ledger.sent, [])

    def test_uploaded_file_placeholders_take_the_published_addresses(self):
        self.publish_issuer()
        template = json.loads((settings.PROJECT_DIR / "data" / "emissor_de_credenciais"
                               / "did-emissor-de-credenciais.json").read_text(encoding="utf-8"))
        identifier = dids.did_id(WALLETS["emissor_de_credenciais"].address)
        template = json.loads(json.dumps(template).replace(template["id"], identifier))
        template["verificationMethod"][0]["publicKeyMultibase"] = dids.build_did_document(
            self.ctx, "emissor_de_credenciais")["verificationMethod"][0]["publicKeyMultibase"]
        template["service"].append({"id": "#status-list", "type": dids.STATUS_LIST_SERVICE,
                                    "serviceEndpoint": dids.STATUS_LIST_PLACEHOLDER})
        result = dids.upload_did(self.ctx, "emissor_de_credenciais", {"did_document": json.dumps(template)})
        self.assertEqual(dids.methodology_uri(result["document"]), self.ctx.state.read()["methodology_uri"])
        self.assertEqual(dids.status_list_uri(result["document"]), self.ctx.state.read()["status_list_uri"])


if __name__ == "__main__":
    unittest.main()
