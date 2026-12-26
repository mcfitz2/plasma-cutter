"""Fake cutter rev A: bench fixture. Every track is placed by hand here, so no autorouter is needed.
Connectors on the left and right edges, ESP32 dev board in the middle with its USB socket at the bottom edge."""
import sys
from pcbtool import *
W, H = 69.5, 62.0
XL, XN, XR, Y1 = 32.0, 34.54, 57.4, 8.0          # socket rows: left, left for a narrow board, right; y of pin 1
row = lambda n: Y1 + 2.54 * (n - 1)
F, B = pcbnew.F_Cu, pcbnew.B_Cu
def build(src):
    b = Board('fake-cutter', src, W, H)
    t = lambda net, *pts, w=0.3, layer=F: b.track(net, list(pts), w, layer)
    def gnd(x, y, vx, vy):                       # ground pad to a via into the back copper
        t('GND', (x, y), (vx, vy)); b.via('GND', vx, vy)
    for ref, x in (('J5', XL), ('J6', XN), ('J7', XR)):
        b.place(ref, {'1': (x, Y1), '19': (x, row(19))})
    for n, net in ((1, '+3V3'), (5, 'DIR'), (6, 'STEP'), (9, 'PWM'), (10, 'TS_SENSE'), (11, 'AOK_DRV'), (14, 'GND'), (19, '+5V')):
        t(net, (XL, row(n)), (XN, row(n)), w=0.4)
    # left edge, top to bottom: Z step and direction in, fake arc voltage out, cutter port
    b.place('J3', {'1': (3.0, row(7)), '3': (3.0, row(5))})
    b.place('J2', {'1': (3.0, row(9)), '2': (3.0, row(10))})
    b.place('J1', {'1': (5.5, 37.0), '4': (5.5, 52.0)})
    # step and direction
    b.two('R2', 27.0, row(5), 'E'); b.two('R1', 27.0, row(6), 'E')
    t('DIR_IN', (3.0, row(5)), b.padpos('R2', 1)); t('DIR', b.padpos('R2', 2), (XL, row(5)))
    t('STEP_IN', (3.0, row(6)), b.padpos('R1', 1)); t('STEP', b.padpos('R1', 2), (XL, row(6)))
    # fake arc voltage: PWM, two filter stages, out to J2
    y = row(9)
    b.two('R3', 27.0, y, 'W'); b.two('R4', 22.6, y, 'W'); b.two('R5', 18.2, y, 'W')
    b.two('C1', 24.8, 25.4, 'N'); b.two('C2', 20.4, 25.4, 'N')
    t('PWM', b.padpos('R3', 1), (XL, y))
    t('FLT1', b.padpos('R3', 2), b.padpos('R4', 1)); t('FLT1', (24.8, y), b.padpos('C1', 1))
    t('FLT2', b.padpos('R4', 2), b.padpos('R5', 1)); t('FLT2', (20.4, y), b.padpos('C2', 1))
    t('ARC_SIG', b.padpos('R5', 2), (3.0, y))
    gnd(*b.padpos('C1', 2), 24.8, 22.7); gnd(*b.padpos('C2', 2), 20.4, 22.7)
    # torch start loop
    y = row(10)
    b.two('R6', 27.0, y, 'W'); b.two('R7', 21.3, 32.6, 'N'); b.two('R8', 18.4, 33.51, 'W'); b.two('D1', 15.5, 32.6, 'S')
    t('TS_SENSE', b.padpos('R6', 1), (XL, y))
    t('TS_A', b.padpos('R6', 2), (13.0, y), (13.0, 37.0), (5.5, 37.0))
    t('TS_A', b.padpos('R7', 2), (21.3, y)); t('TS_A', b.padpos('D1', 1), (15.5, y))
    t('LED_TS_A', b.padpos('R8', 2), b.padpos('D1', 2))
    t('+3V3', b.padpos('R8', 1), b.padpos('R7', 1), (23.0, 33.51)); b.via('+3V3', 23.0, 33.51)
    t('+3V3', (XL, Y1), (23.0, Y1), (23.0, 33.51), w=0.4, layer=B)
    # arc OK: drive line down the left of the socket, two optocouplers back to back across J1 pins 3 and 4
    b.place('U1', {'1': (24.765, 45.77), '4': (15.235, 45.77)}); b.place('U2', {'1': (24.765, 52.27), '4': (15.235, 52.27)})
    b.two('R11', 27.9, 39.0, 'W'); b.two('R9', 27.9, 45.77, 'W'); b.two('R10', 27.9, 52.27, 'W'); b.two('D2', 23.5, 39.0, 'E')
    t('AOK_DRV', (XL, row(11)), (30.0, row(11)), (30.0, 52.27), b.padpos('R10', 1))
    t('AOK_DRV', (30.0, 39.0), b.padpos('R11', 1)); t('AOK_DRV', (30.0, 45.77), b.padpos('R9', 1))
    t('LED_AOK_A', b.padpos('R11', 2), b.padpos('D2', 2))
    t('O1A', b.padpos('R9', 2), b.padpos('U1', 1)); t('O2A', b.padpos('R10', 2), b.padpos('U2', 1))
    gnd(*b.padpos('D2', 1), 20.9, 39.0); gnd(*b.padpos('U1', 2), 27.2, 43.23); gnd(*b.padpos('U2', 2), 27.2, 49.73)
    t('AOK_A', (5.5, 47.0), (13.2, 47.0)); t('AOK_A', b.padpos('U1', 4), (13.2, 45.77), (13.2, 49.73), b.padpos('U2', 3))
    t('AOK_B', (5.5, 52.0), (12.6, 52.0), (12.87, 52.27), b.padpos('U2', 4))
    t('AOK_B', (5.5, 52.0), (11.8, 52.0), (11.8, 43.23), (12.6, 43.23), layer=B); b.via('AOK_B', 12.6, 43.23)
    t('AOK_B', (12.6, 43.23), b.padpos('U1', 3))
    # right edge: optional encoder, status light
    b.place('J4', {'1': (66.0, row(5)), '5': (66.0, row(9))})
    b.two('R13', 61.4, row(8), 'E'); b.two('R14', 61.4, row(9), 'E'); b.two('R12', 61.4, row(11), 'E'); b.two('D3', 62.31, 36.2, 'N')
    for ref, n, a, c in (('R13', 8, 'ENC_A', 'ENC_A_IN'), ('R14', 9, 'ENC_B', 'ENC_B_IN')):
        t(a, (XR, row(n)), b.padpos(ref, 1)); t(c, b.padpos(ref, 2), (66.0, row(n)))
    t('LED_ST', (XR, row(11)), b.padpos('R12', 1)); t('LED_ST_A', b.padpos('R12', 2), b.padpos('D3', 2))
    gnd(*b.padpos('D3', 1), 62.31, 39.2)
    t('+3V3', (XN, Y1), (XN, 6.3), (63.3, 6.3), (63.3, row(6)), (66.0, row(6)), w=0.4)
    t('+5V', (XN, row(19)), (XN, 57.0), (60.2, 57.0), (60.2, row(5)), (66.0, row(5)), w=0.4, layer=B)
    for i, (x, y) in enumerate(((3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5))): b.hole(f'H{i+1}', x, y)
    for lay in (F, B): b.zone('GND', [(0, 0), (W, 0), (W, H), (0, H)], lay)
    b.text('FAKE CUTTER rev A', 45.8, 22.0, 1.2, bold=True); b.text('ESP32 DevKitC', 45.8, 25.0, 0.9); b.text('USB this end', 45.8, 58.6, 0.9)
    b.text('BENCH ONLY', 17.5, 3.4, 1.4, bold=True); b.text('PLASMA CUTTER UNPLUGGED', 21.0, 6.0, 1.0, bold=True)
    b.text('Z IN', 6.6, 15.6, 0.8); b.text('DIR', 6.6, row(5) - 1.0, 0.8); b.text('STEP', 7.0, row(6) - 1.0, 0.8); b.text('GND', 6.6, row(7), 0.8)
    b.text('ARC OUT', 8.0, 26.2, 0.8); b.text('TP1', 6.6, row(9) + 1.1, 0.8); b.text('TP2', 6.6, row(10) + 1.1, 0.8)
    b.text('TO CUTTER BOARD J4', 20.0, 56.4, 0.8)
    for s, y in (('1 TS', 35.8), ('2 TS', 41.0), ('3 OK', 45.6), ('4 OK', 53.5)): b.text(s, 12.4, y, 0.8)
    b.text('TORCH', 15.5, 35.8, 0.8); b.text('ARC OK', 23.5, 41.0, 0.8); b.text('STATUS', 63.0, 41.2, 0.8)
    b.text('ENCODER', 62.0, 14.2, 0.8); b.text('5V 3V3 GND A B', 68.4, row(7), 0.8, rot=90)
    b.tidy_refs()
    return b
if __name__ == '__main__':
    b = build(sys.argv[1]); b.save(); print(b.finish())
