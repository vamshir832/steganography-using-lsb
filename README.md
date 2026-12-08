# Secure Image Steganography

A beginner-friendly Flask application for hiding UTF-8 text inside PNG images using the least significant bit (LSB) technique. Optional password protection uses Fernet authenticated encryption with a key derived from the password using PBKDF2-HMAC-SHA256.

## Architecture

```text
┌───────────────────────────────────── Browser ──────────────────────────────────────┐
│  Home / Encode / Decode templates  ── CSS theme and JavaScript preview/download    │
└────────────────────────────── multipart HTTPS requests ───────────────────────────┘
                                        │
┌────────────────────────────────────── Flask ──────────────────────────────────────┐
│  CSRF protection · upload and message limits · PNG signature/Pillow verification  │
│       │                                          │                                  │
│  encryption.py                            steganography.py                          │
│  PBKDF2 → Fernet                           RGB channel LSBs                          │
│       └────────────────────── in-memory image processing ─────────────────────────┘
└────────────────────────────── PNG download / recovered text ──────────────────────┘
```

## Folder structure

```text
Steganography/
├── app.py
├── steganography.py
├── encryption.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── start.bat
├── start_app.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── encode.html
│   ├── decode.html
│   └── error.html
├── static/
│   ├── css/style.css
│   └── js/script.js
├── uploads/
│   └── .gitkeep
└── tests/
    ├── test_app.py
    ├── test_encryption.py
    ├── test_steganography.py
    └── test_start_app.py
```

Uploads and generated images are processed in memory; the `uploads/` folder is intentionally unused. This prevents the application from leaving user images or messages on disk. The encoded image is returned with a randomized download filename.

## Requirements

- Python 3.10 or newer
- pip
- A modern browser

Dependencies are Flask, Flask-WTF, Pillow, cryptography, and python-dotenv. SQLite is not needed because the application does not persist metadata.

## Quick start — Windows

After Python 3.10+ is installed, double-click **`start.bat`** in the project folder. On its first run, the launcher creates a private virtual environment, installs the required dependencies, and generates a random Flask secret in `.env`. It then starts the server and opens the application in your browser at <http://127.0.0.1:5000>. Keep the command window open while using the app; close that window to stop the server. On later runs, double-click `start.bat` again.

The first run needs an internet connection to install Python packages. If Python is not installed or the setup fails, the launcher displays an error in its command window. Do not share `.env`.

## Installation and run — Windows PowerShell

Open PowerShell in `C:\Users\vamsh\Downloads\Steganography`:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Replace the example `FLASK_SECRET_KEY` in `.env` with the random value printed above. Keep `.env` private; it is ignored by Git. Then run:

```powershell
python app.py
```

Open <http://127.0.0.1:5000>. If PowerShell prevents venv activation, use `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or invoke `.venv\Scripts\python.exe` directly.

## Installation and run — Kali Linux

Open a terminal in the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Put the generated value in `.env` as `FLASK_SECRET_KEY`, then start the app:

```bash
python app.py
```

Open <http://127.0.0.1:5000>. Keep the Flask development server bound to localhost; use a properly configured production WSGI server and HTTPS before deployment.

## Use the application

1. Select **Encode** and upload a valid PNG (maximum 8 MB).
2. Enter your text (up to 100,000 characters). Unicode is supported; an empty message is also supported by the algorithm.
3. Optionally enter a password. Save it securely and share it separately from the image.
4. Select **Encode and download**. A new randomized `stego-*.png` is downloaded; the source image is not changed.
5. Select **Decode**, upload the encoded PNG, and provide the password if one was used. Copy the recovered text if desired.

## How LSB works

The encoder creates a binary payload containing the four-byte `STG1` marker, a four-byte big-endian payload length, and the message bytes. It writes those bits, most significant bit first, into the least significant bit of each red, green, and blue channel in pixel order. A length-prefixed header makes extraction deterministic and detects images without a valid message or with truncated payloads. Before encoding, the application checks that the RGB image has enough channel bits for the entire header and payload. The resulting image retains the original dimensions and is saved as PNG to avoid lossy recompression.

When encryption is enabled, the message bytes are first encrypted with Fernet. A random 16-byte salt and the Fernet token are embedded after the `FSTE` marker. PBKDF2-HMAC-SHA256 with 600,000 iterations derives the key from the password. Fernet authenticates the ciphertext, so a wrong password or modified token fails authentication. Passwords and plaintext messages are not written to logs or stored by the application.

**Security note:** LSB steganography does not guarantee secrecy or integrity by itself and may be detected or destroyed by image transformations, resizing, or lossy formats. Encryption is recommended for sensitive content. Use a strong password and share it over a separate trusted channel.

## Tests

Run the standard-library test suite from the project directory:

```powershell
python -m unittest discover -s tests -v
```

```bash
python -m unittest discover -s tests -v
```

Tests cover plain and Unicode round trips, empty payloads, insufficient capacity, no-message images, dimensions and source preservation, PNG round trips, password encryption, wrong passwords, modified ciphertext, input validation, upload/message limits, CSRF, and Flask routes.

## Common errors and troubleshooting

- **`Set FLASK_SECRET_KEY...`**: configure a random private `FLASK_SECRET_KEY` in `.env`. The application intentionally refuses to run without it.
- **PowerShell cannot activate `.venv`**: adjust the current-user execution policy as shown above or run `.venv\Scripts\python.exe`.
- **`Only PNG images are supported`**: convert the carrier or stego image to PNG without resizing it. Converting an already embedded JPEG to PNG cannot restore lost LSB data.
- **`does not have enough capacity`**: choose a larger image or a shorter message. Encryption increases payload size.
- **`No valid hidden message`**: confirm the selected PNG was generated by this application and was not edited, resized, or recompressed after encoding.
- **Incorrect password / modified message**: Fernet authentication cannot distinguish a wrong password from a changed encrypted payload. Verify the password and use the original downloaded image.
- **Upload exceeds 8 MB**: select a smaller PNG. The request limit applies to the complete upload.
- **CSRF verification failed**: reload the page to get a fresh form token, then submit again.
- **Dependencies unavailable**: use a supported Python version and install `requirements.txt` inside the activated virtual environment.

## Add to GitHub

1. Inspect the files and confirm `.env` is not staged. `.gitignore` excludes secrets, virtual environments, and generated uploads.
2. Initialize and publish a repository:

   ```bash
   git init
   git add app.py start_app.py start.bat steganography.py encryption.py requirements.txt .env.example .gitignore README.md templates static tests uploads
   git status
   git commit -m "Build secure image steganography app"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
   git push -u origin main
   ```

3. Replace the example GitHub URL with your own repository. Never commit `.env` or real credentials.

## Resume description

> Built a responsive Flask image-steganography application that embeds and extracts UTF-8 messages in PNG RGB channels using length-prefixed LSB encoding. Added optional Fernet authenticated encryption with PBKDF2-HMAC-SHA256 password-based key derivation, CSRF protection, image-signature validation, upload limits, and automated unit tests.
