#!/usr/bin/env python3
"""Drive the native Orbiter cockpit and compare each burn to a matched coast."""
import argparse
import csv
import json
import math
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
CONFIG = r"""ConfigDir = .\Config\
ScenarioDir = .\Scenarios\
StartPaused = FALSE
AtmosphericWind = FALSE
StabiliseOrbits = FALSE
PropStages = 1
PropStage0 = 1 1 1
PropSubsampling = 1
MenubarMode = 1
InfobarMode = 1
WindowWidth = 1280
WindowHeight = 720
ACTIVE_MODULES
  ImpulsiveBurn
END_MODULES
"""


def click(replay, tick, x, y):
    for offset, event in enumerate(('move', 'left_down', 'left_up')):
        replay.append(f'{tick + offset},pre,ui,{event} {x} {y} -')


def fly(args, name, step, text='', main=False, cancel=False, station=False):
    out = args.output / name
    out.mkdir(parents=True, exist_ok=False)
    (out / 'Orbiter.cfg').write_text(CONFIG)
    (out / 'menu-evidence.enabled').touch()
    replay = ['tick,phase,action,value', '3,pre,key,29', '3,pre,key,62',
              '4,pre,key,-62', '4,pre,key,-29']
    click(replay, 8, 140, 98)  # Ctrl+F4 list, then the registered custom command
    click(replay, 13, 115, 99)
    if text:
        replay.append(f'17,pre,ui,text 0 0 {text}')
    if main:
        click(replay, 19, 211, 124)
    if text:
        click(replay, 25, 192 if cancel else 107, 149)
    (out / 'replay.csv').write_text('\n'.join(replay) + '\n')
    scenario = HERE / 'gimballed-deltaglider.scn'
    if station:
        source = scenario.read_text().replace('  Ship DG', '  Ship ISS').replace('  TARGET DG', '  TARGET ISS')
        scenario = out / 'station.scn'
        scenario.write_text(source)
    command = [args.executable, '--config', out / 'Orbiter.cfg', '--scenario', scenario,
               '--modules', args.modules, '--assets', args.assets, '--data', args.data, '--planets', args.planets,
               '--evidence', out, '--save', out / 'saved.scn', '--replay', out / 'replay.csv', '--frames', '36',
               '--fixed-step', str(step), '--fixed-ui-clock', '--run']
    with (out / 'console.txt').open('w') as log:
        subprocess.run(command, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=120)
    lifecycle = json.loads((out / 'graphics-lifecycle.json').read_text())
    assert lifecycle['successful_presents'] == 36 and lifecycle['context_deleted'], name
    with (out / 'menu-windows.csv').open() as f:
        windows = list(csv.DictReader(f))
    names = {r['name'] for r in windows}
    assert 'ImpulsiveBurn' in names and any('Custom functions' in n for n in names), name
    visible_at_end = any(r['name'] == 'ImpulsiveBurn' and int(r['frame']) == 36 for r in windows)
    assert visible_at_end == (not cancel), name
    with (out / 'cockpit-state.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r['tick']) for r in rows] == list(range(37)), name
    return rows


def unit(vector):
    return [x / math.hypot(*vector) for x in vector]


def check(name, coast, burn, delta_v, main=False):
    # The stock DG stores each gimbal as x/z and y/z. Its two mains are equally rated.
    axis = (0, 0, 1)
    if main:
        left, right = unit((-0.10, 0.075, 1)), unit((0.05, 0.025, 1))
        axis = unit([a + b for a, b in zip(left, right)])
    fired_at = None
    for before, after in zip(coast, burn):
        tick = int(after['tick'])
        difference = [float(after[k]) - float(before[k]) for k in ('vx', 'vy', 'vz')]
        assert after['mass'] == before['mass'] and after['fuel'] == before['fuel'], (name, tick)
        for k in ('wx', 'wy', 'wz'):
            assert abs(float(after[k]) - float(before[k])) < 1e-6, (name, tick, k)
        if fired_at is None and math.hypot(*difference) > 1e-6:
            assert delta_v and 27 <= tick <= 30, (name, tick, difference)
            fired_at = tick
            attitude = coast[tick - 1]
            target = [delta_v * sum(float(attitude[f'm{i}{j}']) * axis[j - 1] for j in (1, 2, 3))
                      for i in (1, 2, 3)]
        if fired_at is not None:
            # The two trajectories experience slightly different gravity after the burn.
            assert math.dist(difference, target) < 0.005, (name, tick, difference, target)
    assert (fired_at is not None) == bool(delta_v), (name, fired_at)
    print(f'{name}: {delta_v:+g} m/s' + (f' on tick {fired_at}' if fired_at else ' throughout'), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('executable', 'assets', 'modules', 'data', 'planets', 'output'):
        parser.add_argument('--' + arg, required=True, type=Path)
    args = parser.parse_args()
    for key, value in vars(args).items():
        setattr(args, key, value.resolve())
    for step, cases in [
        (0.125, [('forward', '0.1', 100, False, False), ('gimballed', '0.1km/s', 100, True, False),
                 ('invalid', '1oops', 0, False, False), ('cancel', '5', 0, False, True)]),
        (0.25, [('reverse-main', '-100m/s', -100, True, False), ('zero', '0', 0, False, False)])]:
        coast = fly(args, f'coast-{step}', step)
        for name, value, delta_v, engines, cancel in cases:
            burn = fly(args, name, step, value, engines, cancel)
            check(name, coast, burn, delta_v, engines)
    coast = fly(args, 'station-coast', 0.125, station=True)
    burn = fly(args, 'station-main', 0.125, '100m/s', main=True, station=True)
    check('station without main engines', coast, burn, 0)


if __name__ == '__main__':
    main()
