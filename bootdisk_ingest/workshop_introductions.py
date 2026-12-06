"""Observe DTX-linked Director introduction text and artwork without running menus."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from .legacy_tools import observe
from .workshop_images import extract
from .director_images import bitmap_layout


def normalized_title(text):
    return re.sub(r'[^a-z0-9]', '', text.casefold())


def description_conflicts(title, value, known_titles):
    """Flag another menu title in text lacking its own title; never rewrite it."""
    own = normalized_title(title)
    compact = normalized_title(value)
    if own and own in compact:
        return []
    return sorted({other for other in known_titles
                   if len(normalized_title(other)) >= 7
                   and normalized_title(other) != own
                   and normalized_title(other) in compact})


def inspect(source, manifest_path, output):
    context = {}
    observe(source, manifest_path, context=context, introductions_only=True)
    workshop = context['workshop']
    raw = Path(manifest_path).read_bytes()
    manifest = json.loads(raw)
    reference = 'sha256:' + hashlib.sha256(raw).hexdigest()
    known_titles = [e['normalized']['title'] for e in manifest['entries']]
    candidates = {}
    outcomes = []
    for entry in manifest['entries']:
        label = entry.get('raw', {}).get('Label')
        if not label:
            continue
        frames = sorted({number for name, numbers in workshop.labels.items()
                         if name.lower() == label.encode('cp1252').lower()
                         for number in numbers if 1 <= number <= len(workshop.frames)})
        title = normalized_title(entry['normalized']['title'])
        if len(frames) != 1:
            # A repeated or stale marker requires a unique, exact heading.
            search = frames or sorted({n for numbers in workshop.labels.values()
                                       for n in numbers if 1 <= n <= len(workshop.frames)})
            matches = []
            for number in search:
                frame = workshop.frames[number - 1]
                texts = [workshop.text(frame, s.channel) for s in frame.sprites if s.kind]
                if any(t and normalized_title(t['text']['cp1252_view']) == title for t in texts) and any(
                    t and 'begynne' in t['text']['cp1252_view'] for t in texts
                ):
                    matches.append(number)
            frames = matches
        if not frames:
            # Some stale DTX labels have a uniquely named title marker instead.
            markers = {n for name, numbers in workshop.labels.items()
                       if normalized_title(name.decode('cp1252')) == title
                       for n in numbers if 1 <= n < len(workshop.frames)}
            if len(markers) == 1:
                number = next(iter(markers)) + 1
                frame = workshop.frames[number - 1]
                values = [t['text']['cp1252_view'] for sprite in frame.sprites if sprite.kind
                          for t in [workshop.text(frame, sprite.channel)] if t]
                if any(normalized_title(v) == title for v in values) and any(
                    len(v) >= 80 and title in normalized_title(v) for v in values
                ):
                    frames = [number]
        if len(frames) != 1:
            outcomes.append({'entry': entry['source_id'], 'issue': 'introduction_not_unique', 'frames': frames})
            continue
        candidates[entry['source_id']] = (entry, workshop.frames[frames[0] - 1])

    usage = Counter()
    for _, frame in candidates.values():
        usage.update({(link.library, link.member) for sprite in frame.sprites if sprite.kind
                      for link in [workshop.links.resolve(sprite)] if link and link.cast.kind == 1})
    shared = {key for key, count in usage.items() if count >= max(3, len(candidates) // 2)}
    # Shared navigation, installation and printing controls in this CD profile.
    excluded_channels = {1, 7, 8, 30, 60, 99, 107, 108, 109, 110, 111, 112,
                         115, 116, 117, 118, 119, 120}
    selections = {}
    texts = []
    for source_id, (entry, frame) in candidates.items():
        body = []
        pictures = []
        for sprite in frame.sprites:
            if not sprite.kind or sprite.channel in excluded_channels:
                continue
            link = workshop.links.resolve(sprite)
            if link is None:
                continue
            text = workshop.text(frame, sprite.channel)
            if text and len(text['text']['cp1252_view'].strip()) >= 80:
                body.append(text)
            if link.cast.kind == 1 and (link.library, link.member) not in shared:
                pictures.append(sprite)
        if body:
            value = '\n\n'.join(t['text']['cp1252_view'] for t in body)
            conflicts = description_conflicts(entry['normalized']['title'], value, known_titles)
            if conflicts:
                outcomes.append({'entry': source_id, 'issue': 'description_mentions_other_entry',
                                 'titles': conflicts, 'frame': frame.number})
            texts.append({'entry': source_id, 'label': entry['raw']['Label'],
                          'frame': frame.number, 'parts': body,
                          'publication_eligible': not conflicts,
                          'value': '\n\n'.join(t['text']['cp1252_view'] for t in body)})
        image_frame = frame
        if not pictures and frame.number < len(workshop.frames):
            next_frame = workshop.frames[frame.number]
            next_titles = [t['text']['cp1252_view'] for sprite in next_frame.sprites if sprite.kind
                           for t in [workshop.text(next_frame, sprite.channel)] if t]
            same_title = any(normalized_title(v) == normalized_title(entry['normalized']['title'])
                             for v in next_titles)
            for sprite in next_frame.sprites if same_title else []:
                link = workshop.links.resolve(sprite) if sprite.kind else None
                if not link or link.cast.kind != 1 or sprite.channel in excluded_channels:
                    continue
                if (link.library, link.member) in shared:
                    continue
                try:
                    layout = bitmap_layout(link.cast.data)
                except ValueError:
                    continue
                if layout['width'] >= 120 and layout['height'] >= 80:
                    pictures.append(sprite)
            if len(pictures) == 1:
                image_frame = next_frame
        if len(pictures) == 1:
            selections[source_id] = {'navigation': {'frame': image_frame.number, 'channel': pictures[0].channel}}
        else:
            outcomes.append({'entry': source_id, 'issue': 'introduction_image_not_unique',
                             'channels': [s.channel for s in pictures]})
    output = Path(output)
    output.mkdir(parents=True)
    report = {'schema': 'bootdisk-workshop-introductions-1', 'manifest': reference,
              'sources': context['sources'], 'texts': texts, 'outcomes': outcomes,
              'rule': 'DTX Label, unique exact heading, or unique title marker with matching next-frame heading and body; conflicts withheld'}
    (output / 'introductions.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    images = extract(manifest_path, context, output / 'images', selections=selections,
                     selection_rule='unique non-shared program bitmap on DTX-linked introduction frame')
    for asset in images['assets']:
        selected = selections[asset['entry_source_id']]['navigation']['frame']
        if selected != candidates[asset['entry_source_id']][1].number:
            asset['kind'] = 'screenshot'
            asset['selection']['rule'] = 'unique program bitmap on first lesson frame after DTX-linked introduction'
    (output / 'images/images.json').write_text(json.dumps(images, ensure_ascii=False, indent=2) + '\n')
    print(f"{len(texts)} introductions, {len(images['assets'])} images, {len(outcomes)} unresolved selections")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    inspect(args.source, args.manifest, args.output)


if __name__ == '__main__':
    main()
