"""Build the local course from FOLK frequencies, curated cues and Kaikki forms.

Preparation uses requests. The finished course runs without Python packages.
Usage: python scripts/build_vocab.py --cache <directory>
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import requests
from noun_categories import NOUN_CATEGORIES, NOUN_OVERRIDES
from pronouns_data import PRONOUN_GROUPS, pronoun_phrases
from vocabulary_voices import voice_manifest

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "app" / "data"
DICTIONARY = "https://kaikki.org/dictionary/German/kaikki.org-dictionary-German.jsonl.gz"
EXPLORER = "https://www.owid.de/lexex/freqs"
NORMALIZE = {"d":"der","keine":"kein","jed":"jede","welch":"welche","ander":"andere","letzt":"letzte",
             "nächst":"nächste","zweit":"zweite","dritt":"dritte","link":"linke","ober":"obere","Erste":"erste"}
SUBJECTS = ("ich", "du", "er", "wir", "ihr", "sie")
REFLEXIVES = {"freuen", "erinnern", "fühlen"}
PILOT = "sein haben machen nehmen anfangen kommen Jahr Zeit Haus Kind Tag Wort ich wir doch nicht gut schön hier immer".split()
# Choose the auxiliary appropriate for the cue when a verb has several senses.
SEIN_VERBS = set("sein werden gehen kommen fahren bleiben laufen passieren fallen fliegen steigen entstehen sterben ausgehen hingehen ankommen auffallen rauskommen".split())
GROUPS = ["Present", "Simple past", "Present perfect", "Past perfect", "Future", "Future perfect",
          "Subjunctive I", "Subjunctive I · perfect", "Subjunctive I · future", "Subjunctive I · future perfect",
          "Subjunctive II", "Subjunctive II · past", "Subjunctive II · future", "Subjunctive II · future perfect", "Imperative"]


def read_cues():
    cues = {}
    for line in (ROOT / "scripts/cues.txt").read_text(encoding="utf8").splitlines():
        if line.startswith("["):
            deck = line[1:-1]
        elif line and not line.startswith("#"):
            for entry in line.split("|"):
                word, english = entry.split("=", 1)
                cues[word] = (deck, english)
    return cues


def source_rows(cache):
    path = cache / "folk.json"
    if not path.exists():
        params = {"length": 100, "draw": 1, "corpus": "FOLK", "lemmasearch": "", "order[0][column]": 1,
                  "order[0][dir]": "desc", "search[value]": "", "search[regex]": "false"}
        for i in range(15):
            for field, value in (("[data]", i), ("[name]", ""), ("[orderable]", "true"), ("[searchable]", "true"),
                                 ("[search][value]", ""), ("[search][regex]", "false")):
                params[f"columns[{i}]{field}"] = value
        rows = []
        with requests.Session() as session:
            while len(rows) < 1500:
                response = session.post(EXPLORER, data=dict(params, start=len(rows)), timeout=60)
                response.raise_for_status()
                page = response.json()["data"]
                if not page:
                    break
                rows.extend(page)
        path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf8")
    return json.loads(path.read_text(encoding="utf8"))


def dictionary(cache, words):
    path = cache / "dictionary.gz"
    if not path.exists():
        with requests.get(DICTIONARY, stream=True, timeout=180) as response:
            response.raise_for_status()
            with path.with_suffix(".part").open("wb") as stream:
                for chunk in response.raw.stream(1048576, decode_content=False):
                    stream.write(chunk)
        path.with_suffix(".part").replace(path)
    entries = {}
    with gzip.open(path, "rt", encoding="utf8") as stream:
        for line in stream:
            entry = json.loads(line)
            if entry["word"] in words:
                entries.setdefault(entry["word"], []).append(entry)
    return entries


def noun(word, entries):
    if word == "Neubaustrecke":
        return "die Neubaustrecke", "Plural · die Neubaustrecken"
    pos = "name" if word in {"Deutsch", "Englisch"} else "noun"
    options = [e for e in entries if e["pos"] == pos]
    e = options[1 if word == "Band" else 0]
    tags = set(e["senses"][0].get("tags", []))
    tags.update(t for s in e["senses"][:1] for t in s.get("raw_tags", []))
    article = next((article for tag, article in [("plural-only","die"),("masculine","der"),("feminine","die"),("neuter","das")] if tag in tags), None)
    if not article:
        raise ValueError(f"Missing gender for {word}: {tags}")
    plurals = [f["form"] for f in e.get("forms", []) if f.get("tags") == ["plural"]]
    if not plurals:
        plurals = [f["form"] for f in e.get("forms", []) if {"nominative", "plural"} <= set(f.get("tags", []))]
    if "plural-only" in tags:
        detail = "Plural noun"
    elif "no-plural" in tags or not plurals:
        detail = "Usually singular"
    else:
        detail = "Plural · die " + plurals[0]
    return article + " " + word, detail


def tense(tags):
    if "imperative" in tags:
        return "Imperative"
    if "indicative" in tags:
        for tag, name in [("future-ii","Future perfect"),("future-i","Future"),("pluperfect","Past perfect"),
                          ("perfect","Present perfect"),("preterite","Simple past"),("present","Present")]:
            if tag in tags:
                return name
    if "subjunctive" in tags:
        mood = "Subjunctive II" if "subjunctive-ii" in tags or "pluperfect" in tags else "Subjunctive I"
        for tag, label in [("future-ii","future perfect"),("future-i","future"),("pluperfect","past"),("perfect","perfect")]:
            if tag in tags:
                return mood + " · " + label
        return mood
    return None


def conjugations(word, entries):
    verbs = [e for e in entries if e["pos"] == "verb" and any(f.get("source") == "conjugation" for f in e.get("forms", []))]
    if not verbs:
        raise ValueError(f"Missing conjugation for {word}")
    entry = verbs[1 if word == "schaffen" else 0]
    forms = {}
    for f in entry.get("forms", []):
        tags = set(f.get("tags", []))
        person = next((i for i, p in enumerate(["first-person","second-person","third-person"]) if p in tags), None)
        group = tense(tags)
        if person is None or not group or f.get("source") != "conjugation" or tags & {"obsolete","archaic","subordinate-clause"}:
            continue
        index = person + (3 if "plural" in tags else 0)
        bare = f["form"]
        if bare in {"—","-"} or "(" in bare or "[" in bare:
            continue
        # Ersatzinfinitiv alternatives such as "habe können" require another verb.
        compound_past = bool(tags & {"perfect","pluperfect","future-ii"})
        if compound_past and word in {"können","müssen","sollen","wollen","mögen","dürfen","lassen","brauchen","hören","sehen","helfen"} and word in bare.split()[1:]:
            continue
        if word == "werden" and "worden" in bare.split():
            continue
        if word in REFLEXIVES:
            reflexive = ("mich","dich","sich","uns","euch","sich")[index]
            first, *rest = bare.split(" ")
            bare = " ".join([first, reflexive, *rest])
        complete = bare if group == "Imperative" else SUBJECTS[index] + " " + bare
        values = forms.setdefault((group,index), [])
        if complete not in values:
            values.append(complete)
    # In the formal imperative the subject follows the finite verb, including for separable verbs.
    for index, subject, source in [(6,"Sie",5),(7,"wir",3)]:
        if ("Imperative",1) in forms and ("Subjunctive I",source) in forms:
            clause = forms["Subjunctive I",source][0].split(" ")[1:]
            forms["Imperative",index] = [" ".join([clause[0],subject,*clause[1:]])]
    result = {}
    for (group,index), values in sorted(forms.items(),key=lambda pair:(GROUPS.index(pair[0][0]),pair[0][1])):
        if len(values) > 1 and ("perfect" in group.lower() or group == "Subjunctive II · past"):
            # Prefer the cue's common auxiliary; retain attested variants for the table.
            use_sein = word in SEIN_VERBS
            sein_forms = set("bin bist ist sind seid war warst waren wart sei seiest seist seien seiet wäre wärest wärst wären wäret wärt".split())
            def priority(value):
                parts = value.split()
                aux = parts[-1] if "future" in group.lower() else parts[1]
                return (aux == "sein" or aux in sein_forms) != use_sein
            values.sort(key=priority)
        result.setdefault(group, []).append([(*SUBJECTS,"Sie","wir")[index],values])
    nonfinite = {}
    for f in entry.get("forms", []):
        tags = set(f.get("tags", []))
        label = next((name for required,name in [({"participle","present"},"Present participle"),({"participle","past"},"Past participle"),({"infinitive-zu"},"Infinitive with zu")] if required <= tags),None)
        if label and f.get("source")=="conjugation":
            nonfinite.setdefault(label, f["form"])
    return result, nonfinite


def audio_key(text):
    return hashlib.sha256(text.encode("utf8")).hexdigest()[:16]


def build(cache):
    cues = read_cues()
    rows = source_rows(cache)
    ranks = {}
    for row in rows:
        word = NORMALIZE.get(row[0],row[0])
        if word in cues:
            ranks[word] = max(ranks.get(word,0),int(row[1]))
    selected = sorted(ranks,key=lambda word:(-ranks[word],word))[:800]
    if len(selected) != 800:
        raise ValueError("Fewer than 800 ranked entries")
    category_words = {word for cat in NOUN_CATEGORIES for word, _, _ in cat["items"]}
    entries = dictionary(cache, set(selected) | category_words)
    course, spoken, human = [], {}, {}
    for rank,word in enumerate(selected, 1):
        deck, english = cues[word]
        data = entries.get(word, [])
        german, detail = word, ""
        if word == "der":
            english, detail = "the (masculine nominative)", "Singular articles · der, die, das"
        if deck == "Nouns":
            german, detail = noun(word,data)
        if word in REFLEXIVES:
            german = "sich " + word
        card = dict(rank=rank, word=word, de=german, en=english, deck=deck, frequency=ranks[word])
        if detail:
            card["detail"] = detail
        if deck == "Nouns" and detail.startswith("Plural · "):
            plural = detail.removeprefix("Plural · ")
            card["plural"] = plural
            spoken[plural] = audio_key(plural)
        if deck == "Verbs":
            card["forms"],card["nonfinite"] = conjugations(word,data)
            for forms in card["forms"].values():
                for _, variants in forms:
                    for variant in variants:
                        spoken[variant] = audio_key(variant)
            for form in card["nonfinite"].values():
                spoken[form] = audio_key(form)
        spoken[german] = audio_key(german)
        # Dictionary recordings pronounce bare headwords. For nouns play the headword and identify it in the audio label.
        if word not in REFLEXIVES:
            sounds = [s for e in data for s in e.get("sounds",[]) if s.get("ogg_url") and s.get("audio","").casefold() == f"De-{word}.ogg".casefold()]
            if sounds:
                human[german] = sounds[0]
        course.append(card)
    existing_nouns = {c["word"]: c for c in course if c["deck"] == "Nouns"}
    noun_categories = []
    for cat in NOUN_CATEGORIES:
        cards = []
        for word, english, _wiki in cat["items"]:
            if word in NOUN_OVERRIDES:
                article, pl = NOUN_OVERRIDES[word]
                german = f"{article} {word}"
                detail = "Usually singular" if pl is None else f"Plural · die {pl}"
            elif word in existing_nouns:
                german = existing_nouns[word]["de"]
                detail = existing_nouns[word]["detail"]
            else:
                german, detail = noun(word, entries.get(word, []))
            item = dict(word=word, de=german, en=english, deck="Nouns", detail=detail)
            if detail.startswith("Plural · "):
                plural = detail.removeprefix("Plural · ")
                item["plural"] = plural
                spoken[plural] = audio_key(plural)
            spoken[german] = audio_key(german)
            cards.append(item)
        noun_categories.append(dict(id=cat["id"], title=cat["title"], summary=cat["summary"], cards=cards))
    for phrase in pronoun_phrases():
        spoken[phrase] = audio_key(phrase)
    OUTPUT.mkdir(parents=True,exist_ok=True)
    voices = voice_manifest(course, noun_categories)
    existing_media = {}
    course_file = OUTPUT / "course.json"
    if course_file.is_file():
        existing_media = json.loads(course_file.read_text(encoding="utf8")).get("media", {})
    payload = dict(words=course, groups=GROUPS, pilot=PILOT, nounCategories=noun_categories, pronouns=PRONOUN_GROUPS, audio=spoken, voices=voices)
    if existing_media:
        payload["media"] = existing_media
    course_file.write_text(json.dumps(payload,ensure_ascii=False,separators=(",",":")),encoding="utf8")
    (cache/"human.json").write_text(json.dumps(human,ensure_ascii=False),encoding="utf8")
    print(f"{len(course)} entries, {len(spoken)} different spoken answers, {len(human)} candidate recordings.")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path,required=True)
    args=parser.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    build(args.cache)
