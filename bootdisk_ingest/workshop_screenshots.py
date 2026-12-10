"""Discover lesson screenshots independently of introduction icons."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
import re
from pathlib import Path
import struct
import tempfile
from .legacy_tools import observe
from .workshop_images import extract
def normalized_title(text):
    return re.sub(r'[^a-z0-9]', '', text.casefold())

EXCLUDED = {1,7,8,30,60,99,107,108,109,110,111,112,115,116,117,118,119,120}

def values(w, frame):
    return [t['text']['cp1252_view'].strip() for s in frame.sprites if s.kind
            for t in [w.text(frame,s.channel)] if t]

def headings(w,frame):
    # Qualified Director workshop title channels; ordinary body text is not a heading.
    return [t['text']['cp1252_view'].strip() for c in (2,39,114) if c<=len(frame.sprites)
            for t in [w.text(frame,c)] if t]

def version_conflict(title,texts):
    match=re.fullmatch(r'(.*?)([0-9]+(?:[.][0-9]+)*[a-z]*)',title.strip(),re.I)
    if not match:return False
    stem=normalized_title(match[1])
    if len(stem)<3:return False
    expected=''.join(c for c in match[2] if c.isdigit())
    return any(v!=expected for text in texts for v in re.findall(re.escape(stem)+r'([0-9]+)',normalized_title(text)))

def introduction(w, entry):
    title=normalized_title(entry['normalized']['title']);label=entry.get('raw',{}).get('Label')
    if label:
        starts={n for name,ns in w.labels.items() if name.lower()==label.encode('cp1252').lower() for n in ns}
    else:
        evidence=entry.get('evidence',{});label=(evidence.get('destination') or {}).get('cp1252_view')
        starts={evidence.get('frame_action',{}).get('frame')} if label else set()
    starts={n for n in starts if type(n) is int and 1<=n<=len(w.frames)}
    matches=[n for n in starts if any(normalized_title(t)==title for t in headings(w,w.frames[n-1]))]
    return matches[0] if len(matches)==1 else None

def discover(manifest,w):
    entries=manifest['entries'];starts={e['source_id']:introduction(w,e) for e in entries}
    titles={normalized_title(e['normalized']['title']) for e in entries};sections={};usage=defaultdict(set);conflicts=set()
    # Shared desktop/navigation artwork must be detected even on unlisted lessons.
    for frame in w.frames:
        frame_headings={normalized_title(t['text']['cp1252_view']) for channel in (2,39,114) if channel<=len(frame.sprites) for t in [w.text(frame,channel)] if t and 1<len(t['text']['cp1252_view'].strip())<65}
        for sprite in frame.sprites:
            link=w.links.resolve(sprite) if sprite.kind else None
            if link and link.cast.kind==1:usage[(link.library,link.member)].update(frame_headings)
    boundaries={n for n in starts.values() if n}
    # Repeated labels ending in Start also occur inside lessons; only verified introductions bound sections.
    for e in entries:
        sid=e['source_id'];start=starts[sid];title=normalized_title(e['normalized']['title']);frames=[]
        if start:
            intro_art={(link.library,link.member) for sprite in w.frames[start-1].sprites if sprite.kind for link in [w.links.resolve(sprite)] if link and link.cast.kind==1}
            end=min([n for n in boundaries if n>start]+[len(w.frames)+1,start+33])
            for frame in w.frames[start:end-1]:
                texts=values(w,frame);norm={normalized_title(t) for t in texts}
                if title in norm and version_conflict(e['normalized']['title'],texts):conflicts.add(sid)
                if title not in {normalized_title(t) for t in headings(w,frame)} or (norm & titles)-{title}:continue
                pictures=[]
                for sprite in frame.sprites:
                    link=w.links.resolve(sprite) if sprite.kind else None
                    if not link or link.cast.kind!=1 or sprite.channel in EXCLUDED or len(link.cast.data)<24:continue
                    top,left,bottom,right=struct.unpack('>hhhh',link.cast.data[2:10]);width,height=right-left,bottom-top
                    if not (120<=width<=1024 and 80<=height<=768):continue
                    key=(link.library,link.member)
                    if key in intro_art:continue
                    usage[key].add(title)
                    pictures.append({'frame':frame.number,'channel':sprite.channel,'library':link.library,'member':link.member,'width':width,'height':height})
                frames.append(pictures)
        sections[sid]=frames
    selections={};outcomes=[]
    for e in entries:
        sid=e['source_id'];existing=e.get('files',{}).get('discovered',{}).get('screenshot',{});row={'entry':sid,'title':e['normalized']['title']}
        if existing.get('exists') is True and existing.get('is_file') is True:
            row.update(status='existing',reason='explicit_screenshot_file')
        elif sid in conflicts:row.update(status='unresolved',reason='lesson_version_conflict')
        elif starts[sid] is None:row.update(status='unresolved',reason='no_unique_title_bound_introduction')
        else:
            selected=None;ambiguous=False
            for pictures in sections[sid]:
                unique={(p['library'],p['member']):p for p in pictures if len(usage[(p['library'],p['member'])])==1}
                if len(unique)>1:ambiguous=True;continue
                if len(unique)==1:selected=next(iter(unique.values()));break
            if selected:
                selections[sid]={'navigation':{'frame':selected['frame'],'channel':selected['channel']}}
                row.update(status='selected',reason='unique_nonshared_bitmap_on_exact_title_lesson',selection=selected,introduction_frame=starts[sid])
            else:row.update(status='unresolved',reason='ambiguous_lesson_bitmaps' if ambiguous else 'no_separate_lesson_bitmap')
        outcomes.append(row)
    return selections,outcomes

def replay_reviewed(manifest,workshop,selections,outcomes):
    """Reuse human-reviewed exceptions only on the exact original menus/casts.

    Generated timestamps may differ; source bytes and every selected bitmap cannot.
    New sources still use discovery, never a title-only alias table.
    """
    profiles=json.loads((Path(__file__).parent/'profiles/reviewed_lesson_images.json').read_text())
    inventory={r['path']:r['sha256'] for r in manifest['file_inventory']}
    entries={e['source_id']:e for e in manifest['entries']};rows={r['entry']:r for r in outcomes};expected={}
    for profile in profiles:
        if not all(inventory.get(path)==digest for path,digest in profile['sources'].items()):continue
        for reviewed in profile['selections']:
            sid=reviewed['entry'];entry=entries.get(sid)
            if entry is None or rows[sid]['status']=='existing':continue
            if entry['normalized']['title']!=reviewed['title'] or entry.get('raw',{}).get('Label')!=reviewed['label']:continue
            number=reviewed['frame'];channel=reviewed['channel'];frame=workshop.frames[number-1]
            link=workshop.links.resolve(frame.sprites[channel-1])
            if (not link or link.cast.kind!=1 or (link.library,link.member,link.cast.resource_id)!=(reviewed['library'],reviewed['member'],reviewed['member_resource'])
                    or hashlib.sha256(link.cast.data).hexdigest()!=reviewed['metadata_sha256'] or reviewed['heading'].strip() not in values(workshop,frame)):
                raise ValueError('Reviewed screenshot evidence changed: '+sid)
            selections[sid]={'navigation':{'frame':number,'channel':channel}}
            rows[sid].update(status='selected',reason='replayed_source_bound_visual_review',introduction_frame=reviewed['introduction_frame'],selection=selections[sid]['navigation'])
            expected[sid]=reviewed['pixels_sha256']
    return expected

def inspect(source,manifest_path,output):
    source=Path(source).resolve();output=Path(output).absolute();target=output.resolve();manifest_path=Path(manifest_path)
    if output.exists() or output.is_symlink() or target.is_relative_to(source) or source.is_relative_to(target):
        raise ValueError('Output must be new and separate from source media')
    raw=manifest_path.read_bytes();manifest=json.loads(raw);ref='sha256:'+hashlib.sha256(raw).hexdigest()
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.lesson-screenshots-',dir=output.parent) as temp:
        stage=Path(temp)/'result';stage.mkdir()
        applicable=any(f['path'].casefold() in ('k-cn.dcr','k-cn.dxr') for f in manifest['file_inventory'])
        if applicable:
            context={};observe(source,manifest_path,context=context,introductions_only=True)
            selections,outcomes=discover(manifest,context['workshop'])
            expected=replay_reviewed(manifest,context['workshop'],selections,outcomes)
            images=extract(manifest_path,context,stage/'images',selections=selections,selection_rule='Independent lesson screenshot: exact title, bounded section, unique non-shared bitmap')
            extracted={a['entry_source_id'] for a in images['assets']}
            images['method']='kcd-independent-lesson-screenshots-1'
            for outcome in images['outcomes']:
                if outcome['entry'] in extracted:outcome['issues']=[]
            for asset in images['assets']:
                if asset['entry_source_id'] in expected and asset['pixels']['sha256']!=expected[asset['entry_source_id']]:raise ValueError('Reviewed bitmap pixels changed')
                asset['kind']='screenshot'
                if asset['entry_source_id'] in expected:asset['selection']['rule']='Replayed visual review bound to original menu/cast hashes and exact bitmap metadata/pixels'
                asset['selection']['introduction_frame']=next(r['introduction_frame'] for r in outcomes if r['entry']==asset['entry_source_id'])
            for row in outcomes:
                if row['status']=='selected' and row['entry'] not in extracted:row.update(status='unresolved',reason='unsupported_or_invalid_bitmap')
            (stage/'images/images.json').write_text(json.dumps(images,ensure_ascii=False,indent=2)+'\n')
        else:
            outcomes=[{'entry':e['source_id'],'title':e['normalized']['title'],'status':'existing' if e.get('files',{}).get('discovered',{}).get('screenshot',{}).get('exists') else 'unresolved','reason':'no_supported_lesson_container'} for e in manifest['entries']]
        report={'schema':'bootdisk-screenshot-coverage-1','manifest':ref,'applicable':applicable,'entries':outcomes}
        (stage/'coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');os.rename(stage,output)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('manifest',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();r=inspect(a.source,a.manifest,a.output)
    print(json.dumps({s:sum(x['status']==s for x in r['entries']) for s in ('existing','selected','unresolved')}))

if __name__=='__main__':main()
