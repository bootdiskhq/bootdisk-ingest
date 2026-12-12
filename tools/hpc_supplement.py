"""Reviewed paragraph ranges, zero based, only for fingerprinted issues."""

from hpc_pages import clean, text, re


def paragraphs(f):
    return [
        clean(x)
        for x in re.findall(
            r"(?is)<(?:p|h\d)\b[^>]*>(.*?)</(?:p|h\d)>",
            re.split("(?i)<body", text(f))[-1],
        )
        if clean(x)
    ]


def enrich(i, root, rows):
    def find(prefix):
        matches = [
            r
            for r in rows
            if r["title"].startswith(prefix)
            and (
                r["src"].startswith("Full/")
                or i not in [2, 3]
                or prefix in ["OpenOffice 2.3", "SEGA Rally"]
            )
        ]
        if len(matches) != 1:
            raise ValueError(prefix)
        return matches[0]

    def excerpt(prefix, source, lines):
        r = find(prefix)
        desc = clean(" ".join(lines))
        if not desc or re.search(
            r"(?i)regcode|regname|registreringskode|lisensnøkkel|passord:|[a-z0-9]{5}-[a-z0-9]{5}|@",
            desc,
        ):
            raise ValueError(prefix)
        r.update(desc=desc, description_path=source, evidence="menu")

    if i == 0:
        from hpc_profiles import read_blocks

        blocks = read_blocks(root / "hpc1.exe")
        for prefix, b, k in [
            ("Abylon", 2, 1),
            ("Alive WMA", 2, 25),
            ("Ashampoo Audio", 2, 34),
            ("Ashampoo Photo", 4, 11),
            ("Ashampoo Power", 4, 24),
            ("Ashampoo Privacy", 7, 23),
            ("Ashampoo UnInstaller", 7, 34),
            ("Ashampoo WinOptimizer", 9, 21),
            ("Dekart", 10, 23),
            ("Directory Opus", 10, 40),
            ("East-Tec", 12, 25),
            ("FloorPlan", 12, 39),
            ("GetWebPics", 14, 19),
            ("Paragon Drive", 14, 43),
            ("Password Manager", 15, 18),
            ("REALbasic", 16, 1),
            ("Repligator", 16, 16),
            ("Tracks Eraser", 16, 21),
            ("Open Clip", 17, 22),
            ("Avid Liquid", 27, 7),
        ]:
            excerpt(prefix, "hpc1.exe", [blocks[b].split("\r")[k]])
    if i in (2, 3):
        source = "Full/Full.htm" if i == 2 else "Full/full.html"
        lines = paragraphs(root / source)
        ranges = {
            2: [
                ("1-abc", 6, 9),
                ("Acebit", 14, 16),
                ("Ace Spy", 33, 35),
                ("Atomic Learning", 46, 48),
                ("AV Webcam", 52, 54),
                ("Backup4all", 64, 66),
                ("BB Flash", 96, 98),
                ("Cheetah", 111, 114),
                ("Genius", 122, 124),
                ("Link Scanner", 130, 132),
                ("Tracks Eraser", 139, 141),
                ("Movie Clone", 154, 155),
                ("Wash&Go", 158, 160),
            ],
            3: [
                ("Able Graphic", 1, 2),
                ("Able Photo", 15, 17),
                ("Active System", 23, 25),
                ("Antechinus", 37, 39),
                ("Ashampoo Burning", 46, 47),
                ("Ashampoo Office", 53, 55),
                ("Auslogics Boostspeed 3", 61, 62),
                ("Effective File", 71, 73),
                ("eMailTracker", 81, 83),
                ("Paragon Drive", 90, 93),
                ("PCBooster", 95, 97),
                ("Radiotracker", 108, 110),
                ("Smart PC", 112, 114),
                ("Visual IP", 124, 126),
                ("Web Link", 133, 135),
                ("WinTasks", 140, 142),
            ],
        }
        for prefix, start, end in ranges[i]:
            excerpt(prefix, source, lines[start:end])
    if i == 2:
        excerpt(
            "OpenOffice 2.3",
            "OpenOffice/info.html",
            re.findall("(?is)<h3>(.*?)</h3>", text(root / "OpenOffice/info.html")),
        )
        find("Backup4all")[
            "note"
        ] = "Mappen sier 3.2, mens omtalen sier 3.8. Versjonen er ikke avklart."
    for prefix, paths in IMAGES.get(i, {}).items():
        row = find(prefix)
        for path in paths:
            if (
                not (root / path)
                .read_bytes()
                .startswith((b"GIF8", b"\xff\xd8\xff", b"\x89PNG"))
            ):
                raise ValueError(path)
            if path not in row["pics"]:
                row["pics"].append(path)


IMAGES = {
    0: {"FloorPlan": ["Full/Floorplan/mainui_snagit_flat.jpg"]},
    10: {"BeOS": ["BeOS/bilder/bedesktop.jpg"]},
    2: {
        "SEGA Rally": ["Spill/segarall_screen004.jpg", "Spill/segarall_screen005.jpg"],
        "AV Webcam": [
            "Full/BildeWeb/AVWebcamActionsPanel.jpg",
            "Full/BildeWeb/AVWebcamAdvancedPanel.jpg",
        ],
        "Acebit": ["Full/BildeWeb/AceBIT PasswordDepot_MainInterface.jpg"],
        "BB Flash": ["Full/BildeWeb/BBFlashOptions.jpg"],
        "Movie Clone": ["Full/BildeWeb/movieclone2.jpg"],
        "Tracks Eraser": ["Full/BildeWeb/TracksEraser_settings.jpg"],
        "Link Scanner": ["Full/BildeWeb/LinkScannerStatus.jpg"],
    },
    3: {
        k: ["Full/BilderHPC0607/" + v]
        for k, v in [
            ("Active System", "sl1.gif"),
            ("Auslogics Boostspeed 3", "Auslogicsmainscr.gif"),
            ("Effective File", "efsxp1.gif"),
            ("eMailTracker", "ETPbasictrace.gif"),
            ("Visual IP", "VIPfig2.1.gif"),
            ("Ashampoo Office", "AshampooOfficeTextmaker.gif"),
            ("PCBooster", "pc_booster_tweaksettings.jpg"),
            ("Radiotracker", "radiotracker_options.jpg"),
            ("Smart PC", "Smart3.3Fix.jpg"),
            ("Paragon Drive", "paragon_drive_copy_copyoptions.jpg"),
        ]
    },
}
