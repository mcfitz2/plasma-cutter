#!/usr/bin/env python3
"""Run KiCad's own electrical rules check (ERC) and design rules check (DRC) on every board.

Needs kicad-cli 8 or newer; KiCad 7's command line cannot run either check.
Any error fails, except the part overlaps listed in ALLOWED_OVERLAPS. Warnings are only counted.

    python3 pcb/kicad_rules.py reports      check the boards and keep the reports in reports/
    python3 pcb/kicad_rules.py --self-test  break copies on purpose and make sure KiCad notices
"""
import json, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BOARDS = ('cutter-board', 'thc-board', 'z-interposer', 'fake-cutter')

# Parts that overlap on purpose. Anything else that overlaps fails.
ALLOWED_OVERLAPS = {
    'thc-board': {frozenset(('J8', 'J9'))},                 # two socket rows; only one is fitted
    'fake-cutter': {frozenset(('J5', 'J6'))},               # the same two socket rows; only one is fitted
    'z-interposer': {frozenset((r, 'J2')) for r in ('R3', 'R4', 'U1')},   # low parts under a header row, soldered first
}


def run(kind, board, out, folder=HERE):
    ext = {'erc': 'kicad_sch', 'drc': 'kicad_pcb'}[kind]
    cmd = ['kicad-cli', {'erc': 'sch', 'drc': 'pcb'}[kind], kind, '--format', 'json', '--severity-all',
           '-o', str(out), str(folder / board / f'{board}.{ext}')]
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


def self_test():
    """Break copies of the cutter board. If KiCad stays quiet, the check is not really running."""
    board, ok = 'cutter-board', True

    def lose_no_connect(s):         # a pin that is neither wired nor marked unused
        i = s.index('(no_connect')
        depth, j = 0, i
        while True:
            depth += {'(': 1, ')': -1}.get(s[j], 0)
            j += 1
            if not depth:
                return s[:i] + s[j:]

    def undriven_supply(s):         # power pins with nothing marked as feeding them
        return s.replace('(pin power_out line', '(pin passive line')

    def short(s):                   # a new track laid straight across two nets
        found = re.findall(r'\(segment \(start ([\d.]+ [\d.]+)\).*?\(layer "F.Cu"\) \(net (\d+)\)', s)
        a, net = found[0]
        b = next(p for p, n in found if n != net)
        return s.rstrip()[:-1] + f'  (segment (start {a}) (end {b}) (width 0.25) (layer "F.Cu") (net {net}))\n)\n'

    for what, kind, ext, edit in (('a pin left hanging', 'erc', 'kicad_sch', lose_no_connect),
                                  ('an undriven supply', 'erc', 'kicad_sch', undriven_supply),
                                  ('a short circuit', 'drc', 'kicad_pcb', short)):
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            shutil.copytree(HERE / board, t / board)
            f = t / board / f'{board}.{ext}'
            before = f.read_text()
            after = edit(before)
            assert after != before, f'{what}: the fault was not planted'
            f.write_text(after)
            hit = sorted({v['type'] for v in run(kind, board, t / 'out.json', t) if v['severity'] == 'error'})
        print(f"{'ok  ' if hit else 'FAIL'} {what}: {', '.join(hit) or 'not noticed'}")
        ok &= bool(hit)
    return ok


def main():
    if '--self-test' in sys.argv:
        sys.exit(0 if self_test() else 1)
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
