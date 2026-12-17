"""Prepare the original Deutsch app for static hosting, using only Python's standard library."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import tempfile

import deutsch

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'public'
PARTS = ROOT / 'audio-parts'


def restore_database():
    target = deutsch.APP / 'data/audio.sqlite'
    expected = (PARTS / 'sha256.txt').read_text().strip()
    if target.exists():
        with target.open('rb') as f:
            digest = hashlib.sha256()
            for block in iter(lambda: f.read(1024 * 1024), b''):
                digest.update(block)
        if digest.hexdigest() != expected:
            raise ValueError('Existing audio database differs from the saved parts. Left unchanged.')
        return
    digest = hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        joined = Path(tmp) / 'audio.sqlite'
        with joined.open('wb') as output:
            for part in sorted(PARTS.glob('*.part')):
                data = part.read_bytes()
                digest.update(data)
                output.write(data)
        if digest.hexdigest() != expected:
            raise ValueError('Missing or incorrect audio database parts.')
        joined.rename(target)


def build():
    restore_database()
    public_data = PUBLIC / 'data'
    public_data.mkdir(parents=True, exist_ok=True)
    for name in ('index.html', 'study.js', 'theme.css', 'favicon.ico',
                 'manifest.webmanifest', 'data/course.json'):
        shutil.copyfile(deutsch.APP / name, PUBLIC / name)
    shutil.copytree(deutsch.APP / 'assets', PUBLIC / 'assets', dirs_exist_ok=True)
    (PUBLIC / 'credits.html').write_bytes(deutsch.credits().encode('utf-8'))
    (PUBLIC / 'health').write_bytes(deutsch.HEALTH)
    required = set(re.findall(r'[0-9a-f]{16}', (public_data / 'course.json').read_text(encoding='utf-8')))
    rewrites = json.loads((ROOT / 'vercel.json').read_text())['rewrites']
    ogg_ids = set(rewrites[0]['source'].split('(')[1].rstrip(')').split('|'))
    photos = PUBLIC / 'photos'
    photos.mkdir(exist_ok=True)
    with deutsch.media_connection() as db:
        for key, mime, data in db.execute('SELECT id,mime,data FROM images'):
            if mime != 'image/webp' or not re.fullmatch('[0-9a-f]{16}', key):
                raise ValueError(f'Unexpected image {key}')
            (photos / f'{key}.webp').write_bytes(data)
            required.discard(key)
    recordings = PUBLIC / 'recordings'
    recordings.mkdir(exist_ok=True)
    count = 0
    with deutsch.audio_connection() as db:
        for key, mime, data in db.execute('SELECT id,mime,audio FROM clips'):
            ext = {'audio/mpeg':'mp3', 'audio/ogg':'ogg'}[mime]
            if not re.fullmatch('[0-9a-f]{16}', key) or (key in ogg_ids) != (ext == 'ogg'):
                raise ValueError(f'Check audio rewrites for {key}')
            (recordings / f'{key}.{ext}').write_bytes(data)
            required.discard(key)
            count += 1
    if required:
        raise ValueError(f'{len(required)} media references are missing')
    print(f'Built {count} original recordings. All course references resolved.')


if __name__ == '__main__':
    build()

