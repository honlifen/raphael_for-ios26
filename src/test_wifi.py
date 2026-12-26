from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "platform/wifi"))
from check_rmtfs import PARTS, check


class WifiOverlay(unittest.TestCase):
    def test_private_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            directory = root / "private/var/local/fw/rmtfs"
            directory.mkdir(parents=True)
            with self.assertRaises(FileNotFoundError):
                check(root)
            for name in PARTS:
                part = directory / name
                part.write_bytes(b"mock")
                part.chmod(0o600)
            check(root)
            part.chmod(0o644)
            with self.assertRaises(ValueError):
                check(root)
            part.chmod(0o600)
            part.write_bytes(b"")
            with self.assertRaises(ValueError):
                check(root)
            part.unlink()
            part.symlink_to(PARTS[0])
            with self.assertRaises(ValueError):
                check(root)
