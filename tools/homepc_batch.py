"""Serial offline import of fingerprinted HjemmePC media, never run disc software."""

import argparse, hashlib, json, re, tempfile
from pathlib import Path
from hpc_disc import Disc
from hpc_known import KNOWN
from hpc_profiles import extract
from hpc_supplement import IMAGES
from homepc_pilot_ingest import process_medium, sha256_file


def wanted(i, path, size):
    if size > 50000000:
        return False
    if path in ("hpc1.exe", "hpc2.exe", "hpc.exe", "start.exe"):
        return True
    if path in {p for pics in IMAGES.get(i, {}).values() for p in pics}:
        return True
    if re.match(r"(?i)^(html/|[^/]+/[^/]+\.html?$|[^/]+\.html?$)", path):
        return True
    if i in (8, 15, 19):
        return bool(re.match(r"(?i)assets/images/.+\.(jpg|gif)$", path))
    return (
        i in (2, 3)
        and path.startswith(
            (
                "Full/Bilde",
                "Programmer_for",
                "Nytte/",
                "Spill/",
                "VoiceoverIP/",
                "LinuxTools/",
            )
        )
        and "/out/" not in path
        and path.lower().endswith((".html", ".gif", ".jpg", ".png"))
        and size < 1000000
    )


def read(iso, sha, out):
    i, slug = KNOWN[sha]
    if i in (7, 9):
        result = process_medium(
            iso,
            slug,
            "HjemmePC " + slug.replace("-", " "),
            "detail-pages" if i == 9 else "course-page",
        )
        result.pop("iso_path", None)
        if result["iso_sha256"] != sha:
            raise ValueError("Changed source")
        return result
    d = Disc(iso)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for x, y in sorted(d.files.items(), key=lambda item: item[1]):
                if wanted(i, x, y[1]):
                    q = root / x
                    q.parent.mkdir(parents=True, exist_ok=True)
                    q.write_bytes(d.get(*y))
            rows = extract(i, root, d.files)
            for r in rows:
                r["entry"] = (
                    "homepc-"
                    + slug
                    + "--h"
                    + hashlib.sha256(
                        (r["src"] + "\0" + r["title"]).encode()
                    ).hexdigest()[:14]
                )
                r["pictures"] = []
                for p in r.pop("pics"):
                    b = (root / p).read_bytes()
                    digest = hashlib.sha256(b).hexdigest()
                    target = out / "images" / (digest + Path(p).suffix.lower())
                    target.parent.mkdir(exist_ok=True)
                    target.write_bytes(b)
                    r["pictures"].append(dict(path=p, sha256=digest, size=len(b)))
            if not rows or len({r["entry"] for r in rows}) != len(rows):
                raise ValueError("Invalid entry set")
            return dict(medium_id=slug, iso_sha256=sha, entries=rows)
    finally:
        d.f.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if not args.source.exists():
        parser.error("Missing input")
    inputs = (
        sorted(
            p
            for p in args.source.rglob("*")
            if p.suffix.lower() in (".mdx", ".iso")
            and p.is_file()
            and not p.name.startswith("._")
        )
        if args.source.is_dir()
        else [args.source]
    )
    if not inputs:
        parser.error("No images")
    args.out.mkdir(parents=True, exist_ok=False)
    seen = set()
    unknown = []
    for iso in inputs:
        sha = sha256_file(iso)
        if sha in seen:
            print("Duplicate", sha)
            continue
        seen.add(sha)
        if sha not in KNOWN:
            unknown.append(sha)
            print("Unknown", sha)
            continue
        result = read(iso, sha, args.out)
        slug = result["medium_id"]
        (args.out / (slug + ".json")).write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
        )
        print(slug, len(result["entries"]))
    if unknown:
        raise SystemExit("Unrecognized media require review")


if __name__ == "__main__":
    main()
