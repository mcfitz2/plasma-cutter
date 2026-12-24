import sys
from pcbtool import *
# Rev F.  Board frame: X = 6-pack x - 100.5, Y = 162 - 6-pack y.
# Everything stays above the module header, so module socket 5 is free. The board bolts to the
# slot-4 post of the printed 4-module support strip (H1) and to a standoff on the panel (H2).
X0, YT = 100.5, 162.0
def build(src):
    W, H = 44.5, 72.5
    b = Board('thc-board', src, W, H)
    b.b.GetDesignSettings().m_CopperEdgeClearance = MM(0.25)
    b.netclass('PWR', ['+5V_MOD', '+5V_CABLE', '+5V_ESP'], 0.2, 0.6)
    b.netclass('V33', ['+3V3'], 0.2, 0.4)
    b.dsn_classes = b.classes
    yj = YT - 91.44
    b.place('J1', {'1': (30.22, yj), '12': (2.28, yj)}, 'B')
    y1 = 6.77                                  # socket tails straddle the support strip's top wall
    for ref, x in (('J8', 9.4), ('J9', 11.94), ('J10', 34.8)):
        b.place(ref, {'1': (x, y1), '19': (x, y1 + 45.72)})
    # wiring side (right edge)
    b.place('J2', {'1': (40.6, 65.0), '8': (40.6, 47.22)})
    b.place('J3', {'1': (40.6, 39.5), '2': (40.6, 36.96)})
    b.place('J6', {'1': (40.7, 13.0), '4': (40.7, 20.62)})
    # interposer cable (left edge, below the mounting hole)
    b.place('J4', {'1': (2.6, 47.15), '9': (2.6, 67.47)})
    for i, (ref, d) in enumerate((('R10', 'E'), ('R11', 'E'), ('R15', 'W'), ('R16', 'W'), ('R17', 'W'),
                                  ('R14', 'E'), ('R12', 'E'), ('R13', 'E'))):
        b.two(ref, 16.0, 35.0 + 1.9 * i, d)
    b.two('R18', 20.5, 42.6, 'E')
    # power
    b.place('F1', {'1': (7.0, 58.8), '2': (12.1, 60.0)})
    b.two('D1', 17.0, 51.4, 'E'); b.two('C2', 17.0, 54.0, 'E')
    b.two('C1', 16.0, 15.5, 'E')
    # arc OK
    b.place('U3', {'1': (17.2, 58.4), '4': (23.5, 58.4)})
    b.two('C4', 14.2, 63.6, 'E'); b.two('R8', 18.6, 63.6, 'E'); b.two('R9', 23.5, 55.2, 'E')
    # RS-485
    b.place('U2', {'1': (28.4, 57.6), '8': (33.36, 57.6)})
    b.two('C3', 30.9, 55.0, 'E'); b.two('R5', 34.4, 66.6, 'N'); b.two('R6', 32.6, 66.6, 'N'); b.two('R7', 30.8, 66.6, 'N')
    # socket 4 signals
    b.two('R1', 22.6, 66.2, 'S'); b.two('R2', 20.06, 66.2, 'N'); b.two('R4', 17.52, 66.2, 'S'); b.two('R3', 14.0, 66.2, 'E')
    b.two('D2', 27.0, 66.2, 'S'); b.two('R19', 28.9, 66.2, 'S')
    b.two('R20', 30.0, 18.0, 'E'); b.two('R21', 30.0, 15.5, 'E')
    b.hole('H1', 3.8, YT - 120.44, 'MountingHole_3.5mm'); b.hole('H2', 40.7, 3.8)
    b.keepout([(0, 0), (36.0, 0), (36.0, 4.8), (0, 4.8)], 'antenna keep-out, edge')
    b.keepout([(13.5, 0), (33.2, 0), (33.2, 12.0), (13.5, 12.0)], 'antenna keep-out')
    b.zone('GND', [(0, 4.8), (36.0, 4.8), (36.0, 0), (W, 0), (W, H), (0, H)])
    b.text('THC BOARD rev F', 23.0, 22.5, 1.0); b.text('ESP32 DevKitC', 23.0, 25.0, 0.8); b.text('antenna this end', 23.0, 27.0, 0.8)
    b.text('TORCH', 40.1, 32.6, 0.8); b.text('CAT5 1', 40.0, 69.4, 0.8); b.text('8', 40.1, 43.6, 0.8)
    b.text('3V3 GND SDA SCL', 43.5, 16.8, 0.8, rot=90)
    b.tidy_refs()
    return b
if __name__ == '__main__':
    b = build(sys.argv[1]); print(b.route()); print(b.finish())
