import unittest
from bootdisk_ingest.adapters.hjemmepc.sections import sections
from bootdisk_ingest.adapters.hjemmepc.html_menu import resolve_local_link
from unittest.mock import patch
from hashlib import sha256


class MenuTests(unittest.TestCase):
    def test_file_archive_groups_variants(self):
        source = (b'<font size="+3">Pakking</font><font size="+3"></font>Tekst'
                  b'<a href="../a.exe">95</a><a href="../b.exe">31</a>'
                  b'<font size="+3">Leser</font>Omtale<a href="../c.exe">Les</a>')
        groups = list(sections(source, "html/filarkivet.html", lambda p: None))
        self.assertEqual([g["title"] for g in groups], ["Pakking", "Leser"])
        self.assertEqual([len(g["links"]) for g in groups], [2, 1])

    def test_unknown_graphic_cannot_reuse_a_filename(self):
        source = (b'<img height=38 src="Rectangle_a.gif">'
                  b'<img height=120 src="Rectangle_b.gif"><a href="a.exe">Start</a>')
        mapping = {sha256(b"a").hexdigest(): "Title", sha256(b"b").hexdigest(): "Text"}
        with patch.dict("bootdisk_ingest.adapters.hjemmepc.sections.TEXT", mapping):
            for last, count in [(b"b", 1), (b"changed", 0), (None, 0)]:
                def read(path):
                    return b"a" if path.endswith("a.gif") else last
                self.assertEqual(len(list(sections(source, "html/spill.html", read))), count)
                self.assertFalse(list(sections(source+b'<a href="b.exe">Next</a>', "html/spill.html", read)))

    def test_external_paths(self):
        for path in ["../../outside", "https://example.org/a.exe", "//example.org", "%2e%2e/%2e%2e/a"]:
            self.assertIsNone(resolve_local_link("html/index.html", path))
