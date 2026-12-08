import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import start_app


class LauncherTests(unittest.TestCase):
    def test_configure_secret_creates_private_random_key(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(start_app, "PROJECT_DIR", Path(folder)):
                start_app.configure_secret()
                contents = (Path(folder) / ".env").read_text(encoding="utf-8")

        match = re.search(r"^FLASK_SECRET_KEY=([0-9a-f]{64})$", contents, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertIn("FLASK_DEBUG=0", contents)

    def test_configure_secret_preserves_existing_key(self):
        with tempfile.TemporaryDirectory() as folder:
            env_path = Path(folder) / ".env"
            env_path.write_text(
                "FLASK_SECRET_KEY=my-existing-private-key\nCUSTOM_SETTING=kept\n",
                encoding="utf-8",
            )
            with patch.object(start_app, "PROJECT_DIR", Path(folder)):
                start_app.configure_secret()
            contents = env_path.read_text(encoding="utf-8")

        self.assertIn("FLASK_SECRET_KEY=my-existing-private-key", contents)
        self.assertIn("CUSTOM_SETTING=kept", contents)
        self.assertIn("FLASK_DEBUG=0", contents)


if __name__ == "__main__":
    unittest.main()
