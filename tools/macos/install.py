"""Install the architecture-matched Orbiter runtime, ImpulsiveBurn and stock data."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
import zipfile
from stock_cache import populate

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='A new installation directory')
    parser.add_argument('--cache', type=Path, default=Path.home() / '.cache/orbiter-stock')
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error('Python 3.11 or newer is required')
    arch = platform.machine()
    runtime = HERE / f'ImpulsiveBurn-runtime-{arch}.tar.gz'
    if sys.platform != 'darwin' or not runtime.is_file():
        parser.error('Use the package matching this Mac and run Python natively')
    if args.destination.exists():
        parser.error('Choose a new installation directory')
    installer = HERE / 'stock-data.pyz'
    with zipfile.ZipFile(installer) as bundle:
        populate(args.cache, json.loads(bundle.read('input-storage.lock.json')))
    subprocess.run([sys.executable, installer, args.destination, '--cache', args.cache,
                    '--package', runtime, '--offline'], check=True)
    subprocess.run([sys.executable, installer, args.destination, '--verify-only'], check=True)
    print('Start the packaged flight with: bash', repr(str(args.destination.resolve() / 'runtime/Fly ImpulsiveBurn.command')))


if __name__ == '__main__':
    main()
