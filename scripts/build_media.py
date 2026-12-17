"""Fetch, verify, compress, and bundle offline card photography into app/data/media.sqlite.

Uses English Wikipedia lead photos (Wikimedia Commons) for curated concrete nouns and verbs,
preserves per-file CC/public-domain attribution, encodes WebP thumbnails, and writes labeled
QA contact sheets so every image can be visually inspected before shipping.
"""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import sqlite3
import time

from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont, ImageOps
import requests

from noun_categories import NOUN_CATEGORIES

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app" / "data"
HEADERS = {"User-Agent": "DeutschStudy/1.0 (https://example.org/deutsch-study; offline German educational flashcards) python-requests"}

# Curated visual targets for existing nouns and verbs (concrete, unmistakable visuals only).
EXTRA_VISUALS = {
    # Existing nouns (top 207) not already covered by NOUN_CATEGORIES
    "Euro": "Euro banknotes",
    "Geld": "Cash",
    "Bild": "Painting",
    "Stadt": "Skyline",
    "Schule": "School",
    "Buch": "Book",
    "Weg": "Footpath",
    "Bahn": "Rail transport",
    "Tunnel": "Tunnel",
    "Doktor": "Physician",
    "Arzt": "Physician",
    "Gang": "Hallway",
    "Film": "Movie theater",
    "Uni": "University",
    "Geburtstag": "Birthday cake",
    "Musik": "Musical instrument",
    "Essen": "Meal",
    "Farbe": "Colored pencil",
    "Motorrad": "Motorcycle",
    "Welt": "Earth",
    "Handy": "Smartphone",
    "Ampel": "Traffic light",
    "Foto": "Camera",
    "Zimmer": "Room",
    "Stufe": "Stairs",
    "Urlaub": "Beach",
    "Spiel": "Chess",
    "Lehrer": "Teacher",
    # Concrete visual verbs (top 161)
    "gehen": "Walking",
    "fahren": "Driving",
    "schreiben": "Writing",
    "laufen": "Running",
    "essen": "Eating",
    "kaufen": "Shopping",
    "lesen": "Reading",
    "sitzen": "Sitting",
    "bauen": "Construction",
    "trinken": "Drinking",
    "schlafen": "Sleep",
    "anrufen": "Telephone call",
    "fliegen": "Flight",
    "kochen": "Cooking",
    "schneiden": "Kitchen knife",
    "bezahlen": "Payment",
    "zahlen": "Payment",
    "schicken": "Mail",
    "gewinnen": "Trophy",
    "wählen": "Voting",
    "spielen": "Board game",
    "verkaufen": "Farmers' market",
    "rechnen": "Calculator",
    "arbeiten": "Office",
    "lernen": "Library",
    "studieren": "University",
}

# Explicit Wikimedia Commons file overrides where a Wikipedia lead image is a diagram/portrait/etc.
COMMONS_OVERRIDES = {}

# Words intentionally excluded from imagery after visual QA (diagrams, clinical closeups, paintings, or unclear matches).
SKIP_WORDS = {
    "arbeiten", "Badezimmer", "Bein", "Haar", "Kleid", "Zimmer", "Arzt", "Doktor",
    "Ehemann", "Flughafen", "Großvater", "Hut", "Mantel", "Mund", "Rücken", "Rock",
    "Nase", "Zunge", "Zahn", "Tür", "Uni", "studieren", "essen", "lesen", "schreiben",
    "trinken", "wählen", "Essen", "Familie", "Mutter", "anrufen", "Koffer", "Schuh",
    "Feige", "Knoblauch", "Pfirsich", "Sonne", "sitzen", "schlafen", "Bild", "Finger",
}

BAD_EXTENSIONS = (".svg", ".pdf", ".ogg", ".ogv", ".webm", ".tif", ".tiff", ".gif")
BAD_NAME_TOKENS = ("diagram", "chart", "map", "flag", "coat_of_arms", "logo", "icon", "symbol", "schema", "blank")


def connect():
    con = sqlite3.connect(DATA / "media.sqlite", timeout=45)
    con.execute(
        "CREATE TABLE IF NOT EXISTS images ("
        "id TEXT PRIMARY KEY, mime TEXT NOT NULL, width INTEGER NOT NULL, "
        "height INTEGER NOT NULL, data BLOB NOT NULL, credit TEXT NOT NULL)"
    )
    return con


def collect_targets(course):
    """Return dict mapping course German string (`de`) -> (word, en, wiki_title)."""
    word_to_wiki = {}
    for cat in NOUN_CATEGORIES:
        for word, _en, wiki in cat["items"]:
            if wiki and word not in SKIP_WORDS:
                word_to_wiki[word] = wiki
    for word, wiki in EXTRA_VISUALS.items():
        if wiki and word not in SKIP_WORDS and word not in word_to_wiki:
            word_to_wiki[word] = wiki

    targets = {}
    for w in course["words"]:
        if w["word"] in word_to_wiki and w["deck"] in {"Nouns", "Verbs"}:
            targets[w["de"]] = (w["word"], w["en"], word_to_wiki[w["word"]])
    for cat in course.get("nounCategories", []):
        for card in cat["cards"]:
            if card["word"] in word_to_wiki:
                targets[card["de"]] = (card["word"], card["en"], word_to_wiki[card["word"]])
    return targets


def get_with_retry(session, url, **kwargs):
    for attempt in range(5):
        r = session.get(url, headers=HEADERS, timeout=30, **kwargs)
        if r.status_code == 429:
            retry_after = float(r.headers.get("Retry-After", 3 * (attempt + 1)))
            wait = min(30.0, max(2.0, retry_after))
            print(f"HTTP 429 on {url.split('/')[2]}, sleeping {wait:.1f}s...", flush=True)
            time.sleep(wait)
            continue
        return r
    return r


def fetch_wiki_pageimages(titles, session, cache_file):
    """Map wiki_title -> (commons_filename, thumb_url) via batched Wikipedia pageimages API."""
    found = json.loads(cache_file.read_text(encoding="utf8")) if cache_file.is_file() else {}
    missing = [t for t in dict.fromkeys(titles) if t not in found]
    for start in range(0, len(missing), 45):
        batch = missing[start:start + 45]
        r = get_with_retry(
            session,
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "redirects": 1,
                "prop": "pageimages",
                "piprop": "thumbnail|name",
                "pithumbsize": 640,
                "titles": "|".join(batch),
            },
        )
        r.raise_for_status()
        query = r.json().get("query", {})
        norm = {n["from"]: n["to"] for n in query.get("normalized", [])}
        redir = {rd["from"]: rd["to"] for rd in query.get("redirects", [])}
        pages = {p["title"]: p for p in query.get("pages", {}).values() if "missing" not in p}
        for orig in batch:
            t = norm.get(orig, orig)
            t = redir.get(t, t)
            page = pages.get(t)
            if not page or "pageimage" not in page or "thumbnail" not in page:
                found[orig] = None
                continue
            fname = page["pageimage"]
            low = fname.lower()
            if low.endswith(BAD_EXTENSIONS) or any(tok in low for tok in BAD_NAME_TOKENS):
                found[orig] = None
                continue
            found[orig] = [fname, page["thumbnail"]["source"]]
        cache_file.write_text(json.dumps(found, ensure_ascii=False), encoding="utf8")
        time.sleep(0.6)
    return {k: tuple(v) for k, v in found.items() if v}


def fetch_commons_metadata(filenames, session, cache_file):
    """Fetch attribution metadata and thumbnail URLs via Wikipedia imageinfo API in batches of 45."""
    meta = json.loads(cache_file.read_text(encoding="utf8")) if cache_file.is_file() else {}
    missing = [f for f in dict.fromkeys(filenames) if f not in meta]
    for start in range(0, len(missing), 45):
        batch = missing[start:start + 45]
        r = get_with_retry(
            session,
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "prop": "imageinfo",
                "iiprop": "url|extmetadata|mime",
                "iiurlwidth": 640,
                "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl",
                "titles": "|".join("File:" + f for f in batch),
            },
        )
        r.raise_for_status()
        query = r.json().get("query", {})
        norm = {n["from"]: n["to"] for n in query.get("normalized", [])}
        pages = {}
        for p in query.get("pages", {}).values():
            if "imageinfo" in p and p["title"].startswith("File:"):
                pages[p["title"][5:]] = p["imageinfo"][0]
        for orig in batch:
            canonical = norm.get("File:" + orig, "File:" + orig).removeprefix("File:")
            info = pages.get(canonical) or pages.get(orig.replace("_", " "))
            if not info:
                meta[orig] = None
                continue
            ext = info.get("extmetadata", {})
            def field(k):
                val = ext.get(k, {}).get("value", "")
                return BeautifulSoup(val, "html.parser").get_text(" ", strip=True) if "<" in val else val.strip()
            license_name = field("LicenseShortName")
            artist = field("Artist") or "Wikimedia Commons contributor"
            if not license_name or "fair use" in license_name.lower() or "non-free" in license_name.lower():
                meta[orig] = None
                continue
            credit = {
                "file": canonical,
                "page": info.get("descriptionurl", ""),
                "artist": artist[:120],
                "license": license_name,
                "url": field("LicenseUrl"),
            }
            thumb = info.get("thumburl") or info.get("url")
            meta[orig] = [thumb, credit]
        cache_file.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf8")
        time.sleep(0.8)
    return {k: tuple(v) for k, v in meta.items() if v}


def download_and_encode(url, cache_path, session):
    if cache_path.is_file():
        raw = cache_path.read_bytes()
    else:
        r = get_with_retry(session, url)
        if r.status_code != 200:
            return None
        raw = r.content
        cache_path.write_bytes(raw)
        time.sleep(0.35)
    try:
        im = Image.open(io.BytesIO(raw))
        im = ImageOps.exif_transpose(im).convert("RGB")
    except Exception:
        return None
    if im.width < 180 or im.height < 120:
        return None
    # Fit cleanly inside 560x380 while preserving aspect ratio (no harsh stretching)
    im.thumbnail((560, 380), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="WEBP", quality=82, method=4)
    return buf.getvalue(), im.width, im.height


def make_contact_sheets(course, con, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    media = course.get("media", {})
    labels = {}
    for w in course["words"]:
        if w["de"] in media:
            labels[w["de"]] = w["en"]
    for cat in course.get("nounCategories", []):
        for card in cat["cards"]:
            if card["de"] in media:
                labels.setdefault(card["de"], card["en"])
    items = sorted(media.items(), key=lambda kv: kv[0].casefold())
    cols, rows = 6, 6
    per_sheet = cols * rows
    cw, ch = 220, 175
    for idx in range(0, len(items), per_sheet):
        chunk = items[idx:idx + per_sheet]
        sheet = Image.new("RGB", (cols * cw, rows * ch), (24, 24, 24))
        draw = ImageDraw.Draw(sheet)
        for pos, (de, img_id) in enumerate(chunk):
            r_idx, c_idx = divmod(pos, cols)
            x0, y0 = c_idx * cw, r_idx * ch
            row = con.execute("SELECT data FROM images WHERE id=?", (img_id,)).fetchone()
            if not row:
                continue
            im = Image.open(io.BytesIO(row[0]))
            im = ImageOps.fit(im, (cw - 12, ch - 42), method=Image.Resampling.LANCZOS)
            sheet.paste(im, (x0 + 6, y0 + 6))
            text = f"{de} | {labels.get(de, '')}"[:34]
            draw.text((x0 + 8, y0 + ch - 30), text, fill=(235, 235, 235))
        path = out_dir / f"media_qa_{idx // per_sheet + 1:02d}.jpg"
        sheet.save(path, format="JPEG", quality=85)
    print(f"Wrote {(len(items) + per_sheet - 1) // per_sheet} QA contact sheets to {out_dir}")


def build(cache, qa_dir=None):
    cache_dir = cache / "media_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    course_path = DATA / "course.json"
    course = json.loads(course_path.read_text(encoding="utf8"))
    targets = collect_targets(course)
    print(f"Visual targets selected: {len(targets)}", flush=True)

    session = requests.Session()
    wiki_titles = [wiki for _w, _en, wiki in targets.values() if _w not in COMMONS_OVERRIDES]
    pageimages = fetch_wiki_pageimages(wiki_titles, session, cache_dir / "pageimages.json")
    print(f"Wikipedia pageimages matched: {len(pageimages)} / {len(set(wiki_titles))}", flush=True)

    de_to_file = {}
    for de, (word, _en, wiki) in targets.items():
        if word in COMMONS_OVERRIDES:
            de_to_file[de] = COMMONS_OVERRIDES[word]
        elif wiki in pageimages:
            de_to_file[de] = pageimages[wiki][0]

    commons_meta = fetch_commons_metadata(list(de_to_file.values()), session, cache_dir / "commons_meta.json")
    print(f"Commons licensed metadata matched: {len(commons_meta)} / {len(set(de_to_file.values()))}", flush=True)

    con = connect()
    existing = {k for k, in con.execute("SELECT id FROM images")}
    media_map = {}
    saved = 0
    for i, (de, fname) in enumerate(de_to_file.items(), 1):
        info = commons_meta.get(fname)
        if not info:
            continue
        thumb_url, credit = info
        img_id = sha256(f"commons:{credit['file']}".encode("utf8")).hexdigest()[:16]
        if img_id in existing:
            media_map[de] = img_id
            continue
        cache_file = cache_dir / f"{img_id}.bin"
        encoded = download_and_encode(thumb_url, cache_file, session)
        if not encoded:
            continue
        webp_bytes, w, h = encoded
        with con:
            con.execute(
                "INSERT OR REPLACE INTO images VALUES (?,?,?,?,?,?)",
                (img_id, "image/webp", w, h, webp_bytes, json.dumps(credit, ensure_ascii=False)),
            )
        existing.add(img_id)
        media_map[de] = img_id
        saved += 1
        if i % 25 == 0:
            print(f"Processed {i}/{len(de_to_file)} (new: {saved})", flush=True)

    # Prune any unused images from media.sqlite
    used_ids = set(media_map.values())
    unused = existing - used_ids
    if unused:
        with con:
            con.executemany("DELETE FROM images WHERE id=?", ((k,) for k in unused))
        con.execute("VACUUM")

    course["media"] = media_map
    course_path.write_text(json.dumps(course, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"Bundled {len(media_map)} visual associations ({len(used_ids)} unique WebP images, media.sqlite={(DATA / 'media.sqlite').stat().st_size:,} bytes).", flush=True)
    if qa_dir:
        make_contact_sheets(course, con, qa_dir)
    con.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--qa-dir", type=Path, default=None)
    args = parser.parse_args()
    build(args.cache, args.qa_dir)
