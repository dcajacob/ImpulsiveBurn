"""Verify stock Windows Orbiter UI flights captured by FlightDriver.cpp."""
import argparse
import csv
import math
from pathlib import Path


def rows(folder):
    with (folder / 'flight-measurements.csv').open() as stream:
        return {(int(r['frame']), r['vessel']): r for r in csv.DictReader(stream)}


def unit(v):
    return [x / math.hypot(*v) for x in v]


def verify(folder, baseline, speed, main=False):
    samples = rows(folder)
    before = rows(baseline)
    assert len(samples) >= 110 and samples.keys() == before.keys(), folder
    axis = (0, 0, 1)
    if main:
        left, right = unit((-0.1, 0.075, 1)), unit((0.05, 0.025, 1))
        axis = unit([x + y for x, y in zip(left, right)])
    active_at = None
    paused = folder.name.startswith('paused-')
    peak_error = 0.0
    assert float(samples[(55, 'DG')]['t']) > float(samples[(2, 'DG')]['t']) + 3, folder
    if paused:
        assert all(samples[(i, 'DG')]['paused'] == '1' for i in range(31, 46))
        assert samples[(52, 'DG')]['paused'] == '0'
    if folder.name == 'paused-focus':
        assert samples[(40, 'DG')]['focus'] == 'ISS' and samples[(45, 'DG')]['focus'] == 'DG'
    for (frame, vessel), r in samples.items():
        ref = before[frame, vessel]
        dv = [float(r[k]) - float(ref[k]) for k in ('vx', 'vy', 'vz')]
        assert ref['t'] == r['t'] and ref['fuel'] == r['fuel'], (folder, frame)
        assert all(abs(float(r[k]) - float(ref[k])) < 1e-6 for k in ('wx','wy','wz')), (folder, frame)
        if speed and vessel == 'DG' and active_at is None and math.hypot(*dv) > 0.1:
            active_at = frame
            assert (47 <= frame <= 50 if paused else 34 <= frame <= 38), (folder, frame)
            previous = before[frame - 1, vessel]
            expected = [speed * sum(float(previous[f'm{i}{j}']) * axis[j-1] for j in (1, 2, 3)) for i in (1, 2, 3)]
        error = math.dist(dv, expected) if vessel == 'DG' and active_at is not None else math.hypot(*dv)
        peak_error = max(peak_error, error)
        assert error < 0.005, (folder, frame, vessel, dv, error)
    assert bool(speed) == bool(active_at), (folder, speed, active_at)
    print(f'{folder.name}: {speed:+g} m/s, maximum error {peak_error:.6g} m/s')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path)
    root = parser.parse_args().results
    for case, coast, speed, main_axis in [
        ('axis','coast',100,False), ('main','coast',100,True), ('reverse','coast',-100,True),
        ('paused-hold','paused-coast',100,False), ('paused-cancel','paused-coast',0,False),
        ('paused-focus','paused-focus-coast',0,False)]:
        verify(root / case, root / coast, speed, main_axis)


if __name__ == '__main__':
    main()
