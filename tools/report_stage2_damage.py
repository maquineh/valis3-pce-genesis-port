"""Report actual waterfall attempts separately from loading frames and retries."""
import argparse
import csv
from pathlib import Path


def attempts(path):
    current = None
    previous = None
    for row in csv.reader(path.open()):
        if not row or row[0].startswith('#'):
            continue
        n, colors, x, feet, grounded, camera, hp, scene = map(int, row)
        if scene != 7 or colors <= 10 or not (0 <= x <= 240 and 0 <= hp <= 24
                                              and 0 <= camera <= 2336 and grounded in (0, 1)):
            continue
        if current is None:
            if not (feet == 2496 and hp):
                continue
            current = dict(start=n, initial=hp, hits=[], heals=[])
            previous = hp
        if previous != hp:
            event = (n, x, feet, hp-previous, hp)
            current['hits' if hp < previous else 'heals'].append(event)
        previous = hp
        current.update(end=n, final=hp, feet=feet, x=x)
        if not hp:
            yield current
            current = None
    if current:
        yield current


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('routes', nargs='+', type=Path)
    parser.add_argument('--details', action='store_true')
    args = parser.parse_args()
    for path in args.routes:
        runs = list(attempts(path))
        if not runs:
            parser.error(f'No waterfall spawn in {path}')
        for i, run in enumerate(runs, 1):
            print(path.parent.parent.name, i, run['start'], run['end'],
                  'HP', run['initial'], '->', run['final'], 'hits', len(run['hits']),
                  'heals', len(run['heals']), 'last feet', run['feet'])
            if args.details:
                for event in sorted(run['hits']+run['heals']):
                    print('frame x feet delta HP', *event)
