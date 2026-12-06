import unittest
from types import SimpleNamespace as N
from unittest.mock import Mock
from bootdisk_ingest.workshop_introductions import description_conflicts
from bootdisk_ingest.formats.director.links import CastLinks
from bootdisk_ingest.formats.director.binary import DirectorError

class IntroductionTests(unittest.TestCase):
    def test_wrong_description(self):
        self.assertEqual(description_conflicts('PropertiesPlus', 'Diskspace legger seg som et ikon.', ['PropertiesPlus', 'Diskspace']), ['Diskspace'])
    def test_comparison(self):
        self.assertEqual(description_conflicts('PropertiesPlus', 'PropertiesPlus brukes sammen med Diskspace.', ['PropertiesPlus', 'Diskspace']), [])
    def test_generic_description(self):
        self.assertEqual(description_conflicts('AdAware', 'Fjerner uønskede annonser.', ['AdAware','Diskspace']), [])
    def test_short_names(self):
        self.assertEqual(description_conflicts('Example', 'Lag en mappe.', ['Map']), [])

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

import os
import tempfile
import contextlib
import io
from pathlib import Path
from bootdisk_ingest.workshop_introductions import inspect

@unittest.skipUnless(os.environ.get('BOOTDISK_INTRODUCTION_SOURCES'), 'Original workshop CDs not configured')
class OriginalMediaTests(unittest.TestCase):
    def test_three_original_cds(self):
        root=Path(os.environ['BOOTDISK_INTRODUCTION_SOURCES'])
        for mid in ['kcd-13-2001','kcd-14-2001','kcd-4-2002']:
            with self.subTest(mid=mid), tempfile.TemporaryDirectory() as tmp:
                with contextlib.redirect_stdout(io.StringIO()):
                    report=inspect(root/mid,root/'final'/(mid+'-observe/manifest.json'),Path(tmp)/'result')
                texts={t['entry']:t for t in report['texts']}
                if mid=='kcd-13-2001':
                    self.assertIn('Ad-aware', texts['I1']['value'])
                    self.assertIn('NVMax', texts['I37']['value'])
                if mid!='kcd-4-2002':
                    self.assertFalse(texts['I24']['publication_eligible'])
                    self.assertIn('Diskspace', texts['I24']['value'])
                self.assertTrue(report['sources'])
