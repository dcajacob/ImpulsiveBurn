#!/usr/bin/env python3
"""Package a matched native cockpit build for distribution."""
import argparse
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tarfile
import tempfile

ADDON = Path(__file__).resolve().parents[1]


def package(engine, host, output, stage):
    root = stage / output.name.removesuffix('.tar.gz')
    root.mkdir()
    for file in ('orbiter-production', 'liborbiter_production_boundary.so',
                 'liborbiter_production_vessels.so', 'liborbiter_native_atlantis.so',
                 'native-lua/liblua.so'):
        (root / file).parent.mkdir(exist_ok=True)
        shutil.copy2(engine / file, root / file)
    shutil.copytree(engine / 'NativeModules', root / 'NativeModules')
    for binary in [root / 'orbiter-production', *root.rglob('*.so')]:
        dynamic = subprocess.check_output(['readelf', '-d', binary], text=True)
        match = re.search(r'\((?:RUNPATH|RPATH)\).*?\[(.*?)\]', dynamic)
        if match and any(path.startswith('/') for path in match[1].split(':')):
            # Only the separately built renderer is expected to import the engine by absolute path.
            paths = [('$ORIGIN/' + os.path.relpath(root, binary.parent)) if path == str(engine) else path
                     for path in match[1].split(':')]
            if any(path.startswith('/') for path in paths):
                raise ValueError(f'Unexpected absolute library path in {binary.name}: {paths}')
            script = stage / 'relocate.cmake'
            script.write_text(f'file(RPATH_CHANGE FILE [[{binary}]] OLD_RPATH [[{match[1]}]] NEW_RPATH [[{":".join(paths)}]])\n')
            subprocess.run(['cmake', '-P', script], check=True)
    notices = root / 'notices'
    shutil.copytree(host / 'Tests/Production/Licenses', notices / 'Orbiter-dependencies')
    for source, destination in [
        ('LICENSE', 'Orbiter-LICENSE.txt'), ('Extern/luafilesystem/LICENSE', 'LuaFileSystem-LICENSE.txt'),
        ('Extern/ReferenceMath/amd/asin.c', 'AMD-asin.c'), ('Extern/ReferenceMath/amd/sin.asm', 'AMD-sin.asm'),
        ('Src/Celbody/SPICE/cspice/linux_x64/include/SpiceUsr.h', 'CSPICE-SpiceUsr.h')]:
        shutil.copy2(host / source, notices / destination)
    shutil.copy2(ADDON / 'README.md', root / 'README.md')
    shutil.copy2(ADDON / 'tests/gimballed-deltaglider.scn', root / 'gimballed-deltaglider.scn')
    (root / 'Orbiter.cfg').write_text(runpy.run_path(str(ADDON / 'tests/flight.py'))['CONFIG'])
    with tarfile.open(output, 'x:gz') as archive:
        archive.add(root, arcname=root.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', required=True, type=Path)
    parser.add_argument('--host', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='impulsiveburn-package-') as stage:
        package(args.engine.resolve(), args.host.resolve(), args.output, Path(stage))


if __name__ == '__main__':
    main()
