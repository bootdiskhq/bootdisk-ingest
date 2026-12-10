import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace as N
import unittest
from bootdisk_ingest.workshop_screenshots import discover, inspect

class Workshop:
    def __init__(self):
        self.frames=[];self.labels={};self.texts={};self.links=N(resolve=lambda s:getattr(s,'link',None))
    def frame(self,title,bitmaps=(),extra=()):
        n=len(self.frames)+1;sprites=[N(kind=0,channel=c) for c in range(1,121)]
        for channel,member in bitmaps:
            raw=bytearray(30);struct.pack_into('>hhhh',raw,2,0,0,240,320)
            sprites[channel-1]=N(kind=1,channel=channel,link=N(library=1,member=member,cast=N(kind=1,data=bytes(raw))))
        sprites[113]=N(kind=3,channel=114);self.texts[n,114]=title
        for i,text in enumerate(extra,70):sprites[i-1]=N(kind=3,channel=i);self.texts[n,i]=text
        frame=N(number=n,sprites=sprites);self.frames.append(frame);return n
    def text(self,f,c):
        t=self.texts.get((f.number,c));return {'text':{'cp1252_view':t}} if t else None

def entry(sid='I1',title='Example',label='ExampleStart'):
    return {'source_id':sid,'normalized':{'title':title},'raw':{'Label':label},'files':{'discovered':{'icon':{'exists':True,'is_file':True}}}}

class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.w=Workshop();self.w.labels[b'ExampleStart']=[self.w.frame('Example')];self.e=entry()
    def result(self):return discover({'entries':[self.e]},self.w)
    def test_icon_does_not_stop_independent_screenshot_search(self):
        self.w.frame('Example',[(2,10)]);s,r=self.result();self.assertEqual(s['I1']['navigation']['frame'],2)
    def test_persistent_introduction_icon_is_not_a_screenshot(self):
        self.w=Workshop();self.w.labels[b'ExampleStart']=[self.w.frame('Example',[(3,10)])]
        self.w.frame('Example',[(3,10)]);self.assertFalse(self.result()[0])
    def test_body_mention_is_not_a_lesson_heading(self):
        self.w.frame('Unlisted program',[(3,10)],['Example']);self.assertFalse(self.result()[0])
    def test_existing_screenshot_not_replaced(self):
        self.e['files']['discovered']['screenshot']={'exists':True,'is_file':True};self.w.frame('Example',[(2,10)])
        s,r=self.result();self.assertFalse(s);self.assertEqual(r[0]['status'],'existing')
    def test_wrong_heading_is_never_attached(self):
        self.w.frame('Another',[(2,10)]);self.assertFalse(self.result()[0])
    def test_multiple_bitmaps_reported_as_ambiguous(self):
        self.w.frame('Example',[(2,10),(3,11)]);s,r=self.result();self.assertFalse(s);self.assertEqual(r[0]['reason'],'ambiguous_lesson_bitmaps')
    def test_shared_desktop_detected_even_for_unlisted_program(self):
        self.w.frame('Example',[(2,10)]);self.w.frame('Unlisted',[(2,10)]);self.assertFalse(self.result()[0])
    def test_neighbor_program_boundary(self):
        self.w.frame('Example');self.w.labels[b'OtherStart']=[self.w.frame('Other')];self.w.frame('Example',[(2,10)])
        s,r=discover({'entries':[self.e,entry('I2','Other','OtherStart')]},self.w);self.assertNotIn('I1',s)
    def test_reused_start_marker_inside_lesson_does_not_truncate(self):
        self.w.labels[b'ReusedStart']=[self.w.frame('Example',[(2,10)])];self.assertIn('I1',self.result()[0])
    def test_wrong_introduction_even_with_unique_label(self):
        self.w.texts[1,114]='Other';self.w.frame('Example',[(2,10)]);self.assertFalse(self.result()[0])
    def test_conflicting_version_is_not_selected(self):
        self.e['normalized']['title']='Stats 2000';self.w.texts[1,114]='Stats 2000';self.w.frame('Stats 2000',[(2,10)],['Exit closes Stats98'])
        s,r=self.result();self.assertFalse(s);self.assertEqual(r[0]['reason'],'lesson_version_conflict')

class OutputTests(unittest.TestCase):
    def test_source_output_and_existing_output_refused(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'source';root.mkdir()
            for target in [root/'images',root]:
                with self.assertRaises(ValueError):inspect(root,Path(t)/'nonexistent.json',target)
    def test_absent_container_still_accounts_for_every_entry(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'source';root.mkdir();m=Path(t)/'manifest.json';m.write_text(json.dumps({'entries':[entry()],'file_inventory':[]}))
            r=inspect(root,m,Path(t)/'out');self.assertFalse(r['applicable']);self.assertEqual(len(r['entries']),1);self.assertEqual(r['entries'][0]['status'],'unresolved')

@unittest.skipUnless(os.environ.get('BOOTDISK_INTRODUCTION_SOURCES'),'Original media not configured')
class OriginalMediaTests(unittest.TestCase):
    def test_three_original_discs(self):
        root=Path(os.environ['BOOTDISK_INTRODUCTION_SOURCES'])
        for mid in ['kcd-13-2001','kcd-14-2001','kcd-4-2002']:
            with self.subTest(mid=mid),tempfile.TemporaryDirectory() as t:
                manifest=root/'final'/(mid+'-observe/manifest.json');r=inspect(root/mid,manifest,Path(t)/'out');rows={x['entry']:x for x in r['entries']}
                self.assertEqual(len(rows),len(json.loads(manifest.read_bytes())['entries']))
                images=json.loads((Path(t)/'out/images/images.json').read_text())
                self.assertEqual(images['method'],'kcd-independent-lesson-screenshots-1')
                selected={a['entry_source_id'] for a in images['assets']}
                self.assertTrue(all(not o['issues'] for o in images['outcomes'] if o['entry'] in selected))
                if mid=='kcd-13-2001':
                    self.assertEqual(sum(x['status']=='selected' for x in rows.values()),30)
                    for sid in ['I1','I5','I12','I20','I25']:self.assertEqual(rows[sid]['status'],'selected')
                    for sid in ['I24','I27','I29','I30','I37']:self.assertEqual(rows[sid]['status'],'unresolved')
                if mid!='kcd-4-2002':self.assertEqual(rows['I15']['status'],'unresolved')
                else:self.assertEqual(rows['I13']['status'],'selected')
