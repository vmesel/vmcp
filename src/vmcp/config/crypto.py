"""Credential encryption using Fernet with keyring-stored master key."""

from __future__ import annotations

import json
import uuid

import keyring
from cryptography.fernet import Fernet

from vmcp.utils.paths import get_secrets_file

SERVICE_NAME = "vmcp"
KEY_ACCOUNT = "master-key"


def _get_or_create_master_key() -> bytes:
    """Retrieve the master key from the OS keychain, or create one."""
    stored = keyring.get_password(SERVICE_NAME, KEY_ACCOUNT)
    if stored:
        return stored.encode()
    key = Fernet.generate_key()
    keyring.set_password(SERVICE_NAME, KEY_ACCOUNT, key.decode())
    return key


def _get_fernet() -> Fernet:
    return Fernet(_get_or_create_master_key())


def _load_secrets() -> dict[str, str]:
    path = get_secrets_file()
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def _save_secrets(secrets: dict[str, str]) -> None:
    path = get_secrets_file()
    path.write_text(json.dumps(secrets, indent=2))


def store_credential(value: str) -> str:
    """Encrypt a credential value and store it. Returns a reference ID."""
    f = _get_fernet()
    ref_id = str(uuid.uuid4())
    encrypted = f.encrypt(value.encode()).decode()
    secrets = _load_secrets()
    secrets[ref_id] = encrypted
    _save_secrets(secrets)
    return ref_id


def retrieve_credential(ref_id: str) -> str:
    """Decrypt and return a credential by its reference ID."""
    f = _get_fernet()
    secrets = _load_secrets()
    encrypted = secrets[ref_id]
    return f.decrypt(encrypted.encode()).decode()


def delete_credential(ref_id: str) -> None:
    """Remove a stored credential."""
    secrets = _load_secrets()
    secrets.pop(ref_id, None)
    _save_secrets(secrets)
