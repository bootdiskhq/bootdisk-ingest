import unittest
from types import SimpleNamespace as N
from unittest.mock import Mock
from bootdisk_ingest.formats.director.links import CastLinks
from bootdisk_ingest.formats.director.binary import DirectorError

class ShortCastTests(unittest.TestCase):
    def archives(self,bounds):
        movie=Mock();movie.libraries.return_value=[N(id=2,path='V_Norsk.cct',first_member=1,last_member=2505)]
        external=Mock();external.standalone_bounds.return_value=bounds
        external.keys.return_value=[N(tag='CAS*',parent=1024,child=5)]
        external.members.return_value=[N(slot=2453,script_id=0)];external.text.return_value=()
        return movie,external
    def test_strict_default(self):
        m,e=self.archives((1,2454))
        with self.assertRaises(DirectorError):CastLinks(m,{2:e})
    def test_partial_keeps_ids(self):
        m,e=self.archives((1,2454));links=CastLinks(m,{2:e},allow_short_external=True)
        self.assertIn((2,2454),links.members)
        self.assertIsNone(links.resolve(N(cast_library=2,cast_member=2505)))
    def test_wrong_base_rejected(self):
        m,e=self.archives((2,2454))
        with self.assertRaises(DirectorError):CastLinks(m,{2:e},allow_short_external=True)
    def test_larger_cast_rejected(self):
        m,e=self.archives((1,2506))
        with self.assertRaises(DirectorError):CastLinks(m,{2:e},allow_short_external=True)
