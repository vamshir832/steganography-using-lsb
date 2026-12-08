import io
import os
import secrets
import warnings
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_file
from flask_wtf.csrf import CSRFError, CSRFProtect
from PIL import Image, UnidentifiedImageError
from werkzeug.exceptions import RequestEntityTooLarge

from encryption import EncryptionError, decrypt_message, encrypt_message
from steganography import (
    SteganographyError,
    decode_message,
    encode_message,
)

load_dotenv()

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_MESSAGE_CHARACTERS = 100_000


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY"),
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES + 64 * 1024,
        MAX_MESSAGE_CHARACTERS=MAX_MESSAGE_CHARACTERS,
        WTF_CSRF_TIME_LIMIT=3600,
    )
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "Set FLASK_SECRET_KEY in your environment or .env file before starting the app."
        )

    CSRFProtect(app)

    @app.errorhandler(RequestEntityTooLarge)
    def handle_large_upload(_error):
        message = "The upload exceeds the 8 MB limit."
        if request.accept_mimetypes.best == "application/json":
            return jsonify(error=message), 413
        return render_template("error.html", message=message), 413

    @app.errorhandler(CSRFError)
    def handle_csrf_error(_error):
        message = "Your form expired or could not be verified. Refresh and try again."
        if request.accept_mimetypes.best == "application/json":
            return jsonify(error=message), 400
        return render_template("error.html", message=message), 400

    def json_errors(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            try:
                return view(*args, **kwargs)
            except (ValueError, SteganographyError, EncryptionError) as error:
                if request.accept_mimetypes.best == "application/json":
                    return jsonify(error=str(error)), 400
                return render_template(
                    "error.html", message=str(error)
                ), 400

        return wrapped

    def read_png(upload):
        if upload is None or not upload.filename:
            raise ValueError("Choose a PNG image to continue.")

        raw = upload.stream.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise ValueError("The upload exceeds the 8 MB limit.")
        if not raw:
            raise ValueError("The selected image is empty.")

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(raw)) as image:
                    if image.format != "PNG":
                        raise ValueError("Only PNG images are supported.")
                    image.verify()
                with Image.open(io.BytesIO(raw)) as image:
                    if image.format != "PNG":
                        raise ValueError("Only PNG images are supported.")
                    image.load()
                    return image.convert("RGB")
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as error:
            raise ValueError("The uploaded file is not a valid, safe PNG image.") from error

    def check_message_length(message):
        if len(message) > app.config["MAX_MESSAGE_CHARACTERS"]:
            raise ValueError(
                f"Messages must be {app.config['MAX_MESSAGE_CHARACTERS']:,} characters or fewer."
            )

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/encode")
    def encode_page():
        return render_template("encode.html")

    @app.post("/encode")
    @json_errors
    def encode():
        image = read_png(request.files.get("image"))
        message = request.form.get("message", "")
        check_message_length(message)

        password = request.form.get("password", "")
        payload = message.encode("utf-8")
        if password:
            payload = encrypt_message(payload, password)

        encoded_image = encode_message(image, payload)
        output = io.BytesIO()
        encoded_image.save(output, format="PNG")
        output.seek(0)
        return send_file(
            output,
            mimetype="image/png",
            as_attachment=True,
            download_name=f"stego-{secrets.token_hex(8)}.png",
            max_age=0,
        )

    @app.get("/decode")
    def decode_page():
        return render_template("decode.html")

    @app.post("/decode")
    @json_errors
    def decode():
        image = read_png(request.files.get("image"))
        payload = decode_message(image)
        password = request.form.get("password", "")
        if payload.startswith(b"FSTE"):
            if not password:
                raise ValueError("This message is password-protected. Enter its password.")
            payload = decrypt_message(payload, password)
        try:
            message = payload.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(
                "The extracted data is not valid text or the password is incorrect."
            ) from error

        if request.accept_mimetypes.best == "application/json":
            return jsonify(message=message)
        return render_template("decode.html", message=message)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
