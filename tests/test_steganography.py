import io
import unittest

from PIL import Image

from steganography import (
    HEADER_SIZE,
    SteganographyError,
    decode_message,
    encode_message,
)


class SteganographyTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGB", (200, 200), (100, 150, 200))

    def test_round_trip_text(self):
        message = "A hidden note"
        encoded = encode_message(self.image, message.encode("utf-8"))
        self.assertEqual(decode_message(encoded).decode("utf-8"), message)

    def test_round_trip_unicode(self):
        message = "秘密 🌱 café"
        encoded = encode_message(self.image, message.encode("utf-8"))
        self.assertEqual(decode_message(encoded).decode("utf-8"), message)

    def test_round_trip_empty_message(self):
        encoded = encode_message(self.image, b"")
        self.assertEqual(decode_message(encoded), b"")

    def test_insufficient_capacity(self):
        tiny_image = Image.new("RGB", (4, 4))
        with self.assertRaisesRegex(SteganographyError, "enough capacity"):
            encode_message(tiny_image, b"message")

    def test_image_without_message(self):
        with self.assertRaisesRegex(SteganographyError, "No valid hidden message"):
            decode_message(self.image)

    def test_preserves_dimensions_and_does_not_mutate_original(self):
        original = self.image.copy()
        encoded = encode_message(self.image, b"keep source intact")
        self.assertEqual(encoded.size, self.image.size)
        self.assertEqual(self.image.tobytes(), original.tobytes())
        self.assertNotEqual(encoded.tobytes(), self.image.tobytes())

    def test_png_round_trip(self):
        encoded = encode_message(self.image, b"png round trip")
        stream = io.BytesIO()
        encoded.save(stream, format="PNG")
        stream.seek(0)
        with Image.open(stream) as reopened:
            self.assertEqual(decode_message(reopened), b"png round trip")

    def test_transparent_png_preserves_alpha(self):
        image = Image.new("RGBA", (100, 100), (100, 150, 200, 64))
        encoded = encode_message(image, b"keep transparency")
        self.assertEqual(encoded.mode, "RGBA")
        self.assertEqual(image.getchannel("A").tobytes(), encoded.getchannel("A").tobytes())
        self.assertEqual(decode_message(encoded), b"keep transparency")

    def test_corrupted_header_is_rejected(self):
        image = Image.new("RGB", (4, 4))
        with self.assertRaisesRegex(SteganographyError, "too small"):
            decode_message(image)

    def test_header_size(self):
        self.assertEqual(HEADER_SIZE, 8)


if __name__ == "__main__":
    unittest.main()
