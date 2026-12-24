#!/usr/bin/env python3
"""Run KiCad's own electrical rules check (ERC) and design rules check (DRC) on every board.

Needs kicad-cli 8 or newer; KiCad 7's command line cannot run either check.
Any error fails, except the part overlaps listed in ALLOWED_OVERLAPS. Warnings are only counted.
"""
import json, pathlib, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BOARDS = ('cutter-board', 'thc-board', 'z-interposer')

# Parts that overlap on purpose. Anything else that overlaps fails.
ALLOWED_OVERLAPS = {
    'thc-board': {frozenset(('J8', 'J9'))},                 # two socket rows; only one is fitted
    'z-interposer': {frozenset((r, 'J2')) for r in ('R3', 'R4', 'U1')},   # low parts under a header row, soldered first
}


def run(kind, board, out):
    ext = {'erc': 'kicad_sch', 'drc': 'kicad_pcb'}[kind]
    cmd = ['kicad-cli', {'erc': 'sch', 'drc': 'pcb'}[kind], kind, '--format', 'json', '--severity-all',
           '-o', str(out), str(HERE / board / f'{board}.{ext}')]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or not out.exists():
        sys.exit(f'{board}: kicad-cli {kind} did not run\n{r.stdout}{r.stderr}')
    d = json.loads(out.read_text())
    if kind == 'erc':
        return [v for sheet in d['sheets'] for v in sheet['violations']]
    return d['violations'] + d['unconnected_items']


def refs(v):
    """Reference names in 'Footprint R3' style item descriptions."""
    return frozenset(i['description'].split()[1] for i in v['items'] if i['description'].startswith('Footprint '))


def main():
    outdir = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(tempfile.mkdtemp())
    outdir.mkdir(parents=True, exist_ok=True)
    bad = 0
    for board in BOARDS:
        for kind in ('erc', 'drc'):
            found = run(kind, board, outdir / f'{board}-{kind}.json')
            errors, allowed, warnings = [], 0, {}
            for v in found:
                if v['severity'] != 'error':
                    warnings[v['type']] = warnings.get(v['type'], 0) + 1
                elif v['type'] == 'courtyards_overlap' and refs(v) in ALLOWED_OVERLAPS.get(board, ()):
                    allowed += 1
                else:
                    errors.append(v)
            print(f"{'FAIL' if errors else 'ok  '} {board} {kind.upper()}: {len(errors)} errors, "
                  f'{allowed} intended overlaps, warnings {warnings or "none"}')
            for v in errors:
                print(f"     {v['type']}: {v['description']}")
                for i in v['items']:
                    print(f"         {i['description']} at {i['pos']}")
            bad += len(errors)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
