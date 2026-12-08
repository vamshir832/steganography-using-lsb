import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
VENV_DIR = PROJECT_DIR / ".venv"
VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe"
APP_URL = "http://127.0.0.1:5000"
REQUIRED_MODULES = ("flask", "flask_wtf", "PIL", "cryptography", "dotenv")


def configure_secret():
    env_path = PROJECT_DIR / ".env"
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    changed = not env_path.exists()
    secret_line = next(
        (index for index, line in enumerate(lines) if line.startswith("FLASK_SECRET_KEY=")),
        None,
    )
    if secret_line is not None:
        value = lines[secret_line].split("=", 1)[1].strip().strip("'\"")
        if not value or value == "replace-with-a-random-secret-key":
            lines[secret_line] = f"FLASK_SECRET_KEY={secrets.token_hex(32)}"
            changed = True
    else:
        lines.append(f"FLASK_SECRET_KEY={secrets.token_hex(32)}")
        changed = True

    if not any(line.startswith("FLASK_DEBUG=") for line in lines):
        lines.append("FLASK_DEBUG=0")
        changed = True
    if changed:
        env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def prepare_environment():
    if sys.version_info < (3, 10):
        raise RuntimeError("Python 3.10 or newer is required.")
    if not VENV_PYTHON.exists():
        print("Creating the application's virtual environment...")
        subprocess.run(
            [sys.executable, "-m", "venv", str(VENV_DIR)],
            cwd=PROJECT_DIR,
            check=True,
        )

    missing = subprocess.run(
        [
            str(VENV_PYTHON),
            "-c",
            "import importlib.util, sys; sys.exit(0 if all(importlib.util.find_spec(m) for m in sys.argv[1:]) else 1)",
            *REQUIRED_MODULES,
        ],
        cwd=PROJECT_DIR,
        check=False,
    )
    if missing.returncode:
        print("Installing the application's dependencies (first run only)...")
        subprocess.run(
            [
                str(VENV_PYTHON),
                "-m",
                "pip",
                "install",
                "-r",
                str(PROJECT_DIR / "requirements.txt"),
            ],
            cwd=PROJECT_DIR,
            check=True,
        )

    configure_secret()


def ensure_port_available():
    with socket.socket() as connection:
        if connection.connect_ex(("127.0.0.1", 5000)) == 0:
            raise RuntimeError(
                "Port 5000 is already in use. Close the other application and try again."
            )


def wait_for_server(process):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                "The Flask server stopped during startup. Check the error shown above."
            )
        try:
            with urllib.request.urlopen(APP_URL, timeout=1):
                return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.25)
    raise RuntimeError("The server did not become ready within 30 seconds.")


def main():
    prepare_environment()
    ensure_port_available()
    print("Starting Secure Image Steganography...")
    process = subprocess.Popen(
        [str(VENV_PYTHON), "app.py"],
        cwd=PROJECT_DIR,
        env={**os.environ, "FLASK_DEBUG": "0"},
    )
    try:
        wait_for_server(process)
        print(f"Opening {APP_URL}")
        webbrowser.open(APP_URL)
        print("Keep this window open while using the application.")
        process.wait()
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait()


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"\nCould not start the application: {error}", file=sys.stderr)
        sys.exit(1)
