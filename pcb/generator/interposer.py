import sys
from pcbtool import *
def build(src):
    W, H = 22.6, 29.6
    b = Board('z-interposer', src, W, H, radius=1.0)
    b.b.GetDesignSettings().m_CopperEdgeClearance = MM(0.25)
    xs, xp, y1 = 4.38, 17.08, 6.0
    row = lambda x, n: (x, y1 + 2.54 * (n - 1))
    b.place('J1', {'1': row(xs, 1), '8': row(xs, 8)}, 'B')
    b.place('J2', {'1': row(xp, 1), '8': row(xp, 8)}, 'B')
    b.place('J3', {'1': row(xs + 2.54, 1), '8': row(xs + 2.54, 8)}, 'F')
    b.place('J4', {'1': row(xp + 2.54, 1), '8': row(xp + 2.54, 8)}, 'F')
    b.place('J5', {'1': (1.14, 1.7), '9': (21.46, 1.7)}, 'F')
    b.place('J6', {'1': (8.76, 27.7), '3': (13.84, 27.7)}, 'F')
    b.place('J7', {'1': (1.14, 27.7), '3': (1.14, 22.62)}, 'F')
    b.place('U1', {'1': (14.28, 6.75), '16': (9.32, 6.75), '8': (14.28, 15.64)}, 'B')
    b.two('C1', 11.8, 17.75, 'W', 'B')
    b.two('R1', 9.7, 19.95, 'E', 'B'); b.two('R4', 13.7, 19.95, 'W', 'B')
    b.two('R2', 9.7, 22.15, 'E', 'B'); b.two('R3', 13.7, 22.15, 'E', 'B')
    for n in range(1, 7): b.link(None or b.fps['J1'].FindPadByNumber(str(n)).GetNetname(), ('J1', n), ('J3', n), 0.5)
    for n in range(1, 9): b.link(b.fps['J2'].FindPadByNumber(str(n)).GetNetname(), ('J2', n), ('J4', n), 1.0)
    b.text('Z INTERPOSER', 11.3, 25.6, 0.8)
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        b.zone('GND', [(0, 0), (W, 0), (W, H), (0, H)], lay, clearance=0.3)
    b.tidy_refs()
    return b
def add_tap(src):
    """Rev F: add the driver step/dir tap J7 to the routed rev E layout, leaving every existing track alone."""
    b = Board.__new__(Board)
    b.name, b.dir = 'z-interposer', src
    b.b = pcbnew.LoadBoard(b.path('kicad_pcb'))
    b.parts = {p['ref']: p for p in json.load(open(b.path('parts.json')))}
    b.net = {n: b.b.FindNet(n) for n in json.load(open(b.path('intended-nets.json')))}
    b.padnet = {(r, p): b.net[n] for n, pins in json.load(open(b.path('intended-nets.json'))).items() for r, p in pins}
    b.fps = {f.GetReference(): f for f in b.b.GetFootprints()}
    ds = b.b.GetDesignSettings(); ds.m_CopperEdgeClearance = MM(0.25); ds.m_MinClearance = MM(0.19)
    nc = ds.m_NetSettings.m_DefaultNetClass
    nc.SetClearance(MM(0.2)); nc.SetTrackWidth(MM(0.25)); nc.SetViaDiameter(MM(0.6)); nc.SetViaDrill(MM(0.3))
    assert 'J7' not in b.fps, 'J7 is already on the board'
    b.place('J7', {'1': (1.14, 27.7), '3': (1.14, 22.62)}, 'F')
    b.track('DRV_DIR', [(6.92, 23.78), (6.92, 24.7), (6.32, 25.3), (3.3, 25.3), (2.76, 24.76), (2.76, 23.2), (2.18, 22.62), (1.14, 22.62)], 0.25)
    b.track('DRV_STEP', [(6.92, 21.24), (5.6, 21.24), (5.6, 24.6), (5.04, 25.16), (1.14, 25.16)], 0.25, pcbnew.B_Cu)
    for s, y in (('DIR', 22.62), ('STP', 26.3), ('GND', 27.7)): b.text(s, 4.0, y, 0.8)
    return b
if __name__ == '__main__':
    if sys.argv[2:] == ['add-tap']:
        print(add_tap(sys.argv[1]).finish())
    else:
        b = build(sys.argv[1]); print(b.route()[-200:]); print(b.finish())
