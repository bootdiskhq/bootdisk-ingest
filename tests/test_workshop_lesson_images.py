import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace as N
import tempfile
import unittest
from bootdisk_ingest.workshop_lesson_images import validate_profile, inspect

class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.raw=json.dumps({'entries':[{'source_id':'I1','normalized':{'title':'Example'},'raw':{'Label':'ExampleStart'}}]}).encode()
        self.link=N(library=1,member=2,cast=N(kind=1,resource_id=3,data=b'metadata'))
        self.w=N(labels={b'ExampleStart':[1]},frames=[N(sprites=[N(kind=1,channel=1)]),N(sprites=[N(kind=1,channel=1)])],text=lambda f,c:{'text':{'cp1252_view':'Example'}},links=N(resolve=lambda s:self.link))
        self.p={'schema':'bootdisk-reviewed-lesson-images-1','manifest':'sha256:'+hashlib.sha256(self.raw).hexdigest(),'selections':[{'entry':'I1','title':'Example','label':'ExampleStart','introduction_frame':1,'frame':2,'channel':1,'heading':'Example','library':1,'member':2,'member_resource':3,'metadata_sha256':hashlib.sha256(b'metadata').hexdigest(),'review_note':'Reviewed'}]}
    def test_exact_selection(self):
        self.assertEqual(validate_profile(self.p,self.raw,self.w),{'I1':{'navigation':{'frame':2,'channel':1}}})
    def test_wrong_manifest(self):
        with self.assertRaisesRegex(ValueError,'manifest mismatch'):validate_profile(self.p,self.raw+b' ',self.w)
    def test_neighbor_heading(self):
        self.w.text=lambda f,c:{'text':{'cp1252_view':'Different program'}}
        with self.assertRaisesRegex(ValueError,'heading missing'):validate_profile(self.p,self.raw,self.w)
    def test_changed_bitmap(self):
        self.link.cast.data=b'changed'
        with self.assertRaisesRegex(ValueError,'metadata changed'):validate_profile(self.p,self.raw,self.w)
    def test_duplicate_rejected(self):
        self.p['selections']*=2
        with self.assertRaisesRegex(ValueError,'duplicate'):validate_profile(self.p,self.raw,self.w)
    def test_changed_label(self):
        self.p['selections'][0]['label']='Other'
        with self.assertRaisesRegex(ValueError,'label mismatch'):validate_profile(self.p,self.raw,self.w)
    def test_wrong_member(self):
        self.link.member=4
        with self.assertRaisesRegex(ValueError,'identity mismatch'):validate_profile(self.p,self.raw,self.w)
    def test_no_review_note(self):
        self.p['selections'][0]['review_note']=' '
        with self.assertRaisesRegex(ValueError,'review note'):validate_profile(self.p,self.raw,self.w)

@unittest.skipUnless(os.environ.get('BOOTDISK_INTRODUCTION_SOURCES'),'Original media not configured')
class OriginalMediaTests(unittest.TestCase):
    def test_reviewed_originals(self):
        root=Path(os.environ['BOOTDISK_INTRODUCTION_SOURCES']);profiles=Path(__file__).resolve().parents[1]/'docs/lesson-image-profiles'
        for mid,count in [('kcd-13-2001',30),('kcd-4-2002',1)]:
            with self.subTest(mid=mid),tempfile.TemporaryDirectory() as temp:
                report=inspect(root/mid,root/'final'/(mid+'-observe/manifest.json'),profiles/(mid+'.json'),Path(temp)/'images')
                self.assertEqual(len(report['assets']),count)
                self.assertTrue(all(a['kind']=='screenshot' for a in report['assets']))
                self.assertTrue(all(not r['issues'] for r in report['outcomes']))
