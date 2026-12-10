import unittest
from bootdisk_ingest.adapters.kcd.late_dtx import occurrences,late_entries
class OccurrenceTests(unittest.TestCase):
 def test_duplicate_sections_do_not_inherit_previous_fields(self):
  blocks=occurrences('[K36]\r\nTitel=Pixia\r\nEkstra=help.exe\r\n[K36]\r\nTitel=Browser\r\n')
  self.assertEqual(blocks['K36'],[{'Titel':'Pixia','Ekstra':'help.exe'},{'Titel':'Browser'}])
 def test_unqualified_disc_is_not_rewritten(self):
  entries=[];self.assertEqual(late_entries('.',{'files':[]},'unknown','[Flytter]\nTitel=X',{},entries),[])
  self.assertEqual(entries,[])

import os,json
from pathlib import Path
@unittest.skipUnless(os.environ.get('BOOTDISK_LATE_DTX_SOURCES'), 'Original late-DTX sources not configured')
class OriginalMediaTests(unittest.TestCase):
 def test_source_fields_match_published_observations(self):
  from bootdisk_ingest.adapters.kcd.parser import parse_disc
  root=Path(os.environ['BOOTDISK_LATE_DTX_SOURCES'])
  for mid in ['kcd-13-2001','kcd-14-2001','kcd-4-2002']:
   with self.subTest(mid=mid):
    old=json.loads((root/'final'/(mid+'-observe/manifest.json')).read_text())
    files=old['file_inventory']
    inventory={'files':files,'by_path':{f['path']:f for f in files},'by_casefold_path':{f['path'].casefold():f for f in files}}
    new=parse_disc(root/mid,inventory)
    project=lambda entries:[(e['source_id'],e['raw'],e['normalized']) for e in entries]
    self.assertEqual(project(new['entries']),project(old['entries']))
