"""Install and fly the exact distributable archive outside both source and build trees."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
from stock_cache import sha256

ADDON = Path(__file__).resolve().parents[2]
TEMP = Path(os.environ['RUNNER_TEMP'])
ARCH = platform.machine()
TARGET = TEMP / 'ImpulsiveBurn Clean Install'
RECEIPT = ADDON / 'receipts'
RECEIPT.mkdir(exist_ok=True)
bundle = next((ADDON / 'dist').glob('*.tar.gz'))
unpack = TEMP / 'Extracted packages'
unpack.mkdir()
subprocess.run(['tar', '-xzf', bundle, '-C', unpack], check=True)
if TARGET.exists() or TARGET.is_relative_to(ADDON):
    raise ValueError('Expected a fresh external installation')
native_env = {k:v for k,v in os.environ.items() if not k.startswith(('DYLD_', 'QT_PLUGIN_', 'QT_QPA_', 'LD_LIBRARY'))}
subprocess.run([sys.executable, next(unpack.glob('*/install.py')), TARGET, '--cache', TEMP/'stock-cache'],
               cwd=TEMP, env=native_env, check=True)
root = TARGET / 'runtime'
manifest = json.loads((root/'runtime.json').read_text())
files = {p.relative_to(root).as_posix():sha256(p) for p in root.rglob('*')
         if p.is_file() and not p.is_symlink() and p != root/'runtime.json'}
if manifest != {'source':os.environ['GITHUB_SHA'],'files':files}:
    raise ValueError('Installed runtime differs from the packaged inventory')
for binary in [root/'orbiter-production', root/'NativeModules/Plugin/ImpulsiveBurn.so', root/'NativeModules/Graphics/OGLClient.so']:
    if subprocess.check_output(['lipo','-archs',binary],text=True).strip() != ARCH:
        raise ValueError(f'Wrong installed architecture: {binary}')
subprocess.run(['bash',root/'Fly ImpulsiveBurn.command','--frames','12','--fixed-step','0.125'],cwd=TEMP,env=native_env,check=True)
life=json.loads((TARGET/'user/ImpulsiveBurn/graphics-lifecycle.json').read_text())
assert life['successful_presents']==12 and life['context_deleted']
flights = RECEIPT / 'flights'
with (RECEIPT/'flights.txt').open('w') as log:
    subprocess.run([sys.executable, ADDON/'tests/flight.py','--executable',root/'orbiter-production',
                    '--assets',TARGET/'assets','--data',TARGET/'data','--planets',TARGET/'planets',
                    '--modules',root/'NativeModules','--output',flights],cwd=TEMP,
                   env=native_env,check=True,stdout=log,stderr=subprocess.STDOUT)
cases = {p.name:json.loads((p/'graphics-lifecycle.json').read_text()) for p in sorted(flights.iterdir())}
assert len(cases)==16
report = dict(arch=ARCH, macos=platform.mac_ver()[0], host=os.environ['MAC_HOST'], addon=os.environ['GITHUB_SHA'],
              workflow=f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}",
              archive=bundle.name,sha256=sha256(bundle),runtime_files_verified=len(files),sample_launch=life,
              renderer=json.loads((flights/'forward/renderer-info.json').read_text()), flights=cases,
              checks=(RECEIPT/'flights.txt').read_text().splitlines())
(ADDON/'dist'/f'flight-verification-macos-{ARCH}.json').write_text(json.dumps(report,indent=2)+'\n')
