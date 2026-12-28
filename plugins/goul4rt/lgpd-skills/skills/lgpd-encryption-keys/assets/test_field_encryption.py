import unittest

from cryptography.exceptions import InvalidTag

from field_encryption import (
    Keyring,
    compute_blind_index,
    decrypt_field,
    encrypt_field,
    is_encrypted_field,
)


class FieldEncryptionTest(unittest.TestCase):
    def test_trim_matches_javascript(self):
        key = b"\x22" * 32
        expected = compute_blind_index(key, "alice")
        self.assertEqual(compute_blind_index(key, "\ufeff Alice\u00a0\ufeff"), expected)
        self.assertNotEqual(compute_blind_index(key, "\u0085Alice"), expected)

    def test_typescript_vector_after_rotation(self):
        keys = Keyring(2, {1: b"\x11" * 32, 2: b"\x33" * 32})
        encoded = "enc:v1:qjkz+5mlzPuj9ncKrSFkcg0FgDSKOhjHWfhBMAfsAYIjk5sX9cMEhx9a"
        value = decrypt_field(encoded, keys, "User.cpf")
        self.assertEqual(value, "123.456.789-09")
        self.assertEqual(
            compute_blind_index(b"\x22" * 32, value),
            "8d1b375ca4462fcfdb26a1a6d6da75cd42b3d71b7c1e3e8e70bcebfb928921c9",
        )
        self.assertEqual(encrypt_field(encoded, keys), encoded)
        new = encrypt_field(value, keys, "User.cpf")
        self.assertTrue(new.startswith("enc:v2:"))
        self.assertEqual(decrypt_field(new, keys, "User.cpf"), value)
        with self.assertRaises(InvalidTag):
            decrypt_field(new, keys, "User.email")

    def test_only_skips_values_that_look_encrypted_like_typescript(self):
        keys = Keyring(1, {1: b"\x11" * 32})
        self.assertTrue(is_encrypted_field("enc:v1:qjkz+5ml"))
        for plain in ("enc:v", "enc:v1:", "enc:vX:abc", "enc:v1:não é base64"):
            self.assertFalse(is_encrypted_field(plain))
            self.assertEqual(decrypt_field(encrypt_field(plain, keys), keys), plain)

    def test_invalid_keys(self):
        for keys in ({}, {1: bytes(16)}, {1: bytes(32), 2: bytes(31)}):
            with self.assertRaises(ValueError):
                encrypt_field("value", Keyring(1, keys))
        with self.assertRaises(ValueError):
            compute_blind_index(bytes(31), "value")
