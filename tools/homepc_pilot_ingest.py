#!/usr/bin/env python3
"""Build an isolated HjemmePC HTML-menu ingest pilot and review page.

Reads ISO files with bsdtar (never extracts or modifies them), stores source
page hashes and unresolved aggregate menu sections, and emits review artifacts.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import subprocess
from pathlib import Path

from bootdisk_ingest.adapters.hjemmepc.html_menu import is_download, parse_page, resolve_local_link

EXCLUDED_HTML = {
    "abonnere_.html", "abonnere__.html", "triangle_computing.html",
    "index.html",
    "spill.html", "nytteprogrammer.html", "filarkivet.html",
    "m_nedens_program.html", "manedens_program.html", "midi-skolen.html",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def archive_list(iso: Path) -> list[str]:
    output = subprocess.check_output(["/usr/bin/bsdtar", "-tf", str(iso)], text=True)
    return sorted(path for path in output.splitlines() if path and not path.endswith("/"))


def read_member(iso: Path, path: str) -> bytes:
    return subprocess.check_output(["/usr/bin/bsdtar", "-xOf", str(iso), path], stderr=subprocess.DEVNULL)


def process_medium(iso: Path, medium_id: str, medium_label: str, profile: str) -> dict:
    paths = archive_list(iso)
    html_paths = {path for path in paths if path.lower().endswith((".html", ".htm"))}
    folded = {path.casefold(): path for path in paths}
    raw_pages = {path: read_member(iso, path) for path in sorted(html_paths)}
    pages = {path: parse_page(raw, path) for path, raw in raw_pages.items()}

    def illustrations(path):
        matches = re.findall(r'<img[^>]*src="(\.\./assets/images/[^/"]+\.(?:jpg|gif))"',
                             raw_pages[path].decode("cp1252", errors="replace"), re.I)
        result = []
        for src in matches:
            target = resolve_local_link(path, src)
            actual = folded.get((target or "").casefold())
            if actual and "meny" not in src.lower():
                result.append(actual)
        return result

    candidates: list[dict] = []
    unresolved_page_names = []
    if profile == "detail-pages":
        root_path = next((path for path in html_paths if path.casefold() == "index.html"), None)
        sections = []
        if root_path:
            for link in pages[root_path]["links"]:
                target = resolve_local_link(root_path, link["href"])
                actual = next((item for item in html_paths if item.casefold() == (target or "").casefold()), None)
                if actual and actual.casefold() in {"html/spill.html", "html/nytteprogrammer.html", "html/m_nedens_program.html", "html/filarkivet.html"}:
                    sections.append(actual)
        for section_path in sections:
            section = pages[section_path]
            for link in section["links"]:
                target = resolve_local_link(section_path, link["href"])
                if target and target.casefold() in {item.casefold() for item in html_paths}:
                    actual = next((item for item in html_paths if item.casefold() == target.casefold()), None)
                    if actual and actual.rsplit("/", 1)[-1].casefold() not in EXCLUDED_HTML:
                        candidates.append({"page_path": actual, "parent": section_path, "section": None,
                                           "source_post_kind": "detail_page"})
            if section_path.casefold() == "html/nytteprogrammer.html":
                candidates.extend({"page_path": section_path, "parent": section_path, "section": item,
                                   "source_post_kind": "menu_item"}
                                  for item in section["bold_records"]
                                  if any(is_download(link["href"]) for link in item["links"]))
            elif section_path.casefold() in {"html/m_nedens_program.html", "html/filarkivet.html"}:
                unresolved_page_names.append(section_path)
        # Deduplicate detail pages, but retain multiple named records from one
        # menu section (for example seven app items on Nytteprogrammer).
        unique = {}
        for item in candidates:
            key = (item["page_path"] if item["source_post_kind"] == "detail_page"
                   else item["page_path"] + "#" + str(item["section"].get("title", "")))
            unique.setdefault(key, item)
        candidates = list(unique.values())
        unresolved_page_names = list(dict.fromkeys(unresolved_page_names))
    else:
        # These sections expose bold labels followed by source descriptions and
        # installer links. Each such group is a separate, evidenced candidate.
        for page_name in ["html/spill.html", "html/nytteprogrammer.html", "html/midi-skolen.html"]:
            source_path = next((path for path in html_paths if path.casefold() == page_name), None)
            if not source_path:
                continue
            page = pages[source_path]
            candidates.extend({"page_path": source_path, "parent": source_path, "section": item,
                               "source_post_kind": "menu_item"}
                              for item in page["bold_records"]
                              if any(is_download(link["href"]) for link in item["links"]))
        unresolved_page_names = ["html/spill.html", "html/nytteprogrammer.html", "html/manedens_program.html", "html/filarkivet.html"]

    from bootdisk_ingest.adapters.hjemmepc.sections import sections as extract_sections
    def graphic(path):
        actual = folded.get(path.casefold())
        return read_member(iso, actual) if actual else None

    for name in unresolved_page_names:
        path = folded.get(name.casefold())
        if not path:
            continue
        raw = raw_pages[path]
        groups = list(extract_sections(raw, path, graphic))
        if name.casefold().endswith("/m_nedens_program.html"):
            groups.extend(dict(item, kind="monthly_item", pictures=[
                resolve_local_link(path, src) for src in re.findall(
                    r'<img[^>]*src="(\.\./assets/images/[^/"]+\.jpg)"',raw.decode("cp1252"),re.I)
                if "meny" not in src.lower()]) for item in pages[path]["bold_records"]
                if any(is_download(link["href"]) for link in item["links"]))
        for group in groups:
            candidates.append(dict(page_path=path, parent=path, section=group, source_post_kind=group["kind"]))

    for path in sorted(html_paths):
        items = [item for item in candidates if item["page_path"] == path and
                 item["source_post_kind"] in {"menu_item", "detail_page"}]
        if not items:
            continue
        images = illustrations(path)
        if len(items) == len(images) and (len(items) == 1 or
                (profile == "detail-pages" and path.casefold() == "html/nytteprogrammer.html")):
            for item, picture in zip(items, images):
                item["pictures"] = [picture]
                item["image_basis"] = "single_page" if len(items) == 1 else "menu_order"

    entries = []
    for index, candidate in enumerate(candidates, start=1):
        page_path = candidate["page_path"]
        parent = candidate["parent"]
        page = pages[page_path]
        section = candidate["section"]
        title = (section["title"] if section else page["title"]) or page_path.rsplit("/", 1)[-1]
        description = section["text"] if section else page["text"]
        if section and description.endswith("Installer"):
            description = description[:-len("Installer")].rstrip()
        if section and re.match(r"^Shareware +",title) and re.search(
                rb"Shareware</font>\s*<p>",raw_pages[page_path],re.I):
            title = title.split(" ",1)[1]
        if not section and description.casefold().startswith(title.casefold()):
            description = description[len(title):].lstrip(" :–—-|")
        footer = "Hjemme-PC CDen gis ut av Hjemmet Mortensen"
        if footer in description:
            description = description.split(footer, 1)[0].rstrip()
        downloads = []
        download_seen = set()
        for link in (section["links"] if section else page["links"]):
            if not is_download(link["href"]):
                continue
            target = resolve_local_link(page_path, link["href"])
            actual = folded.get((target or "").casefold())
            if actual and actual.casefold() in download_seen:
                continue
            if actual:
                download_seen.add(actual.casefold())
            downloads.append({
                "source_href": link["href"],
                "source_path": actual,
                "exists_in_iso": actual is not None,
                "label": link["label"],
            })
        textual_paths = []
        for match in re.finditer(r"CD-ROM:([\\/].*?\.(?:exe|zip|cab))", description, re.IGNORECASE):
            raw_path = match.group(1).strip()
            normalized = raw_path.replace("\\ ", "/").replace("\\", "/").strip(" /").casefold()
            target_paths = [str(item["source_path"] or "").replace("\\", "/").strip(" /").casefold() for item in downloads]
            textual_paths.append({
                "raw": raw_path,
                "normalized": normalized,
                "matches_download_link": normalized in target_paths,
            })
        source_id = f"HPC-{medium_id.upper()}-{index:03d}"
        entries.append({
            "source_id": source_id,
            "source_post_kind": candidate["source_post_kind"],
            "title": title,
            "publication": "HjemmePC",
            "medium_id": medium_id,
            "medium": medium_label,
            "source_page": {"path": page_path, "sha256": page["sha256"], "size": page["size"]},
            "linked_from": parent,
            "source_section": pages[parent]["title"] if parent in pages and parent != "index.html" else page["title"],
            "graphics": (section or {}).get("graphics", []),
            "pictures": candidate.get("pictures", (section or {}).get("pictures", [])),
            "image_basis": candidate.get("image_basis", "menu_block" if (section or {}).get("pictures") else None),
            "source_heading": section["title"] if section else None,
            "description_observation": description,
            "download_references": downloads,
            "textual_file_path_observations": textual_paths,
            "file_reference_conflict": any(not item["matches_download_link"] for item in textual_paths),
            "curation_status": "pending_review",
        })

    consumed_paths = {
        ref["source_path"].casefold()
        for entry in entries for ref in entry["download_references"]
        if ref["source_path"]
    }
    unresolved = []
    for page_name in unresolved_page_names:
        actual_page = next((path for path in html_paths if path.casefold() == page_name.casefold()), None)
        if not actual_page:
            continue
        page = pages[actual_page]
        refs = []
        seen = set()
        for link in page["links"]:
            if not is_download(link["href"]):
                continue
            target = resolve_local_link(actual_page, link["href"])
            actual_target = folded.get((target or "").casefold())
            if not actual_target:
                if not any(e["source_page"]["path"] == actual_page and any(
                        r["source_href"] == link["href"] for r in e["download_references"]) for e in entries):
                    refs.append({"source_href": link["href"], "source_path": None})
                continue
            if actual_target.casefold() in seen or actual_target.casefold() in consumed_paths:
                continue
            seen.add(actual_target.casefold())
            refs.append({"source_href": link["href"], "source_path": actual_target})
        if refs:
            unresolved.append({
                "path": actual_page,
                "title": page["title"],
                "sha256": page["sha256"],
                "download_refs": refs,
                "reason": "Disse lenkene står i en samlet menyseksjon uten sikker postinndeling eller titteluttrekk.",
            })

    index_path = next((path for path in html_paths if path.casefold() == "index.html"), None)
    page_title = pages[index_path]["title"] if index_path else None
    return {
        "medium_id": medium_id,
        "medium": medium_label,
        "publication": "HjemmePC",
        "iso_path": str(iso),
        "iso_sha256": sha256_file(iso),
        "iso_file_count": len(paths),
        "html_file_count": len(html_paths),
        "menu_title_observation": page_title,
        "entries": entries,
        "unresolved_menu_sections": unresolved,
    }


def render_html(manifest: dict) -> str:
    out = ["<!doctype html><html lang=nb><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>",
           "<title>HjemmePC – innlesingspilot</title>",
           "<style>body{font:16px/1.5 system-ui,sans-serif;max-width:1050px;margin:2rem auto;padding:0 1rem;color:#17212b}h1,h2{color:#8b1118}article{border:1px solid #bac3cb;padding:1rem;margin:1rem 0;border-radius:6px}.meta{color:#526170}.pill{display:inline-block;background:#f4e7c8;padding:.15rem .5rem;border-radius:1rem}.warning{background:#fff1d8;padding:.6rem;border-left:4px solid #cb7610}code{overflow-wrap:anywhere}details{margin-top:.5rem}li{margin:.25rem 0}</style>",
           "<h1>HjemmePC – innlesingspilot</h1>",
           "<p>Lokale prøveobservasjoner fra originale CD-avtrykk. Poster står som <b>venter på gjennomgang</b>; dette er ikke publiserte katalogdata.</p>"]
    for medium in manifest["media"]:
        out.append(f"<h2>{html.escape(medium['medium'])}</h2>")
        out.append(f"<p class=meta>Publikasjon: HjemmePC · Tittel fra CD-meny: {html.escape(medium.get('menu_title_observation') or 'ikke funnet')} · {medium['iso_file_count']} filer · {medium['html_file_count']} HTML-filer</p>")
        for entry in medium["entries"]:
            path = entry["source_page"]["path"]
            slug = medium["medium_id"]
            link = f"cd-meny/homepc-{slug}/pages/{path}"
            desc = entry["description_observation"]
            out.append("<article>")
            out.append(f"<h3>{html.escape(entry['title'])} <span class=pill>venter på gjennomgang</span></h3>")
            out.append(f"<p class=meta>{html.escape(entry['source_id'])} · kilde: <code>{html.escape(path)}</code></p>")
            out.append(f"<p>{html.escape(desc[:1400]).replace(chr(10), '<br>')}{'…' if len(desc)>1400 else ''}</p>")
            if entry["file_reference_conflict"]:
                for observation in entry["textual_file_path_observations"]:
                    if not observation["matches_download_link"]:
                        found = ", ".join(ref["source_path"] or ref["source_href"] for ref in entry["download_references"])
                        out.append(f"<p class=warning>Ulik kildehenvisning: menyteksten oppgir <code>{html.escape(observation['raw'])}</code>, mens installerlenken peker til <code>{html.escape(found)}</code>. Begge kildedataene er bevart for gjennomgang.</p>")
            out.append(f"<details><summary>Kildebevis og filhenvisninger</summary><p>SHA-256: <code>{entry['source_page']['sha256']}</code></p><ul>")
            for ref in entry["download_references"]:
                exists = "funnet i CD-avtrykket" if ref["exists_in_iso"] else "ikke funnet i CD-avtrykket"
                out.append(f"<li><code>{html.escape(ref['source_href'])}</code> — {exists}</li>")
            out.append(f"</ul><a href='{html.escape(link, quote=True)}'>Åpne bevart menyvisning</a></details></article>")
        if medium["unresolved_menu_sections"]:
            out.append("<h3>Seksjoner som må deles opp før kataloginnlesing</h3><ul>")
            for section in medium["unresolved_menu_sections"]:
                downloads = len(section["download_refs"])
                out.append(f"<li>{html.escape(section['title'])}: {downloads} program-/filhenvisninger gjenstår å identifisere hver for seg.</li>")
            out.append("</ul>")
    out.append("<p class=meta>Opprinnelige ISO-filer ble bare lest. Denne pilotens JSON beholder SHA-256 for ISO og kilde-HTML.</p></html>")
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--february", type=Path, required=True)
    parser.add_argument("--august", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "bootdisk-hjemmepc-html-menu-pilot-0.2",
        "generator": "tools/homepc_pilot_ingest.py",
        "media": [
            process_medium(args.february, "februar-1999", "HjemmePC februar 1999", "detail-pages"),
            process_medium(args.august, "august-1999", "HjemmePC august 1999", "course-page"),
        ],
    }
    json_path = args.output_dir / "hjemmepc-ingest-pilot.json"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.output_dir / "pilot-preview.html").write_text(render_html(manifest), encoding="utf-8")
    print(json.dumps({"json": str(json_path), "preview": str(args.output_dir / 'pilot-preview.html'),
                      "media": [{"medium": item["medium"], "entries": len(item["entries"]),
                                 "unresolved_sections": len(item["unresolved_menu_sections"]),
                                 "iso_sha256": item["iso_sha256"]} for item in manifest["media"]]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
