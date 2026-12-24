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
if __name__ == '__main__':
    b = build(sys.argv[1]); print(b.route()[-200:]); print(b.finish())
