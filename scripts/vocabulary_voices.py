"""Bundled alternate pronunciations. The model and PyTorch are build-time dependencies."""
from hashlib import sha256
from pronouns_data import pronoun_phrases

SPEAKERS = {"Eva": "eva_k", "Bernd": "bernd_ungerer"}
MODEL_SHA256 = "2e22f38619e1d1da96d963bda5fab6d53843e8837438cb5a45dc376882b0354b"
SAMPLE_RATE = 24000


def voice_phrases(words, noun_categories=()):
    phrases = [w["de"] for w in words]
    phrases.extend(w["plural"] for w in words if w.get("plural"))
    for cat in noun_categories:
        for card in cat["cards"]:
            phrases.append(card["de"])
            if card.get("plural"):
                phrases.append(card["plural"])
    phrases.extend(pronoun_phrases())
    for w in words:
        for forms in w.get("forms", {}).values():
            for _, variants in forms:
                phrases.extend(variants)
        phrases.extend(w.get("nonfinite", {}).values())
    return list(dict.fromkeys(phrases))


def voice_manifest(words, noun_categories=()):
    """Version clip URLs so browsers never replay older audio for a corrected voice."""
    phrases = voice_phrases(words, noun_categories)
    recordings = {}
    for name, speaker in SPEAKERS.items():
        prefix = f"silero:{MODEL_SHA256}:{speaker}:{SAMPLE_RATE}:v1\0"
        recordings[name] = {phrase:sha256((prefix+phrase).encode("utf8")).hexdigest()[:16] for phrase in phrases}
    return recordings


def _to_pcm(name, phrase, samples):
    import numpy as np
    if len(samples) < SAMPLE_RATE * 0.08 or not np.isfinite(samples).all() or np.max(np.abs(samples)) < 0.01:
        raise ValueError(f"Invalid {name} pronunciation for {phrase!r}")
    # Retain the voice's natural dynamics and leave peak headroom for MP3 encoding.
    return np.rint(samples * (30000 / max(1.0, float(np.abs(samples).max())))).astype("<i2").tobytes()


def generate_clips(cache, name, phrases, gpu, batch_size=1):
    import torch

    path = cache / "v3_de.pt"
    if sha256(path.read_bytes()).hexdigest() != MODEL_SHA256:
        raise ValueError("The German Silero model does not match the course model checksum.")
    torch.set_num_threads(3)
    model = torch.package.PackageImporter(str(path)).load_pickle("tts_models", "model")
    speaker = SPEAKERS[name]
    if gpu:
        model.to(torch.device("cuda"))
    if gpu and batch_size > 1:
        model.unpack_q_model()
        model.q_model_unpacked = True
        ordered = sorted(phrases, key=len)
        sp = model.get_speakers(speaker, None)
        def run_batch(chunk):
            seqs, sids = [], []
            for phrase in chunk:
                s, _c, b, r, pt, sid = model.prepare_tts_model_input(phrase + ".", ssml=False, speaker_ids=sp)
                seq, _sd, _dr, _pc = model.model.merge_batch_model(s, b, r, pt)
                seqs.append(seq[0])
                sids.append(sid)
            max_len = max(x.shape[0] for x in seqs)
            seq_b = torch.zeros((len(seqs), max_len), dtype=seqs[0].dtype)
            for idx, seq in enumerate(seqs):
                seq_b[idx, :seq.shape[0]] = seq
            sp_b = torch.cat(sids)
            with torch.inference_mode():
                audio, lens = model.model.tts_model(
                    sequence=seq_b.to("cuda"),
                    speaker_ids=sp_b.to("cuda"),
                    sr=SAMPLE_RATE,
                    symb_durs={},
                    durs_rate=None,
                    pitch_coefs=None,
                    gt_durs=None,
                    gt_pitch=None,
                    device="cuda",
                )
            return audio.cpu().numpy(), lens.cpu().numpy()

        for start in range(0, len(ordered), batch_size):
            chunk = ordered[start:start + batch_size]
            try:
                out, lens = run_batch(chunk)
                for idx, phrase in enumerate(chunk):
                    samples = out[idx, :int(lens[idx])].reshape(-1)
                    yield phrase, _to_pcm(name, phrase, samples)
            except RuntimeError:
                torch.cuda.empty_cache()
                with torch.inference_mode():
                    for phrase in chunk:
                        audio = model.apply_tts(text=phrase + ".", speaker=speaker, sample_rate=SAMPLE_RATE)
                        yield phrase, _to_pcm(name, phrase, audio.detach().cpu().numpy().reshape(-1))
        return

    with torch.inference_mode():
        for phrase in phrases:
            audio = model.apply_tts(text=phrase + ".", speaker=speaker, sample_rate=SAMPLE_RATE)
            samples = audio.detach().cpu().numpy().reshape(-1)
            yield phrase, _to_pcm(name, phrase, samples)
