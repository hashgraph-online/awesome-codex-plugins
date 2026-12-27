"""Criptografia de campo compatível com field-encryption.ts (Python 3.10+)."""

import base64
import hmac
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Mesma regra de isEncryptedField() no TypeScript: prefixo, versão e base64.
_ENCRYPTED = re.compile(r"enc:v[0-9]+:[A-Za-z0-9+/=]+")


def is_encrypted_field(value: object) -> bool:
    return isinstance(value, str) and _ENCRYPTED.fullmatch(value) is not None


@dataclass(frozen=True)
class Keyring:
    current_version: int
    keys: Mapping[int, bytes] = field(repr=False)

    def validate(self) -> None:
        if type(self.current_version) is not int or self.current_version not in self.keys:
            raise ValueError("Versão ativa ausente ou inválida")
        for version, key in self.keys.items():
            if type(version) is not int or version < 0:
                raise ValueError("Versão de chave inválida")
            if not isinstance(key, bytes) or len(key) != 32:
                raise ValueError(f"A chave AES-256 v{version} deve ter 32 bytes")


def encrypt_field(plaintext: str, keyring: Keyring, aad_context: str = "") -> str:
    keyring.validate()
    if is_encrypted_field(plaintext):
        return plaintext
    version = keyring.current_version
    iv = os.urandom(12)
    aes = AESGCM(keyring.keys[version])
    sealed = aes.encrypt(iv, plaintext.encode(), aad_context.encode())
    # AESGCM coloca a tag no fim. O formato do Node a guarda logo após o IV.
    packed = iv + sealed[-16:] + sealed[:-16]
    return f"enc:v{version}:" + base64.b64encode(packed).decode("ascii")


def decrypt_field(encoded: str, keyring: Keyring, aad_context: str = "") -> str:
    keyring.validate()
    match = re.fullmatch(r"enc:v([0-9]+):(.+)", encoded)
    if not match:
        raise ValueError("Campo cifrado inválido")
    version = int(match[1])
    if version not in keyring.keys:
        raise ValueError(f"Versão de chave desconhecida: v{version}")
    packed = base64.b64decode(match[2], validate=True)
    if len(packed) < 28:
        raise ValueError("Campo cifrado incompleto")
    iv, tag, ciphertext = packed[:12], packed[12:28], packed[28:]
    aes = AESGCM(keyring.keys[version])
    return aes.decrypt(iv, ciphertext + tag, aad_context.encode()).decode()


def compute_blind_index(blind_key: bytes, value: str) -> str:
    """Use uma chave exclusiva para o índice, separada das chaves AES."""
    if len(blind_key) < 32:
        raise ValueError("A chave do índice cego deve ter pelo menos 32 bytes")
    # Match ECMAScript trim(), including the BOM but excluding U+0085.
    whitespace = (
        "\t\n\v\f\r \u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005"
        "\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
    )
    return hmac.digest(blind_key, value.strip(whitespace).lower().encode(), "sha256").hex()
