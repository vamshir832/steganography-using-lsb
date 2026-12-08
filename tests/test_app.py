import io
import os
import unittest

os.environ.setdefault("FLASK_SECRET_KEY", "test-only-secret-key")

from PIL import Image

from app import create_app


class AppTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False})
        self.client = self.app.test_client()

    @staticmethod
    def png_bytes(size=(100, 100), color=(100, 150, 200)):
        image = Image.new("RGB", size, color)
        output = io.BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()

    def test_home_and_forms_load(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/encode").status_code, 200)
        self.assertEqual(self.client.get("/decode").status_code, 200)

    def test_encode_returns_new_png_and_preserves_upload(self):
        source = self.png_bytes()
        response = self.client.post(
            "/encode",
            data={
                "image": (io.BytesIO(source), "carrier.png"),
                "message": "test note",
                "csrf_token": "test",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        self.assertIn("stego-", response.headers["Content-Disposition"])
        self.assertEqual(source, self.png_bytes())

    def test_decode_round_trip(self):
        encoded = self.client.post(
            "/encode",
            data={
                "image": (io.BytesIO(self.png_bytes()), "carrier.png"),
                "message": "hello from PNG",
                "csrf_token": "test",
            },
            content_type="multipart/form-data",
        ).data
        response = self.client.post(
            "/decode",
            data={
                "image": (io.BytesIO(encoded), "output.png"),
                "password": "",
                "csrf_token": "test",
            },
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["message"], "hello from PNG")

    def test_encrypted_decode_requires_correct_password(self):
        encoded = self.client.post(
            "/encode",
            data={
                "image": (io.BytesIO(self.png_bytes()), "carrier.png"),
                "message": "secret",
                "password": "correct",
                "csrf_token": "test",
            },
            content_type="multipart/form-data",
        ).data
        wrong = self.client.post(
            "/decode",
            data={
                "image": (io.BytesIO(encoded), "output.png"),
                "password": "wrong",
                "csrf_token": "test",
            },
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(wrong.status_code, 400)
        self.assertIn("password is incorrect", wrong.get_json()["error"])

    def test_invalid_signature_and_corrupted_image(self):
        response = self.client.post(
            "/encode",
            data={
                "image": (io.BytesIO(b"not an image"), "fake.png"),
                "message": "note",
                "csrf_token": "test",
            },
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("valid, safe PNG", response.get_json()["error"])

    def test_non_png_image_is_rejected(self):
        image = Image.new("RGB", (50, 50))
        output = io.BytesIO()
        image.save(output, format="JPEG")
        response = self.client.post(
            "/encode",
            data={
                "image": (io.BytesIO(output.getvalue()), "carrier.png"),
                "message": "note",
                "csrf_token": "test",
            },
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Only PNG", response.get_json()["error"])

    def test_upload_size_limit(self):
        app = create_app({
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "MAX_CONTENT_LENGTH": 128,
        })
        response = app.test_client().post(
            "/encode",
            data={
                "image": (io.BytesIO(b"x" * 1024), "large.png"),
                "message": "note",
            },
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(response.status_code, 413)
        self.assertIn("8 MB", response.get_json()["error"])

    def test_message_length_limit(self):
        app = create_app({
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "MAX_MESSAGE_CHARACTERS": 3,
        })
        response = app.test_client().post(
            "/encode",
            data={
                "image": (io.BytesIO(self.png_bytes()), "carrier.png"),
                "message": "four",
            },
            content_type="multipart/form-data",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("3 characters", response.get_json()["error"])

    def test_missing_csrf_token_is_rejected(self):
        app = create_app({"TESTING": True})
        response = app.test_client().post(
            "/encode",
            data={},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("could not be verified", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
