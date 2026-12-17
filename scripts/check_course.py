"""Validate complete vocabulary, form cards, attribution and audio. Optional waveform decoding."""
import argparse
from collections import Counter
import io
import json
from pathlib import Path
import sqlite3

ROOT=Path(__file__).resolve().parents[1]


def check(decode):
    course=json.loads((ROOT/"app/data/course.json").read_text(encoding="utf8"))
    words=course["words"]
    assert len(words)==800 and len({w["word"] for w in words})==800
    assert [w["rank"] for w in words]==list(range(1,801))
    assert [w["frequency"] for w in words]==sorted((w["frequency"] for w in words),reverse=True)
    assert len(set(course["pilot"]) & {w["word"] for w in words})==20
    phrases=set()
    form_count=0
    for word in words:
        assert word["de"] and word["en"] and word["deck"]
        phrases.add(word["de"])
        if word["deck"]=="Nouns":
            assert word["de"].split()[0] in {"der","die","das"} and word["detail"]
            if word["detail"].startswith("Plural · "):
                assert word.get("plural")==word["detail"].removeprefix("Plural · ")
                phrases.add(word["plural"])
            else:
                assert "plural" not in word
        if word["deck"]=="Verbs":
            assert len(word["forms"]["Present"])==6 and word["nonfinite"]
            for group,rows in word["forms"].items():
                assert group in course["groups"]
                for subject,variants in rows:
                    assert subject and variants and all(variants)
                    phrases.update(variants)
                    form_count+=1
            phrases.update(word["nonfinite"].values())
    noun_cats=course.get("nounCategories",[])
    assert len(noun_cats)==11
    cat_card_count=0
    for cat in noun_cats:
        assert cat["id"] and cat["title"] and cat["cards"]
        for card in cat["cards"]:
            assert card["word"] and card["de"].split()[0] in {"der","die","das"} and card["en"] and card["detail"]
            phrases.add(card["de"])
            if card["detail"].startswith("Plural · "):
                assert card.get("plural")==card["detail"].removeprefix("Plural · ")
                phrases.add(card["plural"])
            else:
                assert "plural" not in card
            cat_card_count+=1
    pronoun_phrases=set()
    assert len(course.get("pronouns",[]))==7
    for group in course["pronouns"]:
        assert group["id"] and group["title"] and group["tables"]
        for table in group["tables"]:
            width=len(table["columns"])
            assert width>=1 and table["rows"]
            for row in table["rows"]:
                assert row["label"] and len(row["cells"])==width
                for cell in row["cells"]:
                    if cell is not None:
                        assert cell.strip()
                        pronoun_phrases.add(cell)
    phrases.update(pronoun_phrases)
    assert phrases==set(course["audio"])
    required=set(course["audio"].values())
    vocabulary=phrases
    assert len(course["voices"])>=2
    for voice,clips in course["voices"].items():
        assert set(clips)==vocabulary,voice
        assert len(set(clips.values()))==len(vocabulary) and required.isdisjoint(clips.values()),voice
        required.update(clips.values())
    totals=Counter()
    if decode:
        import numpy as np
        import soundfile
    with sqlite3.connect((ROOT/"app/data/audio.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        assert db.execute("pragma integrity_check").fetchone()==("ok",)
        for key,mime,clip,credit in db.execute("select id,mime,audio,credit from clips"):
            if key not in required:
                continue
            assert len(clip)>512 and credit,key
            if mime=="audio/ogg":
                source=json.loads(credit)
                assert source["artist"] and source["page"] and source["license"]
            if decode:
                samples,rate=soundfile.read(io.BytesIO(clip),dtype="float32")
                assert len(samples)/rate>.08 and np.isfinite(samples).all() and np.max(np.abs(samples))>.01,key
            totals[mime]+=1
            required.remove(key)
    assert not required,f"{len(required)} referenced clips missing"
    media=course.get("media",{})
    media_ids=set(media.values())
    assert len(media_ids)>=100
    if decode:
        from PIL import Image
    with sqlite3.connect((ROOT/"app/data/media.sqlite").as_uri()+"?mode=ro",uri=True) as mdb:
        assert mdb.execute("pragma integrity_check").fetchone()==("ok",)
        for img_id,mime,w,h,blob,credit in mdb.execute("select id,mime,width,height,data,credit from images"):
            if img_id not in media_ids:
                continue
            assert mime=="image/webp" and w>=120 and h>=120 and len(blob)>512 and credit,img_id
            info=json.loads(credit)
            assert info["file"] and info["artist"] and info["license"],img_id
            if decode:
                im=Image.open(io.BytesIO(blob))
                im.load()
                assert im.size==(w,h),img_id
            media_ids.remove(img_id)
    assert not media_ids,f"{len(media_ids)} referenced images missing"
    print(f"{len(words)} words, {cat_card_count} topic nouns, {form_count} form cards, {sum(totals.values())} playable pronunciations, {len(media)} card photos. {dict(totals)}")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--decode",action="store_true")
    check(parser.parse_args().decode)
