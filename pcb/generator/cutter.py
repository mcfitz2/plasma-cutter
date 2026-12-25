"""Cutter board rev G: both terminal blocks on the left edge, RJ45 alone on the right edge.
The isolation barrier runs the full length of the board: arc side above it, cable side below."""
import pcbnew
import sys
from pcbtool import *
HV = ['ARC_P', 'RP1', 'RP2', 'RP3', 'RP4', 'ARC_N', 'RN1', 'RN2', 'RN3', 'RN4']
W, H, YB = 91.0, 57.0, 25.7                       # YB: centre line of the barrier
HOLES = [(3.5, 3.5), (87.5, 3.5), (3.5, 53.5), (87.5, 53.5)]
def build(src):
    b = Board('cutter-board', src, W, H)
    b.netclass('HV', HV, 1.5, 0.5)
    n = len(b.classes)
    b.netclass('PWR', ['+5V', '+5V_ISO', 'VSYS'], 0.2, 0.5)
    b.dsn_classes = b.classes[n:]
    # left edge: arc input above the barrier, cutter 4-pin port below it
    b.place('J1', {'1': (5.5, 11.0), '2': (5.5, 16.0)})
    b.place('J4', {'1': (5.5, 31.4), '4': (5.5, 46.4)})
    # divider strings, folded side by side: work lead on the top row, torch lead on the second
    for i in range(5):
        b.two(f'R{i+1}', 12.0 + 3.6 * i, 3.9, 'NS'[i % 2]); b.two(f'R{i+6}', 12.5 + 3.6 * i, 10.7, 'NS'[i % 2])
    b.two('R11', 31.6, 7.0, 'S'); b.two('C1', 33.5, 7.0, 'S'); b.two('R12', 36.2, 6.4, 'E')
    # bench test pins, between the strings and the Pico: signal in and its ground, far enough apart for alligator clips
    b.place('TP1', {'1': (29.35, 2.44)}); b.place('TP2', {'1': (30.2, 10.3)})
    # Pico along the top, USB end to the right
    xr, y1, y2 = 81.2, 3.2, 20.98
    b.place('J2', {'1': (xr, y1), '20': (xr - 48.26, y1)})
    b.place('J5', {'1': (xr - 48.26, y2), '20': (xr, y2)})
    b.place('D1', {'3': (55.0, 15.5), '1': (56.88, 16.45)}); b.two('C2', 61.0, 16.2, 'S')
    b.two('D2', 74.5, 16.2, 'W')
    # barrier
    b.place('U2', {'1': (14.2, YB + 6.35), '7': (14.2, YB - 8.89)})
    for pad in b.fps['U2'].Pads():              # slimmer pads on the two pins that face each other: 6.0 mm of bare board
        if pad.GetNumber() in ('2', '5'):
            pad.SetShape(pcbnew.PAD_SHAPE_OVAL); pad.SetSize(VECTOR2I(MM(1.6), MM(2.2)))
    b.place('U3', {'1': (29.27, YB - 4.765), '4': (29.27, YB + 4.765)})
    b.two('C4', 23.2, 18.6, 'N'); b.two('R17', 25.3, 17.2, 'N'); b.two('R13', 28.6, 17.4, 'W')
    # cable side
    b.two('C3', 23.2, 31.6, 'S'); b.two('R14', 29.3, 34.0, 'W')
    b.place('U1', {'1': (36.6, 33.0), '3': (36.6, 37.6)})
    b.two('C5', 38.0, 42.0, 'E'); b.two('C6', 38.0, 44.8, 'E'); b.two('C7', 43.2, 42.0, 'E')
    b.place('U4', {'1': (51.0, 33.6), '8': (55.96, 33.6)})
    b.two('C8', 53.5, 40.6, 'E'); b.two('R15', 61.0, 34.4, 'S'); b.two('D3', 61.0, 38.6, 'S'); b.two('R16', 72.0, 50.5, 'E')
    b.place('TP3', {'1': (46.8, 37.6)}); b.place('TP4', {'1': (46.8, 43.4)})      # scope: serial data after the optocoupler
    b.place('J3', {'1': (83.0, 35.9), '8': (81.22, 43.01)})
    for i, (x, y) in enumerate(HOLES): b.hole(f'H{i+1}', x, y)
    # high-voltage strings, wired by hand so nothing else comes near them
    b.track('ARC_P', [b.padpos('J1', 1), (7.0, 11.0), b.padpos('R1', 1)], 0.5)
    b.track('ARC_N', [b.padpos('J1', 2), (9.86, 16.0), b.padpos('R6', 1)], 0.5)
    for s, k in (('RP', 1), ('RN', 6)):
        for i in range(4): b.track(f'{s}{i+1}', [b.padpos(f'R{k+i}', 2), b.padpos(f'R{k+i+1}', 1)], 0.5)
    xd, yd = b.padpos('R5', 2); x11, y11 = b.padpos('R11', 1)
    b.track('ARC_DIV', [(xd, yd), b.padpos('TP1', 1), (x11 - 0.4, yd), (x11, yd + 0.4), (x11, y11)], 0.35)
    b.link('ARC_DIV', ('R11', 1), ('C1', 1), 0.35); b.link('ARC_DIV', ('C1', 1), ('R12', 1), 0.35)
    b.link('GND_ISO', ('R11', 2), ('C1', 2), 0.35); b.track('GND_ISO', [b.padpos('R10', 2), b.padpos('TP2', 1), b.padpos('R11', 2)], 0.35)
    # measured voltage: straight under the Pico to pin 31 (ADC0)
    x12, y12 = b.padpos('R12', 2); xa, ya = b.padpos('J5', 11); x3, y3 = b.padpos('D1', 3)
    b.track('ARC_ADC', [(x12, y12), (x12 + 0.6, y12), (x12 + 0.6 + y3 - y12, y3), (x3, y3), (x3, ya - (xa - x3)), (xa, ya)], 0.3)
    b.router_keepouts = [[(8.0, 0.8), (28.2, 0.8), (28.2, 14.6), (11.6, 14.6), (11.6, 17.6), (8.0, 17.6)]]
    b.keepout([(0, 19.0), (11.0, 19.0), (11.0, YB - 3.0), (W, YB - 3.0), (W, YB + 3.0), (0, YB + 3.0)], 'isolation barrier')
    b.zone('GND_ISO', [(31.0, 0), (W, 0), (W, YB - 3.1), (12.2, YB - 3.1), (12.2, 18.6), (15.6, 15.2), (31.0, 15.2)])
    b.zone('GND', [(0, YB + 3.1), (W, YB + 3.1), (W, H), (0, H)])
    b.text('ARC SIDE: up to 300 V', 56.5, 9.5, 1.2, bold=True); b.text('CABLE SIDE', 56, 54.6, 1.2, bold=True)
    b.text('ARC 300 V', 5.8, 20.6, 0.9); b.text('+ work', 8.4, 6.4, 0.8)
    b.text('THC CUTTER BOARD G', 25, 54.6, 1.0); b.text('USB: cutter unplugged only', 56.5, 12.0, 0.8)
    b.text('TEST', 29.4, 6.9, 0.8, rot=90); b.text('GND', 30.2, 13.6, 0.8); b.text('DATA', 46.8, 39.9, 0.8); b.text('GND', 49.6, 43.4, 0.8)
    b.text('TS', 12.4, 34.0, 0.8, rot=90); b.text('OK', 12.4, 44.0, 0.8, rot=90)
    for x1, x2 in ((0.6, 11.0), (22.2, 25.0), (31.2, W - 0.6)): b.seg(pcbnew.F_SilkS, x1, YB, x2, YB, 0.3)
    b.text('TEST POINTS: CUTTER UNPLUGGED ONLY', 31, 50.2, 1.0, bold=True)
    b.tidy_refs()
    b.fps['TP1'].Reference().SetPosition(V(29.4, 4.6)); b.fps['TP2'].Reference().SetPosition(V(30.2, 12.4))
    return b
if __name__ == '__main__':
    b = build(sys.argv[1]); print(b.route(60)); print(b.finish())
