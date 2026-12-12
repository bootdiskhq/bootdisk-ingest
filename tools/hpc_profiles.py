import hpc_pages as c
from hpc_pages import js, P, clean, re, text
import zlib
from hpc_supplement import enrich


def read_blocks(path):
    b = path.read_bytes()
    a = []
    for m in re.finditer(rb"([0-9A-F]{2,5}),", b):
        n = int(m[1], 16)
        v = b[m.end() : m.end() + n]
        if (
            30 < n < 25000
            and len(v) == n
            and b"\r" in v
            and not re.search(rb"[\x00-\x08\x0e-\x1f]", v)
        ):
            a.append(v.decode("cp1252", "replace").strip())
    return a


def pack(title, prefix, desc="", kind="application", pics=(), src=None):
    refs = [
        x
        for x in c.files.values()
        if x.casefold().startswith(prefix.casefold())
        and re.search(r"(?i)\.(exe|zip|msi|iso|gz|bz2|jpg|avi|mpg|mov|wmv|pdf)$", x)
        and not re.search("(?i)_isdel|register.exe|/thumbs", x)
    ]
    if not refs:
        raise ValueError(prefix)
    refs = sorted(refs, key=lambda x: (x.count("/"), len(x)))
    c.add(
        title,
        desc,
        src or refs[0],
        kind,
        pics,
        group=prefix.split("/")[0],
        evidence="menu" if src else "inventory",
    )


def newer():
    if i == 0:
        for name in sorted(
            set(
                x.split("/")[2] if "Ashampoo Packagaes" in x else x.split("/")[1]
                for x in c.files.values()
                if x.startswith("Full/") and x.count("/") >= 2
            )
        ):
            prefix = (
                "Full/"
                + ("Ashampoo Packagaes/" if name.startswith("Ashampoo") else "")
                + name
                + "/"
            )
            title = {
                "Abylon": "Abylon Shredder",
                "East-Tec": "East-Tec Eraser Lite",
                "Floorplan": "FloorPlan 3D versjon 9",
                "Repligator": "Repligator 7",
                "GetWebPics": "GetWebPics 1.3",
                "Tracks Eraser": "Tracks Eraser 4",
            }.get(name, name)
            pack(title, prefix)
        pack("Avid Liquid 7 Trial", "Other/Avid Liquid")
        pack("Open Clip Art Library", "OpenClipArtLibrary/", kind="image_collection")
    if i == 1:
        for title, prefix in zip(
            [
                "El Matador",
                "Caesar IV",
                "Freespire",
                "Blender",
                "Filelight",
                "K3B",
                "SBackup",
                "Bloboats",
                "Ubuntu 6.06",
                "OpenOffice 2.0.3 for Linux",
                "OpenOffice 2.0.3 for Windows",
                "Installere ordlister",
            ],
            [
                "Games/el",
                "Games/caesar",
                "Linux/Free",
                "Linux/Graf",
                "Linux/Nytte/File",
                "Linux/Nytte/K3",
                "Linux/Nytte/SBack",
                "Linux/Spill",
                "Linux/Ubuntu",
                "Linux/OpenOffice",
                "Other/OpenOffice",
                "Other/veiledning",
            ],
        ):
            pack(
                title,
                prefix,
                kind=(
                    "game"
                    if title in ["El Matador", "Caesar IV", "Bloboats"]
                    else "course" if title.startswith("Installere") else "application"
                ),
            )
    if i in [2, 3]:
        names = sorted(
            set(
                x.split("/")[1]
                for x in c.files.values()
                if x.startswith("Full/")
                and x.count("/") >= 2
                and re.search(r"(?i)\.(exe|zip)$", x)
            )
        )
        images = {
            2: [
                "AVWebcamMain",
                "AceSpyemails",
                "AceBIT PasswordDepot",
                "BBFlashRecord",
                "backup4all_lite",
                "",
                "Genius",
                "LinkScannerConsol",
                "Movieclone",
                "TracksEraser",
                "WashAndGo - Boxshot - VeryLarge",
                "",
            ],
            3: [
                "AbleGraphicManager",
                "AblePhoto",
                "",
                "Antechnius",
                "AshampooBurning_maininterface",
                "AshampooOfficeBoxShot",
                "",
                "",
                "",
                "",
                "",
                "",
                "Smart3.3",
                "",
                "",
                "",
                "WinTask1",
                "",
            ],
        }[i]

        for name, img in zip(names, images):
            title = re.sub(
                r"(?<=[a-z])(?=[A-Z])|(?<=[a-zA-Z])(?=[0-9]+[.0-9]*$)", " ", name
            )
            pics = [
                x
                for x in c.files.values()
                if img
                and x.endswith("/" + img + ".jpg")
                and x.count("/") == 2
                and x.startswith("Full/")
            ]
            pack(title, "Full/" + name + "/", pics=pics)
        if i == 2:
            pack(
                "Cheetah DVD Burner", "Full/Cheetah", pics=["Full/BildeWeb/Cheeta.jpg"]
            )
            pack(
                "1-abc.net Right-Click Configurator 1.01",
                "Full/rightclick",
                pics=["Full/BildeWeb/RightClick.jpg"],
            )
            pack(
                "SEGA Rally",
                "Spill/PC_SEGA",
                kind="game",
                pics=["Spill/segarall_screen001.jpg"],
            )
            pack("Snøfrix", "snofrix/")
            pack("OpenOffice 2.3", "OpenOffice/")
        else:
            pack("Knoppix 5.1.1", "Knoppix")
            pack("Ubuntu 6.06.1", "Ubuntu")


def old():
    configs = {
        11: [
            (
                1276350,
                "Inoculate IT|Smartboard 2000|Smart & Sticky|FileWrangler 2.8|PhotoObjects",
            )
        ],
        10: [
            (
                1550675,
                "EditStudio 1.5|BeOS|3D Text Factory|PhotoVista|PhotoImpact|WinAce 2.02|Acrobat Reader 5.0",
            ),
            (1785882, "Clipart fra Hemera"),
        ],
        12: [
            (1332838, "Magix Musicmaker"),
            (
                1333396,
                "The Cleaner|NetLoad|URL Manager 2000|Offline Explorer|Cool Desk 99|CYBERsitter 2000",
            ),
            (
                1335131,
                "Allegiance|Invictus: In the Shadows of Olympus|Beetle Crazy Cup",
            ),
        ],
        17: [
            (1487419, "Windows Media Player 7.0"),
            (1537228, "GoZilla Free|Ulead Video Studio 4.0|mIRC 5.71"),
            (1538654, "Deus Ex|Vampire: The Masquerade|Messiah|Super Mario|Snood"),
            (1773668, "Clipart fra Hemera"),
        ],
    }
    for stream, names in configs[i]:
        b = (
            zlib.decompressobj()
            .decompress((c.root / "start.exe").read_bytes()[stream:], 1000000)
            .decode("cp1252", "replace")
        )
        names = names.split("|")
        pos = [b.index(x + ": Fullversjon" if i == 11 else x) for x in names] + [len(b)]
        if pos != sorted(pos):
            raise ValueError("Invalid order")
        for j, title in enumerate(names):
            desc = (
                b[pos[j] : pos[j + 1]]
                .strip("\r\0 ")
                .partition("\r")[2]
                .replace("Installer programmet", "")
                .strip()
            )
            desc = re.sub(r"^https?://[^\r]+\r", "", desc)
            kind = (
                "game"
                if stream in (1335131, 1538654)
                else (
                    "image_collection"
                    if title.startswith(("Clipart", "PhotoObjects"))
                    else "application"
                )
            )
            c.add(title, desc, "start.exe", kind)
    if i == 10:
        for a, b in [
            ("FruityLoops", "fruityloops"),
            ("ReBirth", "rebirthdemo"),
            ("InoculateIT", "inoculateit"),
            ("OpenFX", "openfx10"),
            ("DirectX 8.0a", "DirectX8a"),
        ]:
            pack(a, b)


def director():
    configs = {
        4: (
            range(2, 7),
            "Xara 2.1|Vue d’Esprit 4|NeoTrace 3.25 Express|Coeli Stella2000|EditStudio 2.1|Sonic DVDit LE 2.3|Adobe PhotoShop 6.0|Kohan: Immortal Sovereigns|Deer Hunter 5|StarWars: Galactic Battlegrounds|WinAmp 2.77 - mp3-spiller|DirectX 8.0a - grafikkbibliotek",
        ),
        6: (
            [1, 2, 3],
            "Acid XPress|SoundForum|Ad-aware|AceHTML 4|TopStyler 2.1|Paint Shop Pro 7.02|MechCommander 2|Project Eden|Steel Soldiers|Gangsters 2",
        ),
        5: (
            range(4, 10),
            "Pop-Up Stopper|Jaws PDF|ImageDupeless|Active Media Eclipse v.3|Tweaking Toolbox|Hide Folders|Anti Trojan|WebEncrypt|Biromsoft Webalbum|PingIt|PowerQuest DriveImage|Project Planner|Sound-Effects-Library|James Bond 007 NightFire|Emperor: The rise of a Kingdom|Trains & Trucks Tycoon|DirectX 8.1 - Grafikkbiliotek|AcrobatReader 5 - PDF-Leser|Internett  - Spar opptill 2000 kr.",
        ),
        13: (
            [3, 4, 5, 7],
            "Any 2 icon|3DNA|Banner Factory 4.0|Blaze media|Easy Office|Macromedia Contribute|Muvee Autoproducer|Ping Monitor 4.0|Streamripper for Winamp v1.54|The Logo Creator Version 2.5|ThumbsPlus 3|TMPGEnc|Ulead DVD PictureShow|VaryView 1.2|Viralock|WinGuides Tweak Manager|Wisco Survey Power 3|RestoreIt|X-Setup 6.3|Steganos Security Suite 5|VCDEasy 1.1|REALVIZ Stitcher 3.1|Kaspersky Anti-virus|Kaspersky Anti-Hacker|Tele2Internet - kr. 49 pr måned",
        ),
        18: (
            [3, 4, 6, 7],
            "Professor Franklins Instant Photo Artists|Anonymizer|Color wheel expert|GL Exess|Image explorer Pro|LiquidOffice designer|Namo web editor|PestPatrol|PicoZip Recovery Tool|StartUp ControlPanel|Fresh Diagnose|MagicMorph|DivX Manager Extrememoviemanager|Anno 1503|Highlands Warriors|Sammy Suricate og Ploing2|DirectX 8.1 - Grafikkbiliotek|Ad-aware - fjerner spyware|Internett  - Spar opptill 2000 kr.",
        ),
    }
    ids, titles = configs[i]
    blocks = read_blocks(c.root / "hpc.exe")
    titles = titles.split("|")
    for k in ids:
        lines = [x.strip() for x in blocks[k].split("\r") if x.strip()]
        for j, title in enumerate(lines):
            if title not in titles or title.startswith(("Internett ", "Tele2")):
                continue
            end = next(
                (q for q in range(j + 1, len(lines)) if lines[q] in titles), len(lines)
            )
            desc = " ".join(lines[j + 1 : end])
            if re.search(
                "(?i)lisensnøkkel|registreringskode|passord:|(?-i:[A-Z0-9]{5}-[A-Z0-9]{5})",
                desc,
            ):
                desc = ""
            kind = (
                "game"
                if title.startswith(
                    (
                        "Kohan",
                        "Deer",
                        "StarWars",
                        "Mech",
                        "Project Eden",
                        "Steel",
                        "Gangsters",
                        "James Bond",
                        "Emperor",
                        "Trains",
                        "Anno",
                        "Highlands",
                        "Sammy",
                    )
                )
                else "application"
            )
            c.add(title, desc, "hpc.exe", kind)
    if any(
        t not in {x["title"] for x in c.rows}
        and not t.startswith(("Internett ", "Tele2"))
        for t in titles
    ):
        raise ValueError("Missing heading")
    extra = {
        4: "Xara 4. Demo|Acrobat Reader 5.0",
        6: "PowerArchiver 2001|DirectX 8.0a|MusicMatch 6.1|Mozilla 0.92|ViOS|Opera 5.12|Copernic 2000 Basic|WinAmp 2.76|Acrobat Reader 5.0|Windows Media Player 7.1",
        5: "PowerDirector 1.1|PowerDirector 2.5|Icon Forge 4.92|Icon Forge 6.22|Hide Folders XP",
        13: "Flash Renamer 4.5|Flash Renamer 3.1|IrfanView|DirectX 9.0|Virtual Drive|Xara3D 3|Xara3D 5|Dataline",
        18: "ImageZoom 1.2|ImageZoom 2.0|Hi-Desktop",
    }[i]
    prefixes = {
        4: "Xara/XARA3D4|acrobat",
        6: "PowerArch|DirectX|musicM|nettlesere/mozilla|nettlesere/ViOS|nettlesere/ow|nettlesere/copernic|WinAmp|acrobat|WinMedia/MP71",
        5: "Powerdirector1|PowerDirector25|icon forge|iconforge|HideFoldersXP",
        13: "FlashRenamer/FlashRen45|FlashRenamer/FlashRen31|IrfanView|DirectX|VirtualDrive|Xara3D3|Xara3D5|dataline",
        18: "ImageZoom/IZ_|ImageZoom/install|Hi-Desktop",
    }[i]
    for title, prefix in zip(extra.split("|"), prefixes.split("|")):
        pack(title, prefix)


def extract(profile, root, files):
    global i
    i = c.i = profile
    c.root = root
    c.files = {x.casefold(): x for x in files}
    c.rows = []
    if i in [8, 15, 19]:
        c.early()
    elif i < 4:
        c.newer()
        newer()
    elif i in [10, 11, 12, 17]:
        old()
    elif i == 14:
        c.add(
            "Anarchy Online",
            "",
            "AO_Beginners_Guide.txt",
            "game",
            refs=["AOLauncher.exe"],
        )
    else:
        director()
    if i == 1:
        for j, names in [
            (3, ["El Matador", "Caesar IV"]),
            (5, ["Freespire", "Blender", "Filelight", "K3B", "SBackup", "Ubuntu"]),
        ]:
            t = read_blocks(c.root / "hpc2.exe")[j].split("\r")
            inds = [
                next(k for k, x in enumerate(t) if x.startswith(name)) for name in names
            ] + [len(t)]
            for k, name in enumerate(names):
                e = next(x for x in c.rows if x["title"].startswith(name))
                e.update(
                    desc=clean(" ".join(t[inds[k] + 1 : inds[k + 1]])),
                    src="hpc2.exe",
                    evidence="menu",
                )
    if i == 2:
        e = next(x for x in c.rows if x["title"] == "Snøfrix")
        e.update(
            desc=clean(
                text(c.root / "snofrix/info.html")
                .split("<p>Snøfrix")[1]
                .split("</p>")[0]
            ),
            src="snofrix/info.html",
            evidence="menu",
        )
        e["desc"] = "Snøfrix " + e["desc"]
    if i == 3:
        for e in c.rows:
            for prefix, name in [
                ("PCBooster", "pc_booster_maininterface"),
                ("Paragon Drive", "paragon_drive_copy_main_interface"),
                ("Radiotracker", "radiotracker"),
            ]:
                if e["title"].startswith(prefix):
                    e["pics"] = ["Full/BilderHPC0607/" + name + ".jpg"]
            e["title"] = {
                "Radiotracker3Standardedition": "Radiotracker 3 Standard Edition",
                "Visual IPTracev 1": "Visual IP Trace v1",
                "Win Tasks5.0Professional": "WinTasks 5.0 Professional",
                "e Mail Tracker Prov 6": "eMailTrackerPro v6",
            }.get(e["title"], e["title"])
    if i == 13:
        for e in c.rows:
            if e["title"] == "REALVIZ Stitcher 3.1":
                e["note"] = (
                    "Omtalen sier 3.1. Mappen på platen heter REALVIZ Stitcher 3.5. Versjonen er ikke avklart."
                )
    if i in [0, 2]:
        for group, kind, title in (
            [("Samples", "reference", "Samples")]
            if i == 0
            else [
                ("Clipart", "image_collection", "Clipart"),
                ("Lyder og effekter", "reference", "Lyder og effekter"),
                (
                    "Full/Atomic Learning",
                    "course",
                    "Atomic Learning – vedlikehold og sikkerhet",
                ),
            ]
        ):
            if any(x.startswith(group + "/") for x in files):
                c.add(title, "", group + "/", kind, group=group, evidence="inventory")
    enrich(i, root, c.rows)
    return c.rows
