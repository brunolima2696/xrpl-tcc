"""Public documents of each role, addressed by the SHA-256 of their bytes: /poc-pistis/documentos/<digest>.

The address ends in the digestMultibase (W3C VC 2.0) of the exact bytes served, so a reader checks what
it receives against the address it was given. The address itself is anchored on the ledger (a DID
service, a Credential URI) or inside a signed document (the relatedResource of a VC).
"""

import hashlib
import json
from urllib.parse import urlsplit

import requests

from src.pistis.infrastructure.config import settings
from src.pistis.infrastructure.document_crypto import from_multibase, multibase

PATH_PREFIX = "/poc-pistis/documentos/"
FOLDER = "documentos"
MAX_DOCUMENT_BYTES = 262144
SHA256_MULTIHASH = bytes([0x12, 0x20])


def encode(document):
    return json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def digest(content):
    """digestMultibase: base58btc multihash of the SHA-256 of content."""
    return multibase(SHA256_MULTIHASH + hashlib.sha256(content).digest())


def checked_digest(value):
    try:
        raw = from_multibase(value)
    except ValueError:
        raw = b""
    if len(raw) != len(SHA256_MULTIHASH) + 32 or not raw.startswith(SHA256_MULTIHASH):
        raise ValueError("Endereço de documento inválido: o caminho deve terminar no digestMultibase SHA-256.")
    return value


def role_host(role):
    return f"{role.replace('_', '-')}.{settings.PUBLIC_DOMAIN}"


def address(role, value):
    return f"https://{role_host(role)}{PATH_PREFIX}{value}"


def parse(value):
    """(role, digest) of a document address of one of the PoC roles."""
    hosts = {role_host(role): role for role in settings.SERVICE_ROLES}
    try:
        parts = urlsplit(value)
        port = parts.port
    except (TypeError, ValueError):
        raise ValueError("Endereço de documento inválido.") from None
    if (parts.scheme != "https" or parts.hostname not in hosts or port is not None or parts.username
            or parts.password or parts.query or parts.fragment or not parts.path.startswith(PATH_PREFIX)):
        raise ValueError("O endereço do documento deve ser https://<papel>." + settings.PUBLIC_DOMAIN + PATH_PREFIX
                         + "<digest>.")
    return hosts[parts.hostname], checked_digest(parts.path[len(PATH_PREFIX):])


def parse_document(content):
    try:
        document = json.loads(content)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("O documento publicado não é um JSON válido.") from exc
    if not isinstance(document, dict):
        raise ValueError("O documento deve ser um objeto JSON.")
    return document


class Documents:
    """Publication in this role's folder and reading of any role's documents, checked against the digest."""

    def __init__(self, folder_of, peer_urls=None, service=None, remote=True):
        self.folder_of = folder_of
        self.remote = remote
        self.peer_urls = settings.PEER_URLS if peer_urls is None else peer_urls
        self.service = bool(settings.ROLE) if service is None else service

    def path(self, role, value):
        return self.folder_of(role) / (checked_digest(value) + ".json")

    def publish(self, role, document):
        content = encode(document)
        if len(content) > MAX_DOCUMENT_BYTES:
            raise ValueError("Documento excede o limite de publicação (256 KiB).")
        value = digest(content)
        path = self.path(role, value)
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_bytes(content)
            temporary.replace(path)
        return {"url": address(role, value), "digestMultibase": value}

    def fetch(self, url):
        role, value = parse(url)
        path = self.path(role, value)
        if path.is_file() and not path.is_symlink():
            content = path.read_bytes()
        elif self.remote:
            content = self.download(role, value, url)
        else:
            raise ValueError(f"Documento indisponível em {url}.")
        if digest(content) != value:
            raise ValueError("O conteúdo recebido não confere com o hash do endereço do documento.")
        return parse_document(content)

    def download(self, role, value, url):
        # A service reaches the other roles inside the Docker network; outside it, the public address.
        source = self.peer_urls.get(role) + PATH_PREFIX + value if self.service and self.peer_urls.get(role) else url
        try:
            with requests.get(source, stream=True, timeout=settings.PEER_TIMEOUT, allow_redirects=False) as response:
                response.raise_for_status()
                chunks, total = [], 0
                for chunk in response.iter_content(8192):
                    total += len(chunk)
                    if total > MAX_DOCUMENT_BYTES:
                        raise ValueError("Documento excede o limite de leitura (256 KiB).")
                    chunks.append(chunk)
            return b"".join(chunks)
        except requests.RequestException as exc:
            raise ValueError(f"Documento indisponível em {url}.") from exc


def served(data_dir, roles, value):
    """Bytes of a published document for the HTTP route, searched in the folders of roles; None if absent."""
    value = checked_digest(value)
    for role in roles:
        path = data_dir / role / FOLDER / (value + ".json")
        if path.is_file() and not path.is_symlink():
            return path.read_bytes()
    return None
