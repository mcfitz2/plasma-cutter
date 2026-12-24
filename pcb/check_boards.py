#!/usr/bin/env python3
"""Checks for things KiCad's own rules don't know about this project.

Needs KiCad 7 with its Python module, and shapely (Ubuntu 24.04: apt install kicad python3-shapely).

    python3 pcb/check_boards.py              check the three boards
    python3 pcb/check_boards.py --self-test  break copies on purpose and make sure each check notices
"""
import collections, csv, json, pathlib, re, shutil, subprocess, sys, tempfile

import pcbnew
from shapely.geometry import LineString, Point, Polygon

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'generator'))
from kicad_rules import ALLOWED_OVERLAPS, BOARDS
from sx import find, first, parse

mm = pcbnew.ToMM
measured = []                   # distances to show in the log

# Cutter board, arc side of the isolation barrier: up to about 300 V from the cable side.
ARC_STRING = {'ARC_P', 'ARC_N'} | {f'R{s}{i}' for s in 'PN' for i in range(1, 5)}
ARC_SIDE = ARC_STRING | {'ARC_DIV', 'ARC_ADC', 'GND_ISO', '+5V_ISO', '+3V3_ISO', 'VSYS', 'PICO_TX', 'OPTO_A'}
CABLE_SIDE = {'GND', '+5V', '+3V3', 'RS485_A', 'RS485_B', 'RS485_DI', 'AOK_A', 'AOK_B', 'TS_A', 'TS_B', 'LED_PWR_A', 'SHIELD'}
BRIDGES = {'U2', 'U3'}          # isolated supply and optocoupler, the only parts allowed on both sides
MIN_BARRIER = 6.0               # mm between any copper on one side and any copper on the other
MIN_ARC_STRING = 1.5            # mm between the 300 V resistor strings and other arc-side copper

# JLCPCB two-layer limits, with some margin
MIN_TRACK, MIN_DRILL, MIN_RING, MAX_SIZE = 0.15, 0.3, 0.13, 100.0


def polygons(shape):
    for i in range(shape.OutlineCount()):
        o = shape.Outline(i)
        pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        if len(pts) > 2:
            yield Polygon(pts).buffer(0)


def copper(board):
    """Every piece of copper: (layer, net, label, shape)."""
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        for f in board.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(layer) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                    s = pcbnew.SHAPE_POLY_SET()
                    p.TransformShapeToPolygon(s, layer, 0, 2000)
                    for g in polygons(s):
                        yield layer, p.GetNetname(), f'{f.GetReference()} pad {p.GetNumber()}', g
        for t in board.GetTracks():
            if t.IsOnLayer(layer):
                a, b = ((mm(e.x), mm(e.y)) for e in (t.GetStart(), t.GetEnd()))
                line = Point(a) if a == b else LineString((a, b))
                yield layer, t.GetNetname(), 'track' if a != b else 'via', line.buffer(mm(t.GetWidth()) / 2, 32)
        for z in board.Zones():
            if not z.GetIsRuleArea() and z.IsOnLayer(layer):
                for g in polygons(z.GetFilledPolysList(layer)):
                    yield layer, z.GetNetname(), 'copper area', g


def closest(a, b):
    return min(((x[3].distance(y[3]), f'{x[2]} [{x[1]}]', f'{y[2]} [{y[1]}]') for x in a for y in b), default=(999, '', ''))


def wanted_nets(d, name):
    j = json.loads((d / name / f'{name}.intended-nets.json').read_text())
    return {n: {tuple(p) for p in pins if p[0][0] != '#'} for n, pins in j.items()}


def check_schematic(d, name):
    """The schematic connects exactly the pins on the connection list."""
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '-o', f'{t}/n.net', str(d / name / f'{name}.kicad_sch')],
                       check=True, capture_output=True)
        doc = parse(open(f'{t}/n.net').read())
    got = {}
    for n in find(first(doc, 'nets'), 'net'):
        net = first(n, 'name')[1].lstrip('/')
        if not net.startswith('unconnected-'):
            got[net] = {(first(x, 'ref')[1], first(x, 'pin')[1]) for x in find(n, 'node')}
    want = wanted_nets(d, name)
    return [f'net {n}: schematic {sorted(got.get(n, []))}, list {sorted(want.get(n, []))}'
            for n in sorted(set(got) | set(want)) if got.get(n) != want.get(n)]


def check_layout(d, name, board):
    """The board connects exactly the pins on the connection list, with nothing left unrouted."""
    want = {p: n for n, pins in wanted_nets(d, name).items() for p in pins}
    got, bad = {}, []
    for f in board.GetFootprints():
        for p in f.Pads():
            if p.GetNetname():
                got[(f.GetReference(), p.GetNumber())] = p.GetNetname()
    bad += [f'{k[0]} pin {k[1]}: board {got.get(k)}, list {want.get(k)}' for k in sorted(set(got) | set(want)) if got.get(k) != want.get(k)]
    board.BuildConnectivity()
    n = board.GetConnectivity().GetUnconnectedCount(False)
    return bad + ([f'{n} unrouted connections'] if n else [])


def check_parts(d, name, board):
    """Board, parts list and bill of materials agree, and JLCPCB's parts all have an order number."""
    bad = []
    on_board = {f.GetReference(): f.GetFPIDAsString() for f in board.GetFootprints() if not re.fullmatch(r'H\d+', f.GetReference())}
    listed = {p['ref']: p['fp'] for p in json.loads((d / name / f'{name}.parts.json').read_text())}
    bad += [f'{r}: board {on_board.get(r)}, parts list {listed.get(r)}' for r in sorted(set(on_board) | set(listed)) if on_board.get(r) != listed.get(r)]
    bom = collections.Counter()
    for row in csv.DictReader(open(d / name / f'{name}-bom.csv')):
        bom.update(row['Designator'].split(','))
        if row['Assembly'] == 'JLCPCB SMT' and not re.fullmatch(r'C\d+', row['LCSC']):
            bad.append(f"{row['Designator']}: JLCPCB places it, but it has no order number")
    bad += [f'{r}: listed {bom[r]} times in the bill of materials' for r in sorted(set(bom) | set(listed)) if bom[r] != 1 or r not in listed]
    return bad


def check_generated(d, name, fresh):
    """The connection list, parts list and bill of materials are what generator/boards.py produces."""
    return [f'{name}{e} differs from what generator/boards.py writes' for e in ('.intended-nets.json', '.parts.json', '-bom.csv')
            if (d / name / f'{name}{e}').read_text().split() != (fresh / name / f'{name}{e}').read_text().split()]


def check_factory(d, name, board):
    """Within JLCPCB's cheapest two-layer limits."""
    bad = []
    box = board.GetBoardEdgesBoundingBox()
    if max(mm(box.GetWidth()), mm(box.GetHeight())) > MAX_SIZE + 0.2:
        bad.append(f'board is larger than {MAX_SIZE:.0f} mm')
    if board.GetCopperLayerCount() != 2:
        bad.append('board is not two layers')
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            drill, ring = mm(t.GetDrillValue()), mm(t.GetWidth() - t.GetDrillValue()) / 2
            if drill < MIN_DRILL - 1e-6 or ring < MIN_RING:
                bad.append(f'via on {t.GetNetname()}: {drill} mm hole, {ring} mm ring')
        elif mm(t.GetWidth()) < MIN_TRACK - 1e-6:
            bad.append(f'track on {t.GetNetname()} is {mm(t.GetWidth())} mm wide')
    return bad


def check_drc(d, name, board):
    """KiCad 7's design rules, using the clearances saved in the project."""
    with tempfile.TemporaryDirectory() as t:
        for e in ('kicad_pcb', 'kicad_pro'):
            shutil.copy(d / name / f'{name}.{e}', t)
        b = pcbnew.LoadBoard(f'{t}/{name}.kicad_pcb')
        b.BuildConnectivity()
        pcbnew.WriteDRCReport(b, f'{t}/drc.txt', pcbnew.EDA_UNITS_MILLIMETRES, True)
        text = open(f'{t}/drc.txt').read()
    if '** Found' not in text:
        return ['no report was written']
    bad = []
    for block in re.split(r'^(?=\[)', text, flags=re.M)[1:]:
        kind = block[1:block.index(']')]
        if kind.startswith(('silk', 'lib_footprint')):
            continue
        if kind == 'courtyards_overlap' and frozenset(re.findall(r'\): Footprint (\S+)', block)) in ALLOWED_OVERLAPS.get(name, ()):
            continue
        bad.append(' '.join(block.split('**')[0].split()))
    return bad


def check_isolation(d, name, board):
    """Cutter board: only U2 and U3 touch both sides, and the copper stays apart."""
    bad = []
    nets = {str(n) for n in board.GetNetsByName().keys()} - {''}
    bad += [f'net {n} is not assigned to a side of the barrier in check_boards.py' for n in sorted(nets - ARC_SIDE - CABLE_SIDE)]
    for f in board.GetFootprints():
        on = {p.GetNetname() for p in f.Pads()} - {''}
        if on & ARC_SIDE and on & CABLE_SIDE and f.GetReference() not in BRIDGES:
            bad.append(f'{f.GetReference()} connects to both sides of the barrier')
    cu = list(copper(board))
    gap, a, c = closest([x for x in cu if x[1] in ARC_SIDE], [x for x in cu if x[1] not in ARC_SIDE and x[1]])
    measured.append(f'isolation gap {gap:.2f} mm, {a} to {c}')
    if gap < MIN_BARRIER:
        bad.append(f'isolation gap is {gap:.2f} mm, needs {MIN_BARRIER} mm: {a} to {c}')
    # RP4 and RN4 end at the 10k divider, where their resistors sit next to low-voltage copper by design
    gap = min((closest([x for x in cu if x[0] == l and x[1] in ARC_STRING - {'RP4', 'RN4'}],
                       [x for x in cu if x[0] == l and x[1] and x[1] not in ARC_STRING]) for l in (pcbnew.F_Cu, pcbnew.B_Cu)))
    measured.append(f'300 V resistor strings {gap[0]:.2f} mm from other copper, {gap[1]} to {gap[2]}')
    if gap[0] < MIN_ARC_STRING:
        bad.append(f'300 V copper is {gap[0]:.2f} mm from {gap[2]}, needs {MIN_ARC_STRING} mm')
    return bad


def generate():
    t = pathlib.Path(tempfile.mkdtemp())
    subprocess.run([sys.executable, str(HERE / 'generator' / 'boards.py'), str(t)], check=True, capture_output=True)
    return t


def check(d, name, fresh):
    board = pcbnew.LoadBoard(str(d / name / f'{name}.kicad_pcb'))
    out = {'schematic wiring': check_schematic(d, name), 'layout wiring': check_layout(d, name, board),
           'parts lists': check_parts(d, name, board), 'matches generator': check_generated(d, name, fresh),
           'factory limits': check_factory(d, name, board), 'design rules': check_drc(d, name, board)}
    if name == 'cutter-board':
        out['isolation'] = check_isolation(d, name, board)
    return out


def self_test(fresh):
    """Break copies of the cutter board in known ways. A check that stays quiet is itself broken."""
    name, ok = 'cutter-board', True

    def track(b, net, x1, y1, x2, y2):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x1), pcbnew.FromMM(y1))); t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x2), pcbnew.FromMM(y2)))
        t.SetWidth(pcbnew.FromMM(0.25)); t.SetLayer(pcbnew.F_Cu); t.SetNet(b.FindNet(net)); b.Add(t)

    def into_gap(b): track(b, 'GND', 160, 128.9, 160, 126.0)          # cable-side ground creeps into the barrier
    def near_string(b): track(b, 'GND_ISO', 112.0, 107.2, 128.0, 107.2)      # low-voltage track between the strings
    def wrong_net(b): next(p for p in b.FindFootprintByReference('U3').Pads() if p.GetNumber() == '4').SetNet(b.FindNet('GND'))
    def cut(b): b.Remove(next(t for t in b.GetTracks() if t.GetNetname() == 'ARC_ADC'))
    def thin(b): next(t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK').SetWidth(pcbnew.FromMM(0.1))
    def wrong_part(b): b.FindFootprintByReference('R1').SetReference('R99')

    def in_files(old, new, *ext):
        def edit(d):
            for e in ext:
                p = d / name / f'{name}{e}'; s = p.read_text(); assert old in s; p.write_text(s.replace(old, new, 1))
        return edit

    cases = [('copper in the isolation gap', 'isolation', into_gap), ('copper by the 300 V strings', 'isolation', near_string),
             ('a pin on the wrong net', 'layout wiring', wrong_net), ('a missing track', 'layout wiring', cut),
             ('a track too thin to make', 'factory limits', thin), ('a renamed part', 'parts lists', wrong_part),
             ('a renamed schematic label', 'schematic wiring', in_files('(label "RS485_A"', '(label "RS485_X"', '.kicad_sch')),
             ('a lost order number', 'parts lists', in_files('C109227', '', '-bom.csv')),
             ('a hand-edited value', 'matches generator', in_files('330R', '33R', '-bom.csv'))]
    for what, expect, edit in cases:
        with tempfile.TemporaryDirectory() as t:
            d = pathlib.Path(t)
            shutil.copytree(HERE / name, d / name)
            if edit.__name__ == 'edit':
                edit(d)
            else:
                f = str(d / name / f'{name}.kicad_pcb'); b = pcbnew.LoadBoard(f); edit(b); pcbnew.SaveBoard(f, b)
            hit = check(d, name, fresh)[expect]
        print(f"{'ok  ' if hit else 'FAIL'} {what}: {hit[0][:110] if hit else 'not noticed by ' + expect}")
        ok &= bool(hit)
    return ok


def main():
    fresh = generate()
    if '--self-test' in sys.argv:
        sys.exit(0 if self_test(fresh) else 1)
    failed = False
    for name in BOARDS:
        print(name)
        for what, bad in check(HERE, name, fresh).items():
            print(f"  {'FAIL' if bad else 'ok  '} {what}")
            for b in bad:
                print(f'       {b}')
            failed |= bool(bad)
    print(*measured, sep='\n')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
