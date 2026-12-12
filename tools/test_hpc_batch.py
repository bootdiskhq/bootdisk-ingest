import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from homepc_batch import KNOWN, main, wanted
from hpc_supplement import paragraphs
from hpc_profiles import read_blocks
from hpc_disc import Disc


class TestBatch(unittest.TestCase):
    def test_known(self):
        self.assertEqual(len(set(KNOWN.values())), 19)
        for sha in KNOWN:
            self.assertEqual(len(bytes.fromhex(sha)), 32)

    def test_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / "new.iso").write_bytes(b"unknown")
            with patch(
                "sys.argv", ["batch", folder, str(p / "out")]
            ), self.assertRaises(SystemExit):
                main()
            self.assertFalse(list((p / "out").iterdir()))

    def test_paragraphs(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "full.htm"
            f.write_bytes(
                "<head><p>skip</p></head><body><p>Blå &amp; <b>grønn</b></p>".encode(
                    "cp1252"
                )
            )
            self.assertEqual(paragraphs(f), ["Blå & grønn"])

    def test_blocks(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "menu"
            f.write_bytes(b"20," + b"a" * 20 + b"\r" + b"b" * 11 + b"20,short")
            self.assertEqual(read_blocks(f), ["a" * 20 + "\r" + "b" * 11])

    def test_filter(self):
        self.assertTrue(wanted(10, "BeOS/bilder/bedesktop.jpg", 10000))
        self.assertFalse(wanted(10, "tools/setup.exe", 600))
        self.assertFalse(wanted(10, "start.exe", 999999999))

    def test_truncated(self):
        with tempfile.NamedTemporaryFile() as f:
            with self.assertRaises(ValueError):
                Disc(f.name)


if __name__ == "__main__":
    unittest.main()
