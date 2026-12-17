"""Prepare offline audio. Requires requests, piper-tts, onnxruntime and lameenc.
Use --human for Commons, then run the regular synthesis pass to fill gaps.
On Windows --gpu can use the CUDA libraries already installed with PyTorch.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
from vocabulary_voices import SPEAKERS, SAMPLE_RATE, generate_clips
from threading import Event

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "app/data"
HEADERS = {"User-Agent": "DeutschStudy/1.0 (offline German pronunciation collection; educational desktop app)"}


def connect():
    con = sqlite3.connect(DATA/"audio.sqlite",timeout=45)
    con.execute("CREATE TABLE IF NOT EXISTS clips (id TEXT PRIMARY KEY, mime TEXT NOT NULL, audio BLOB NOT NULL, credit TEXT NOT NULL)")
    return con


def download_recordings(cache, course):
    from bs4 import BeautifulSoup
    import requests
    sounds = json.loads((cache/"human.json").read_text(encoding="utf8"))
    con = connect()
    complete = {key for key, in con.execute("SELECT id FROM clips WHERE mime='audio/ogg'")}
    wanted = {v["audio"]: (course["audio"][text], v["ogg_url"]) for text,v in sounds.items() if course["audio"][text] not in complete}
    limited = Event()
    def fetch(item):
        if limited.is_set():
            return None
        name, info = item
        key, url = wanted[name]
        try:
            r = requests.get(url,headers=HEADERS,timeout=25)
            if r.status_code == 429:
                limited.set()
                return None
            if r.status_code != 200 or not r.content.startswith(b"OggS"):
                return None
            metadata = info.get("extmetadata",{})
            def field(key):
                value = metadata.get(key,{}).get("value","")
                return BeautifulSoup(value,"html.parser").get_text(" ",strip=True) if "<" in value else value
            credit = dict(file=name,page=info["descriptionurl"],artist=field("Artist"),license=field("LicenseShortName"),url=field("LicenseUrl"))
            if not credit["artist"] or not credit["license"]:
                return None
            return (key,"audio/ogg",r.content,json.dumps(credit,ensure_ascii=False))
        except requests.RequestException:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        names = list(wanted)
        for start in range(0,len(names),25):
            if limited.is_set():
                print("Commons rate limit reached. Retaining completed files; Piper can fill the remaining clips.",flush=True)
                break
            response = requests.get("https://commons.wikimedia.org/w/api.php",params=dict(action="query",format="json",prop="imageinfo",iiprop="url|extmetadata",iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl",titles="|".join("File:"+n for n in names[start:start+25])),headers=HEADERS,timeout=45)
            response.raise_for_status()
            pages = response.json()["query"]["pages"].values()
            items = [(p["title"][5:],p["imageinfo"][0]) for p in pages if "imageinfo" in p and p["title"][5:] in wanted]
            with con:
                con.executemany("INSERT OR REPLACE INTO clips VALUES(?,?,?,?)",(r for r in pool.map(fetch,items) if r))
    print("Human recordings:",con.execute("SELECT count(*) FROM clips WHERE mime='audio/ogg'").fetchone()[0],flush=True)


def batch_speech(voice, phrases, batch_size):
    """Pad short phrases together, then cut each waveform at its own model-predicted endpoint."""
    import numpy as np
    config = voice.config
    scales = np.array([config.noise_scale,config.length_scale,config.noise_w_scale],dtype=np.float32)
    for start in range(0,len(phrases),batch_size):
        texts = phrases[start:start+batch_size]
        ids = []
        for text in texts:
            sentences = voice.phonemize(text)
            if len(sentences) != 1:
                raise ValueError(f"Expected one utterance: {text}")
            ids.append(voice.phonemes_to_ids(sentences[0]))
        sizes = np.array([len(row) for row in ids],dtype=np.int64)
        padded = np.zeros((len(ids),sizes.max()),dtype=np.int64)
        for row,phonemes in enumerate(ids):
            padded[row,:len(phonemes)] = phonemes
        waves, durations = voice.session.run(None,{"input":padded,"input_lengths":sizes,"scales":scales})
        for text,wave,alignment in zip(texts,waves,durations):
            samples = int(alignment.sum()) * config.hop_length
            signal = wave.reshape(-1)[:samples]
            if not signal.size or not np.isfinite(signal).all():
                raise ValueError(f"Invalid waveform: {text}")
            pcm = np.rint(signal * (30000/max(abs(signal).max(),1e-8))).astype("<i2").tobytes()
            yield text,pcm


def load_piper(cache, gpu, batch_size):
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import PiperConfig
    if gpu:
        import torch  # Loads cuDNN and CUDA runtime libraries for ONNX Runtime.
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    providers = [("CUDAExecutionProvider",{"cudnn_conv_algo_search":"HEURISTIC"}),"CPUExecutionProvider"] if gpu else ["CPUExecutionProvider"]
    model_path = cache/"voice.onnx"
    if batch_size > 1:
        import onnx
        from piper.patch_voice_with_alignment import add_alignment_output
        aligned = cache/"voice-aligned.onnx"
        if not aligned.exists():
            model = onnx.load(model_path)
            add_alignment_output(model)
            onnx.save(model,aligned)
        model_path = aligned
    session = ort.InferenceSession(str(model_path),sess_options=options,providers=providers)
    if gpu and "CUDAExecutionProvider" not in session.get_providers():
        raise RuntimeError("CUDA unavailable; use CPU mode")
    return PiperVoice(session=session,config=PiperConfig.from_dict(json.loads((cache/"voice.onnx.json").read_text(encoding="utf8"))))


def synthesize(cache, course, gpu, pilot, shard, shards, batch_size, name="Thorsten"):
    import lameenc
    con = connect()
    done = {key for key, in con.execute("SELECT id FROM clips")}
    # A complete pilot and all vocabulary pronunciations are ready first.
    words = sorted(course["words"], key=lambda w:w["word"] not in course["pilot"])
    phrases = [w["de"] for w in words if not pilot or w["word"] in course["pilot"]]
    phrases.extend(w["plural"] for w in words if w.get("plural") and (not pilot or w["word"] in course["pilot"]))
    if not pilot:
        for cat in course.get("nounCategories",[]):
            for card in cat["cards"]:
                phrases.append(card["de"])
                if card.get("plural"):
                    phrases.append(card["plural"])
        for group in course.get("pronouns",[]):
            for table in group["tables"]:
                for row in table["rows"]:
                    phrases.extend(cell for cell in row["cells"] if cell)
    for w in words:
        if not pilot or w["word"] in course["pilot"]:
            phrases.extend(v for forms in w.get("forms",{}).values() for _,variants in forms for v in variants)
            phrases.extend(w.get("nonfinite",{}).values())
    audio = course["audio"] if name=="Thorsten" else course["voices"][name]
    phrases = [s for s in dict.fromkeys(phrases) if audio[s] not in done and int(audio[s],16)%shards==shard]
    print(f"Preparing {len(phrases)} clips for {name}",flush=True)
    if not phrases:
        con.close()
        return
    if name in SPEAKERS:
        sample_rate = SAMPLE_RATE
        credit = "Silero German v3 · "+name
        clips = generate_clips(cache,name,phrases,gpu,batch_size)
    else:
        voice = load_piper(cache,gpu,batch_size)
        sample_rate = voice.config.sample_rate
        credit = "Piper · Thorsten"
        if batch_size > 1:
            clips = batch_speech(voice,phrases,batch_size)
        else:
            clips = ((text,b"".join(chunk.audio_int16_bytes for chunk in voice.synthesize(text))) for text in phrases)
    batch = []
    for i,(phrase,pcm) in enumerate(clips,1):
        encoder = lameenc.Encoder()
        encoder.set_bit_rate(64)
        encoder.set_in_sample_rate(sample_rate)
        encoder.set_channels(1)
        encoder.set_quality(3)
        if not pcm:
            raise ValueError(f"Empty pronunciation: {phrase}")
        encoded = bytes(encoder.encode(pcm) + encoder.flush())
        batch.append((audio[phrase],"audio/mpeg",encoded,credit))
        if len(batch)>=32 or i==len(phrases):
            with con:
                con.executemany("INSERT OR IGNORE INTO clips VALUES (?,?,?,?)",batch)
            batch.clear()
        if i%500==0:
            print(f"{i}/{len(phrases)}",flush=True)
    con.close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--human",action="store_true")
    parser.add_argument("--gpu",action="store_true")
    parser.add_argument("--pilot",action="store_true")
    parser.add_argument("--shard",type=int,default=0)
    parser.add_argument("--shards",type=int,default=1)
    parser.add_argument("--batch-size",type=int,default=1)
    parser.add_argument("--voice",choices=["Thorsten",*SPEAKERS],default="Thorsten")
    args=parser.parse_args()
    course=json.loads((DATA/"course.json").read_text(encoding="utf8"))
    if args.human:
        download_recordings(args.cache,course)
    else:
        synthesize(args.cache,course,args.gpu,args.pilot,args.shard,args.shards,args.batch_size,args.voice)
