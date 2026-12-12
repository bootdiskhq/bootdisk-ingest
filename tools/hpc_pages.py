from pathlib import Path as P
import re, json, html, posixpath, hashlib, sys
from urllib.parse import unquote

from bootdisk_ingest.adapters.hjemmepc.html_menu import parse_page
from bootdisk_ingest.adapters.hjemmepc.sections import sections


def clean(t):
    return " ".join(html.unescape(re.sub("<[^>]*>", " ", t)).split())


def text(f):
    b = f.read_bytes()
    try:
        return b.decode("utf8")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def js(p):
    return json.loads(P(p).read_text())


def digest(b):
    return hashlib.sha256(b).hexdigest()


def rel(f):
    return str(f.relative_to(root))


def resolve(f, h):
    h = unquote(html.unescape(h)).replace("\\", "/").strip()
    if not h or re.match(r"(?i)https?:|//|#|mailto:", h):
        return ""
    x = posixpath.normpath(posixpath.join(posixpath.dirname(f), h)).lstrip("/")
    return files.get(x.casefold()) or files.get(h.lstrip("/").casefold()) or x


def add(
    title,
    desc,
    src,
    kind="application",
    pics=(),
    refs=(),
    group="",
    note="",
    evidence="menu",
):
    title = clean(title)
    desc = clean(desc)
    if not title or len(title) >= 150:
        raise ValueError("Invalid title")
    if any(
        x["title"].casefold() == title.casefold()
        and x["src"] == src
        and any(r["source_href"] in refs for r in x["refs"])
        for x in rows
    ):
        print("REPEAT", i, title)
        return
    pp = []
    for p in pics:
        if (
            p
            and not P(p).is_absolute()
            and ".." not in P(p).parts
            and (root / p).is_file()
            and (root / p).read_bytes().startswith((b"GIF8", b"\xff\xd8", b"\x89PNG"))
        ):
            pp.append(p)
    rf = [
        dict(
            source_path=files.get(x.casefold()),
            source_href=x,
            exists_in_iso=x.casefold() in files,
            label="",
        )
        for x in dict.fromkeys(refs)
        if x and ".." not in x
    ]
    rows.append(
        dict(
            title=title,
            desc=desc,
            src=src,
            kind=kind,
            pics=pp,
            refs=rf,
            group=group,
            note=note,
            evidence=evidence,
        )
    )


def tables():
    for f in sorted(root.rglob("*htm*")):
        if not f.is_file():
            continue
        s = text(f)
        if "ThRows" not in s or f.name in [
            "dvdname.html",
            "index01_01.htm",
            "Project201_01.html",
            "vista01_0101_01.htm",
            "vista01_01.htm",
        ]:
            continue
        header = []
        for row in re.findall(r"(?is)<tr\b[^>]*>(.*?)</tr>", s):
            cells = re.findall(r"(?is)<td\b[^>]*>(.*?)</td>", row)
            c = list(map(clean, cells))
            if len(c) < 3:
                continue
            if "ThRows" in row:
                header = c
                continue
            if not c[0] or "Beskrivelse" not in header:
                continue
            title = c[0]
            desc = c[header.index("Beskrivelse")]
            group = (
                c[header.index("Kategori")] if "Kategori" in header else f.parent.name
            )
            refs = [
                resolve(rel(f), x)
                for x in re.findall(r'(?i)href="([^"]+)"', cells[0])
                if "." in x and not x.startswith(("http", "#"))
            ]
            add(
                title,
                desc,
                rel(f),
                "game" if "spill" in group.lower() else "application",
                refs=refs,
                group=group,
            )


def newer():
    tables()
    if i == 3:
        for f in sorted(root.rglob("*.html")):
            if f.parent.name in ["Blandet", "VistaProgrammer", "Full"]:
                continue
            s = text(f)
            parts = re.split(
                '(?is)<(?:span class="headline"|strong)>(.*?)</(?:span|strong)>', s
            )
            for title, block in zip(parts[1::2], parts[2::2]):
                desc = clean(block).split("Web:")[0].split("Trykk for")[0].strip()
                pics = [
                    resolve(rel(f), x)
                    for x in re.findall('(?i)src="([^"]+)"', block)
                    if "arrow" not in x.lower() and "/images/" not in x.lower()
                ]
                refs = [
                    resolve(rel(f), x)
                    for x in re.findall('(?i)href="([^"]+)"', block)
                    if not x.startswith(("http", "#")) and "." in x
                ]
                add(
                    title,
                    desc,
                    rel(f),
                    (
                        "game"
                        if f.parent.name == "Spill" or "WormuX" in title
                        else "application"
                    ),
                    pics[:1],
                    refs,
                    group=f.parent.name,
                )
    if i == 1:
        f = root / "Nyttig/nytte.html"
        s = text(f)
        for m in re.finditer(r'(?is)<a [^>]*href="#([^"]+)"[^>]*>([^<]+)', s):
            block = re.split('(?i)<a [^>]*(?:id|name)="' + re.escape(m[1]) + '"', s)
            if len(block) < 2:
                continue
            b = re.split('(?i)<a [^>]*(?:id|name)="', block[-1])[0]
            desc = clean(b.split(">", 1)[1])
            title = clean(m[2])
            desc = re.split("(?i)last ned|hjemmeside|www\\.", desc)[0]
            if desc.startswith(title):
                desc = desc[len(title) :].strip()
            if title:
                add(
                    title,
                    desc,
                    rel(f),
                    refs=[
                        resolve(rel(f), x)
                        for x in re.findall('(?i)href="([^"]+\\.(?:exe|zip))"', b)
                        if not x.startswith("http")
                    ],
                    group="Nyttig",
                )


def early():
    for f in sorted((root / "html").glob("*.html")):
        s = text(f)
        path = rel(f)
        if len(s) < 1000:
            continue
        if "filarkivet" in path:
            for g in sections(f.read_bytes(), "html/filarkivet.html", lambda p: None):
                add(
                    g["title"],
                    g["text"],
                    path,
                    "reference",
                    g["pictures"],
                    [resolve(path, x["href"]) for x in g["links"]],
                    group="Filarkivet",
                )
        elif "spill" in path or (i == 19 and "manedens" in path):
            names = {
                8: "Hype The Time Quest|Cutthroats|Rally Championship|Revenant|System Shock 2|Laura",
                15: "Delta Force 2|Unreal Tournament|Sinistar: Unleashed|Rayman 2|Re-Volt|GameSpy|Direct-X 7.0",
                19: (
                    "Alpha Centuri|Jane’s Fleet Command|Deluxe Ski Jump|Gangsters: Organized Crime|Tanktics"
                    if "spill" in path
                    else "Paint Shop Pro 5"
                ),
            }[i].split("|")
            parts = re.split("(?i)<img[^>]*height=38 [^>]*>", s)[1:]
            if len(parts) != len(names):
                raise ValueError("Graphic count changed")
            for j, (title, block) in enumerate(zip(names, parts)):
                desc = clean(block)
                if i == 19:
                    desc = (
                        [
                            "Husker du Civilization? Her er demoen på oppfølgeren. Dette er spillet for deg som ønsker å bygge opp en ny verden, på en annen planet enn jorden.",
                            "Hvis du vil ha kontrollen over verdens mektigste arsenal under din kommando er dette spillet for deg. Dette strategi simulasion-spillet er meget bra og gir deg herredømme over alt fra raske fregatter til atomubåter og hangarskip. Lykke til!",
                            "Dette er et lite spill hvor du kan hoppe på ski i forskjellige hoppbakker rundt om i verden.",
                            "I dette spillet skal du bygge opp din egen mafia, med alle følger det har. Du begynner i det små, i en urørt by, og det er din oppgave å sørge for at din gjeng overtar kontrollen over underverdenen i byen.",
                            "Som du sikkert skjønner er det mye tanks i dette spillet. Du som spiller skal bygge dine egne tanks, og beskytte hjemme-basen din mot de onde sorte tanksene. Ved spillets start setter du sammen forskjellige tanksdeler til den type tank du ønsker.",
                        ][j]
                        if "spill" in path
                        else "Har du lett etter et billedbehandlingsprogram som ikke er for dyrt er kanskje dette programmet fra JASC noe å satse på. Programmet lar deg jobbe i lag, og har også støtte for plug-ins (filter)."
                    )
                add(
                    title,
                    desc,
                    path,
                    (
                        "game"
                        if "spill" in path and title not in ["GameSpy", "Direct-X 7.0"]
                        else "application"
                    ),
                    re.findall(r'(?i)src="../(assets/images/[^/"]+)"', block),
                    [
                        resolve(path, x)
                        for x in re.findall(r'(?i)href="([^"]+\.(?:exe|zip))"', block)
                    ],
                )
        elif any(
            t in path for t in ["midi-skolen", "nytteprogrammer", "manedens_program"]
        ):
            if i == 8 and "manedens" in path:
                add(
                    "BodyWorks",
                    clean(s).split("Månedens Program")[-1],
                    path,
                    pics=["assets/images/bodyworks_kopi.jpg"],
                    note="Omtalen på CD 1 viser til CD 2. Programfilen er ikke bekreftet på denne platen.",
                )
                continue
            parts = re.split("(?is)<b>(.*?)</b>", s)
            for title, b in zip(parts[1::2], parts[2::2]):
                title = clean(title).rstrip(":")
                if not title:
                    continue
                refs = [
                    resolve(path, x)
                    for x in re.findall(r'(?i)href="([^"]+\.(?:exe|zip))"', b)
                ]
                if "Musicator" in title:
                    refs = ["musikk/musicator_dspf_demo.exe"]
                    if i != 19:
                        b = clean(s).split("3.0:", 1)[1]
                add(
                    title,
                    re.sub(r"(?i)\s*Installer?\s*$", "", clean(b)),
                    path,
                    pics=(
                        ["assets/images/ilm4scr.jpg"]
                        if title.startswith("Illuminatus")
                        else []
                    ),
                    refs=refs,
                )
    add(
        "Clipart " + {8: "7", 15: "6", 19: "4"}[i],
        "",
        "index.html" if i == 19 else "body_index.html",
        "image_collection",
        refs=[x for x in files.values() if re.match("(?i)clipart./setup.exe$", x)],
    )
