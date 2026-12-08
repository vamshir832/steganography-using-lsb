import unittest

from encryption import EncryptionError, decrypt_message, encrypt_message


class EncryptionTests(unittest.TestCase):
    def test_round_trip(self):
        message = "Protected 🌱".encode("utf-8")
        self.assertEqual(decrypt_message(encrypt_message(message, "correct horse"), "correct horse"), message)

    def test_empty_message_round_trip(self):
        self.assertEqual(decrypt_message(encrypt_message(b"", "password"), "password"), b"")

    def test_wrong_password(self):
        with self.assertRaisesRegex(EncryptionError, "password is incorrect"):
            decrypt_message(encrypt_message(b"secret", "right"), "wrong")

    def test_modified_ciphertext(self):
        payload = encrypt_message(b"secret", "password")
        modified = payload[:-1] + bytes([payload[-1] ^ 1])
        with self.assertRaisesRegex(EncryptionError, "password is incorrect"):
            decrypt_message(modified, "password")

    def test_password_required(self):
        with self.assertRaisesRegex(EncryptionError, "password is required"):
            encrypt_message(b"secret", "")


if __name__ == "__main__":
    unittest.main()
