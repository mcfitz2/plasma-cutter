(Test program: 50 mm square with a 12 mm hole, about 60 x 60 mm of sheet)
(Used by the firmware tests. Speeds, heights and pierce time are placeholders,)
(not a cut chart. Kerf width is not compensated.)
(Before running: home, then set X and Y zero at the lower left of the sheet)
G21 G90 G94 G17 G54
G91 G0 Z5
G90

(--- hole, cut first ---)
G0 X30 Y30
G91 G38.2 Z-60 F300
G90
G53 G0 Z#5063            (back to where the switch closed, not where Z stopped)
G10 L20 P1 Z-1.0         (minus the switch travel: the sheet is now Z0)
G0 Z3.8
G0 X30 Y30               (probing leaves X and Y on the step grid: set them again)
M3 S1000                 (torch on, waits for arc OK)
G4 P0.4
G1 Z1.5 F2000
G1 X36 Y30 F1500
G3 X36 Y30 I-6 J0
M5
G0 Z20

(--- outline ---)
G0 X0 Y5
G91 G38.2 Z-60 F300
G90
G53 G0 Z#5063
G10 L20 P1 Z-1.0
G0 Z3.8
G0 X0 Y5
M3 S1000
G4 P0.4
G1 Z1.5 F2000
G1 X5 Y5 F3000
M62 P0                   (height control on)
G1 X5 Y55
G1 X55 Y55
G1 X55 Y5
G1 X5 Y5
M5
M63 P0                   (height control off)
G0 Z20
M30
