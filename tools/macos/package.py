"""Finish the staged Mac runtime and bundle it with its checksum-pinned installer."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from stock_cache import populate, sha256

ADDON = Path(__file__).resolve().parents[2]
HOST = Path.cwd()
OUT = HOST / 'out'
STAGE = OUT / 'package'
ARCH = platform.machine()


def archive(directory, output):
    subprocess.run(['tar', '-czf', output, '-C', directory, '.'], check=True,
                   env={**os.environ, 'COPYFILE_DISABLE': '1'})


def main():
    if sys.platform != 'darwin' or ARCH != os.environ['ORBITER_ARCH']:
        raise ValueError('Build on the target Mac architecture')
    product = f'ImpulsiveBurn-1.0.0-macos-{ARCH}'
    bundle = OUT / product
    bundle.mkdir()
    shutil.copy2(ADDON / 'tests/gimballed-deltaglider.scn', STAGE)
    shutil.copy2(ADDON / 'tools/macos/Fly ImpulsiveBurn.command', STAGE)
    notices = STAGE / 'notices'
    shutil.copytree(HOST / 'Tests/Production/Licenses', notices)
    shutil.copy2(HOST / 'Extern/ReferenceMath/amd/asin.c', notices / 'AMD-asin.c')
    shutil.copy2(OUT / 'cspice/include/SpiceUsr.h', notices / 'CSPICE-SpiceUsr.h')
    shutil.copy2(HOST / 'Extern/luafilesystem/LICENSE', notices / 'LuaFileSystem-LICENSE.txt')
    with (STAGE / 'Orbiter.cfg').open('a') as f:
        f.write('\nACTIVE_MODULES\n  ImpulsiveBurn\nEND_MODULES\n')
    subprocess.run([sys.executable, 'Tests/Production/Packages/native.py', 'manifest',
                    '--destination', STAGE, '--source', os.environ['GITHUB_SHA']], check=True)
    runtime = bundle / f'ImpulsiveBurn-runtime-{ARCH}.tar.gz'
    archive(STAGE, runtime)
    lock = OUT / 'packages.json'
    lock.write_text(json.dumps({runtime.name: dict(source=os.environ['GITHUB_SHA'], platform='macos', sha256=sha256(runtime))}))
    cache = Path(os.environ['RUNNER_TEMP']) / 'stock-cache'
    populate(cache, json.loads((HOST / 'Tests/Production/input-storage.lock.json').read_text()))
    subprocess.run([sys.executable, '-B', 'Utils/StockDataInstaller/build.py', '--cache', cache,
                    '--offline', '--output', bundle / 'stock-data.pyz', '--package-lock', lock], check=True)
    for name in ('stock_cache.py', 'install.py'):
        shutil.copy2(ADDON / 'tools/macos' / name, bundle)
    shutil.copy2(ADDON / 'ImpulsiveBurn ReadMe.txt', bundle)
    (bundle / 'INSTALL.txt').write_text(
        'Use native Python 3.11 or newer on macOS 15. From this directory run:\n\n'
        '  python3 install.py "$HOME/ImpulsiveBurn Orbiter"\n\n'
        'Then fly the sample with:\n\n'
        '  bash "$HOME/ImpulsiveBurn Orbiter/runtime/Fly ImpulsiveBurn.command"\n\n'
        'Press Ctrl+F4 and select ImpulsiveBurn. Stock data downloads are cached in ~/.cache/orbiter-stock.\n'
        'This build uses ad-hoc signing and has no Apple Developer ID notarization.\n')
    dist = ADDON / 'dist'
    dist.mkdir(exist_ok=True)
    subprocess.run(['tar', '-czf', dist / (product + '.tar.gz'), '-C', OUT, product], check=True,
                   env={**os.environ, 'COPYFILE_DISABLE': '1'})


if __name__ == '__main__':
    main()
