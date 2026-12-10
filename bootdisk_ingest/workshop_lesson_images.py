"""Replay reviewed lesson bitmap selections against immutable source evidence.

A profile is an explicit review, not a heuristic that guesses from nearby frames.
Existing introduction icons do not prevent extracting a separate screenshot.
"""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from .legacy_tools import observe
from .workshop_images import extract
from .workshop_introductions import normalized_title


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_profile(profile, manifest_raw, workshop):
    require(profile.get('schema') == 'bootdisk-reviewed-lesson-images-1', 'invalid profile schema')
    digest = 'sha256:' + hashlib.sha256(manifest_raw).hexdigest()
    require(profile.get('manifest') == digest, 'profile manifest mismatch')
    entries = {e['source_id']: e for e in json.loads(manifest_raw)['entries']}
    selections = {}
    for row in profile['selections']:
        sid = row['entry']
        require(sid in entries and sid not in selections, 'unknown or duplicate entry')
        require(entries[sid]['normalized']['title'] == row['title'], 'entry title mismatch')
        require(bool(row.get('review_note', '').strip()), 'review note required')
        label = entries[sid].get('raw', {}).get('Label')
        require(label and row['label'] == label, 'source label mismatch')
        starts = {n for name, ns in workshop.labels.items()
                  if name.lower() == label.encode('cp1252').lower() for n in ns}
        if len(starts) != 1:
            starts = {n for n in starts if 1 <= n <= len(workshop.frames)
                      and any(t and normalized_title(t['text']['cp1252_view']) == normalized_title(row['title'])
                              for sprite in workshop.frames[n - 1].sprites if sprite.kind
                              for t in [workshop.text(workshop.frames[n - 1], sprite.channel)])}
        require(starts == {row['introduction_frame']}, 'introduction not unique')
        number, channel = row['frame'], row['channel']
        require(type(number) is int and row['introduction_frame'] < number <= len(workshop.frames), 'invalid lesson frame')
        frame = workshop.frames[number - 1]
        require(type(channel) is int and 1 <= channel <= len(frame.sprites), 'invalid sprite channel')
        values = [t['text']['cp1252_view'] for s in frame.sprites if s.kind
                  for t in [workshop.text(frame, s.channel)] if t]
        require(row['heading'] in values, 'reviewed lesson heading missing')
        link = workshop.links.resolve(frame.sprites[channel - 1])
        require(link and link.cast.kind == 1, 'selected sprite is not bitmap')
        require((link.library, link.member, link.cast.resource_id) ==
                (row['library'], row['member'], row['member_resource']), 'bitmap identity mismatch')
        require(hashlib.sha256(link.cast.data).hexdigest() == row['metadata_sha256'], 'bitmap metadata changed')
        selections[sid] = {'navigation': {'frame': number, 'channel': channel}}
    return selections


def inspect(source, manifest, profile_path, output):
    raw = Path(manifest).read_bytes()
    profile_raw = Path(profile_path).read_bytes()
    profile = json.loads(profile_raw)
    context = {}
    observe(source, manifest, context=context, introductions_only=True)
    selections = validate_profile(profile, raw, context['workshop'])
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink(), 'output must be new')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.lesson-images-', dir=output.parent) as temp:
        stage = Path(temp) / 'result'
        report = extract(manifest, context, stage, selections=selections,
                         selection_rule='Visually reviewed original lesson bitmap; exact source-bound profile')
        require(len(report['assets']) == len(selections), 'not all reviewed images could be extracted')
        rows = {r['entry']: r for r in profile['selections']}
        for asset in report['assets']:
            row = rows[asset['entry_source_id']]
            require(asset['pixels']['sha256'] == row['pixels_sha256'], 'reviewed bitmap pixels changed')
            asset['kind'] = 'screenshot'
            asset['selection']['review'] = row
        report['method'] = 'kcd-reviewed-lesson-images-1'
        report['review_profile_sha256'] = hashlib.sha256(profile_raw).hexdigest()
        report['outcomes'] = [{'entry': sid, 'issues': []} for sid in selections]
        (stage / 'images.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        os.rename(stage, output)
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'manifest', 'profile', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    inspect(args.source, args.manifest, args.profile, args.output)


if __name__ == '__main__':
    main()
