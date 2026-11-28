"""Populate Orbiter's stock-data cache from the host's locked release mirror."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def populate(cache, lock):
    cache.mkdir(parents=True, exist_ok=True)
    packages = lock['manifest']['packages']
    base = f"https://github.com/{lock['repository']}/releases/download/{lock['tag']}"
    stock = packages['Orbiter-x64.zip']['mirrored_archive']
    planets = packages['Orbiter2016.zip']
    for name, record, parts in [(stock['name'], stock, [stock]), ('Orbiter2016.zip', planets, planets['parts'])]:
        target = cache / name
        if target.exists():
            if sha256(target) != record['sha256']:
                raise ValueError(f'Cached archive failed its checksum: {target}')
            continue
        with tempfile.TemporaryDirectory(dir=cache) as temp:
            assembled = Path(temp) / 'archive'
            with assembled.open('wb') as output:
                for part in parts:
                    download = Path(temp) / 'part'
                    subprocess.run(['curl', '-fLsS', '--retry', '3', '--output', download,
                                    base + '/' + part['name']], check=True)
                    if download.stat().st_size != part['bytes'] or sha256(download) != part['sha256']:
                        raise ValueError(f"Checksum mismatch for {part['name']}")
                    with download.open('rb') as stream:
                        shutil.copyfileobj(stream, output, 1024 * 1024)
                    download.unlink()
            if sha256(assembled) != record['sha256']:
                raise ValueError(f'Checksum mismatch for assembled {name}')
            assembled.replace(target)
