"""HjemmePC 1999: group by visible heading, retain button and image evidence."""
import hashlib
import html
import re
from .html_menu import parse_page, resolve_local_link, is_download
from .transcriptions import TEXT


def sections(raw, path, read):
    source = raw.decode("cp1252", errors="replace")
    archive = path.lower().endswith("/filarkivet.html")
    headings = list(re.finditer(
        r'<font\b[^>]*\bsize="\+3"[^>]*>\s*([^<\s][^<]*)</font>' if archive else
        r'<img\b(?=[^>]*\bheight\s*=\s*"?38\b)[^>]*?src="([^"]*Rectangle_[^"]+)"[^>]*>',
        source, re.I))
    for i, heading in enumerate(headings):
        block = source[heading.end():headings[i+1].start() if i+1<len(headings) else None]
        if not archive:
            block = re.split(r'<b\b', block, 1, flags=re.I)[0]
        parsed = parse_page(block.encode("cp1252",errors="replace"), path)
        refs = [x for x in parsed["links"] if is_download(x["href"])]
        if not refs:
            continue
        evidence = []

        def graphic(src):
            target = resolve_local_link(path, src)
            data = read(target) if target else None
            if not data:
                return None
            digest = hashlib.sha256(data).hexdigest()
            evidence.append(dict(path=target, sha256=digest))
            return TEXT.get(digest)

        if archive:
            title = html.unescape(heading[1]).strip()
            description = parsed["text"].split("Hjemme-PC CDen")[0].strip()
            for href, src in re.findall(r'<a\s+href="([^"]+)"[^>]*>\s*<img[^>]+src="([^"]+)"',block,re.I):
                for ref in refs:
                    if ref["href"] == html.unescape(href):
                        ref["label"] = graphic(src) or ""
        else:
            title = graphic(heading[1])
            body = re.findall(r'<img\b(?=[^>]*height\s*=\s*"?[1-9]\d{2}\b)[^>]*src="([^"]*Rectangle_[^"]+)"',block,re.I)
            if not title or len(body)!=1 or len(refs)!=1:
                continue
            description = graphic(body[0])
            if not description:
                continue
        pictures = re.findall(r'<img[^>]*src="(\.\./assets/images/[^/"]+\.(?:jpg|gif))"',block,re.I)
        yield dict(title=title,text=description,links=refs,graphics=evidence,
                   pictures=[resolve_local_link(path,p) for p in pictures],
                   kind="archive_group" if archive else "graphic_item")
