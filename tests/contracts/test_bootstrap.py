from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.bootstrap import SECRET_FILES, bootstrap


class BootstrapTest(unittest.TestCase):
    def test_double_bootstrap_preserves_files_and_hides_values(self):
        output = io.StringIO()
        with TemporaryDirectory() as tmp, redirect_stdout(output):
            root = Path(tmp) / "bookcourse"
            env = bootstrap(root=root, demo=True)
            secrets = root / "secrets"
            contents = {name: (secrets / name).read_bytes() for name in SECRET_FILES}
            self.assertEqual(len(set(contents.values())), len(SECRET_FILES))
            self.assertIn("COMPOSE_PROJECT_NAME=gds-academy-demo", env.read_text(encoding="utf8"))
            initial = env.read_bytes()
            bootstrap(root=root, demo=True)
            self.assertEqual(env.read_bytes(), initial)
            for name, value in contents.items():
                self.assertTrue((secrets / name).read_bytes() == value)
                self.assertFalse(value.strip() in initial or value.strip() in output.getvalue().encode())
            if os.name == "posix":
                self.assertEqual(secrets.stat().st_mode & 0o777, 0o700)
                self.assertEqual((secrets / "db_name").stat().st_mode & 0o777, 0o444)

    def test_refuse_weak_existing_password(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            path = root / "secrets" / "db_password"
            path.parent.mkdir()
            path.write_text("password", encoding="utf8")
            with self.assertRaises(RuntimeError):
                bootstrap(root=root, demo=True)
            self.assertEqual(path.read_text(encoding="utf8"), "password")
