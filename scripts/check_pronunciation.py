"""Catch intelligibility regressions that decoding a valid MP3 cannot detect.

Uses a local multilingual faster-whisper base model. Expected words are used
only for scoring, never as a recognition prompt.
"""
import argparse
from difflib import SequenceMatcher
from io import BytesIO
import json
from math import gcd
from pathlib import Path
import re
import sqlite3

import numpy as np
from faster_whisper import WhisperModel
from scipy.signal import resample_poly
import soundfile

DATA = Path(__file__).resolve().parents[1]/"app/data"
SAMPLES = [
    ["das Jahr","die Straße","das Wasser","das Fenster","sprechen","das Mädchen","die Mutter","nicht"],
    ["die Schule","verstehen","der Bahnhof","die Wohnung","schön","suchen","das Buch","fragen"],
    ["die Situation","los","der Unterschied","ziehen","wahrscheinlich","eher","fest","kalt"],
    ["hören","zuerst","die Klasse","völlig","dauern","der Vater","der Euro","um"],
]


def check(model_path, voices):
    model = WhisperModel(str(model_path),device="cpu",compute_type="int8",cpu_threads=4)
    with sqlite3.connect((DATA/"audio.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        for name,keys in voices.items():
            errors = total = 0
            for group in SAMPLES:
                parts = []
                for word in group:
                    row = db.execute("SELECT audio FROM clips WHERE id=?",(keys[word],)).fetchone()
                    if row is None:
                        raise ValueError(f"Missing clip for {name}: {word}")
                    samples,rate = soundfile.read(BytesIO(row[0]),dtype="float32")
                    divisor = gcd(rate,16000)
                    parts.extend([resample_poly(samples,16000//divisor,rate//divisor),np.zeros(5600,dtype="float32")])
                segments,_ = model.transcribe(np.concatenate(parts),language="de",beam_size=3,condition_on_previous_text=False)
                heard = " ".join(segment.text.strip() for segment in segments)
                expected = re.findall(r"\w+"," ".join(group).casefold())
                actual = re.findall(r"\w+",heard.casefold())
                for tag,i,j,k,l in SequenceMatcher(None,expected,actual,autojunk=False).get_opcodes():
                    if tag!="equal":
                        errors+=max(j-i,l-k)
                total+=len(expected)
                print(f"{name}: {heard}")
            print(f"{name}: {errors} word-token differences across {total} expected tokens")
            if errors>total*.15:
                raise ValueError(f"{name} failed the reference transcription check")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--model",type=Path,required=True)
    args=parser.parse_args()
    course=json.loads((DATA/"course.json").read_text(encoding="utf8"))
    check(args.model,course["voices"])
