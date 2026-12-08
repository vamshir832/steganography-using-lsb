from PIL import Image


MAGIC = b"STG1"
HEADER_SIZE = len(MAGIC) + 4


class SteganographyError(ValueError):
    """Raised when a carrier image cannot safely encode or decode a message."""


def encode_message(image, message):
    """Return a new PNG-compatible image with the byte message in RGB LSBs."""
    if not isinstance(image, Image.Image):
        raise SteganographyError("A valid Pillow image is required.")
    if not isinstance(message, bytes):
        raise SteganographyError("The message must be provided as bytes.")
    if len(message) > 0xFFFFFFFF:
        raise SteganographyError("The message is too large to encode.")

    payload = MAGIC + len(message).to_bytes(4, "big") + message
    required_bits = len(payload) * 8
    has_alpha = "A" in image.getbands() or "transparency" in image.info
    source = image.convert("RGBA" if has_alpha else "RGB")
    if required_bits > source.width * source.height * 3:
        raise SteganographyError(
            "The image does not have enough capacity for this message."
        )

    pixels = bytearray(source.tobytes())
    bits = (
        (byte >> shift) & 1
        for byte in payload
        for shift in range(7, -1, -1)
    )
    channels_per_pixel = 4 if has_alpha else 3
    for bit_index in range(required_bits):
        pixel_index, channel_index = divmod(bit_index, 3)
        index = pixel_index * channels_per_pixel + channel_index
        pixels[index] = (pixels[index] & 0xFE) | next(bits)
    return Image.frombytes(source.mode, source.size, bytes(pixels))


def decode_message(image):
    """Extract and return the embedded byte message from an image."""
    if not isinstance(image, Image.Image):
        raise SteganographyError("A valid Pillow image is required.")

    has_alpha = "A" in image.getbands() or "transparency" in image.info
    source = image.convert("RGBA" if has_alpha else "RGB")
    available_bits = source.width * source.height * 3
    if available_bits < HEADER_SIZE * 8:
        raise SteganographyError("This image is too small to contain a valid message.")

    channels_per_pixel = 4 if has_alpha else 3
    pixel_bytes = source.tobytes()
    channels = (
        pixel_bytes[index] & 1
        for index in range(len(pixel_bytes))
        if index % channels_per_pixel != 3
    )

    def read_bytes(count):
        result = bytearray()
        for _ in range(count):
            value = 0
            for _ in range(8):
                try:
                    value = (value << 1) | next(channels)
                except StopIteration as error:
                    raise SteganographyError(
                        "The embedded message is incomplete or corrupted."
                    ) from error
            result.append(value)
        return bytes(result)

    if read_bytes(len(MAGIC)) != MAGIC:
        raise SteganographyError("No valid hidden message was found in this image.")

    message_length = int.from_bytes(read_bytes(4), "big")
    if message_length * 8 > available_bits - HEADER_SIZE * 8:
        raise SteganographyError("The embedded message is incomplete or corrupted.")
    return read_bytes(message_length)
