"""The torch-height-control boards and their bench test fixture, as netlists drawn by ksch.Sch."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from ksch import Sch

R0603 = 'Resistor_SMD:R_0603_1608Metric'
R1206 = 'Resistor_SMD:R_1206_3216Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
LED0603 = 'LED_SMD:LED_0603_1608Metric'
RVAL = {'10k': 'C25804', '8k2': 'C25981', '1k': 'C21190', '100R': 'C22775', '2k2': 'C4190', '47k': 'C25819', '5k1': 'C23186',
        '4k7': 'C23162', '680R': 'C23228', '120R': 'C22787', '0R': 'C21189', '330R': 'C23138', '470R': 'C23179'}
CVAL = {'100n': ('C14663', C0603), '47n': ('C1622', C0603), '1u': ('C15849', C0603),
        '10u': ('C15850', C0805), '22u': ('C45783', C0805)}
# Hand-soldered parts, bought from LCSC. Hole patterns and pin sizes were checked against each maker's drawing.
STRIP = 'C2895846'     # XFCN PZ254V-11-40P, 1x40 pin header strip, cut to length
SOCKET19, SOCKET8 = 'C46595981', 'C46595973'   # XFCN PM254V-11-19-H85 and PM254V-11-08-H85


class B(Sch):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.n = {}

    def ref(self, p):
        while True:
            self.n[p] = self.n.get(p, 0) + 1
            if f'{p}{self.n[p]}' not in self.refs:
                return f'{p}{self.n[p]}'

    def R(self, val, a, b, dnp=False):
        return self.add('Device:R', self.ref('R'), val, {'1': a, '2': b}, R0603, RVAL[val], rot=90, dnp=dnp)

    def R1206(self, val, a, b, lcsc):
        return self.add('Device:R', self.ref('R'), val, {'1': a, '2': b}, R1206, lcsc, rot=90)

    def C(self, val, a, b):
        lcsc, fp = CVAL[val]
        return self.add('Device:C', self.ref('C'), val, {'1': a, '2': b}, fp, lcsc, rot=90)

    def LED(self, name, a, k):
        return self.add('Device:LED', self.ref('D'), name, {'A': a, 'K': k}, LED0603, 'C2286', rot=180)

    def TP(self, ref, name, net):
        return self.add('Connector:TestPoint', ref, name, {'1': net}, 'Connector_PinHeader_2.54mm:PinHeader_1x01_P2.54mm_Vertical', STRIP, hand=True,
                        mpn='One pin snapped off a 2.54 mm header strip')

    def reg33(self, vin, vout, gnd):
        self.add('Regulator_Linear:AMS1117-3.3', self.ref('U'), 'AMS1117-3.3', {'VI': vin, 'VO': vout, 'GND': gnd},
                 'Package_TO_SOT_SMD:SOT-223-3_TabPin2', 'C6186')
        self.C('10u', vin, gnd); self.C('22u', vout, gnd); self.C('100n', vout, gnd)


RJ45 = dict(fp='Connector_RJ:RJ45_Amphenol_RJHSE5380', lcsc='C2683359', hand=True,
            mpn='KH-RJ45-56-8P8C shielded RJ45 jack, no magnetics (Amphenol RJHSE5380 fits too)')


def cutter_board():
    s = B('cutter-board', 'THC cutter board: Pi Pico, isolated arc voltage to RS-485')
    s.column('a', 15, 128); s.column('b', 149, 128); s.column('c', 283, 125)

    s.block('Arc voltage input (ARC SIDE, up to 300 V)', 'a',
            'J1 pin 1 = work lead (+), pin 2 = electrode (-). 500k in each leg, then 8.2k: about 123:1, 300 V reads 2.44 V.')
    s.add('Connector:Screw_Terminal_01x02', 'J1', 'ARC VOLTAGE', {'1': 'ARC_P', '2': 'ARC_N'},
          'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal', 'C8404', hand=True,
          mpn='WJ126V-5.0-02P-14-00A, 2-way 5.0 mm screw terminal, rated 300 V')
    chain = ['ARC_P', 'RP1', 'RP2', 'RP3', 'RP4', 'ARC_DIV']
    for a, b in zip(chain, chain[1:]): s.R1206('100k', a, b, 'C17900')
    s.newrow()
    chain = ['ARC_N', 'RN1', 'RN2', 'RN3', 'RN4', 'GND_ISO']
    for a, b in zip(chain, chain[1:]): s.R1206('100k', a, b, 'C17900')
    s.newrow()
    s.R('8k2', 'ARC_DIV', 'GND_ISO'); s.C('47n', 'ARC_DIV', 'GND_ISO'); s.R('10k', 'ARC_DIV', 'ARC_ADC')
    s.add('Diode:BAV99', 'D1', 'BAV99', {'1': 'GND_ISO', '2': '+3V3_ISO', '3': 'ARC_ADC'},
          'Package_TO_SOT_SMD:SOT-23', 'C2500', mpn='BAV99')
    s.newrow()
    # bench test: a signal generator here stands in for the divided arc voltage; R12 protects the Pico
    s.TP('TP1', 'TEST IN, 0 to 2.5 V', 'ARC_DIV'); s.TP('TP2', 'TEST GND', 'GND_ISO')
    s.end_block()

    s.block('Raspberry Pi Pico (ARC SIDE)', 'a',
            'J2 = Pico pins 1-20, J5 = Pico pins 21-40 (J5 pin n is Pico pin 20+n). Never plug in USB with the cutter powered.')
    row1 = {str(i): None for i in range(1, 21)}
    row1.update({'1': 'PICO_TX', '3': 'GND_ISO', '8': 'GND_ISO', '13': 'GND_ISO', '18': 'GND_ISO'})
    row2 = {str(i): None for i in range(1, 21)}
    row2.update({'3': 'GND_ISO', '8': 'GND_ISO', '11': 'ARC_ADC', '13': 'GND_ISO', '16': '+3V3_ISO', '18': 'GND_ISO', '19': 'VSYS'})
    hdr = dict(fp='Connector_PinHeader_2.54mm:PinHeader_1x20_P2.54mm_Vertical', hand=True, mpn='Raspberry Pi Pico, soldered on (on hand)')
    s.add('Connector_Generic:Conn_01x20', 'J2', 'PICO PINS 1-20', row1, **hdr)
    s.add('Connector_Generic:Conn_01x20', 'J5', 'PICO PINS 21-40', row2, **hdr)
    s.C('100n', 'ARC_ADC', 'GND_ISO')
    s.end_block()

    s.block('Isolation barrier: power and data', 'b',
            'Only U2 and U3 cross. 6 mm or more bare board between sides. 9600 baud. R17 keeps U2 above its minimum load.')
    s.add('Converter_DCDC:TEA1-0505HI', 'U2', 'H0505S-1WR3', {'+Vin': '+5V', '-Vin': 'GND', '+Vout': '+5V_ISO', '-Vout': 'GND_ISO'},
          'Converter_DCDC:Converter_DCDC_muRata_MEJ1SxxxxSC_THT', 'C7500943', hand=True, mpn='H0505S-1WR3 (Murata MEJ1S0505SC fits too)')
    s.C('10u', '+5V', 'GND'); s.C('10u', '+5V_ISO', 'GND_ISO')
    s.add('Device:D_Schottky', 'D2', 'B5819W', {'A': '+5V_ISO', 'K': 'VSYS'}, 'Diode_SMD:D_SOD-123', 'C8598', rot=180)
    s.newrow()
    s.R('330R', '+3V3_ISO', 'OPTO_A')
    s.add('Isolator:LTV-817S', 'U3', 'LTV-817S', {'1': 'OPTO_A', '2': 'PICO_TX', '3': 'GND', '4': 'RS485_DI'},
          'Package_DIP:SMDIP-4_W9.53mm_Clearance8mm', 'C109227', mpn='LTV-817S-TA1-C')
    s.R('470R', '+3V3', 'RS485_DI')
    s.add('Device:R', 'R17', '470R', {'1': '+5V_ISO', '2': 'GND_ISO'}, R0603, 'C23179', rot=90)   # keeps U2 above its 10% minimum load
    s.end_block()

    s.block('Cable side: 3.3 V supply and RS-485 driver', 'b', 'Driver always enabled: this board only sends.')
    s.reg33('+5V', '+3V3', 'GND')
    s.newrow()
    s.add('Interface_UART:SP3485EN', 'U4', 'SP3485EN',
          {'RO': None, '~{RE}': '+3V3', 'DE': '+3V3', 'DI': 'RS485_DI', 'A': 'RS485_A', 'B': 'RS485_B', 'VCC': '+3V3', 'GND': 'GND'},
          'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C8963', mpn='SP3485EN-L/TR')
    s.C('100n', '+3V3', 'GND')
    s.R('1k', '+3V3', 'LED_PWR_A'); s.LED('POWER', 'LED_PWR_A', 'GND')
    s.newrow()
    s.TP('TP3', 'SCOPE: SERIAL DATA', 'RS485_DI'); s.TP('TP4', 'SCOPE GND', 'GND')
    s.end_block()

    s.block('Connectors (cable side)', 'c',
            'Cat5 pairs: 1/2 RS-485, 3/6 arc OK, 4/5 torch start, 7/8 +5 V and ground.')
    s.add('Connector:RJ45_Shielded', 'J3', 'CAT5 TO THC BOARD',
          {'1': 'RS485_A', '2': 'RS485_B', '3': 'AOK_A', '6': 'AOK_B', '4': 'TS_A', '5': 'TS_B', '7': '+5V', '8': 'GND', 'SH': 'SHIELD'}, **RJ45)
    s.R('0R', 'SHIELD', 'GND', dnp=True)
    s.newrow()
    s.add('Connector:Screw_Terminal_01x04', 'J4', 'CUTTER 4-PIN PORT', {'1': 'TS_A', '2': 'TS_B', '3': 'AOK_A', '4': 'AOK_B'},
          'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4_1x04_P5.00mm_Horizontal', 'C2931152', hand=True,
          mpn='WJ126V-5.0-04P-14-00A, 4-way 5.0 mm screw terminal')
    s.flag('+5V', 'GND')
    s.end_block()
    return s


def thc_board():
    s = B('thc-board', 'THC board: ESP32 dev board carrier for module socket 4')
    s.column('a', 15, 128); s.column('b', 149, 128); s.column('c', 283, 125)

    s.block('6-pack module socket 4', 'a',
            'Pin 1 GND, 2 VMot, 3 5 V, 4-11 I/O 1-8, 12 GND. On socket 4, I/O 1-4 are gpio.14, 13, 15, 12.')
    s.add('Connector_Generic:Conn_01x12', 'J1', 'CNC I/O MODULE',
          {'1': 'GND', '2': None, '3': '+5V_MOD', '4': 'FN_ARC_OK', '5': 'FN_THC_EN', '6': 'FN_FAULT', '7': None,
           '8': None, '9': None, '10': None, '11': None, '12': 'GND'},
          'Connector_PinHeader_2.54mm:PinHeader_1x12_P2.54mm_Vertical', lcsc=STRIP, hand=True, mpn='1x12 pin header, cut from a 40-pin strip, on the bottom side')
    s.R('1k', 'ARC_OK_N', 'FN_ARC_OK'); s.R('1k', 'FN_THC_EN', 'THC_EN'); s.R('10k', 'THC_EN', 'GND')
    s.R('1k', 'FAULT', 'FN_FAULT')
    s.flag('+5V_MOD', 'GND')
    s.end_block()

    s.block('Power', 'a', 'D1 stops a USB cable on the dev board from feeding the 6-pack or the Cat5 supply. 3.3 V comes from the dev board.')
    s.add('Device:D_Schottky', 'D1', 'B5819W', {'A': '+5V_MOD', 'K': '+5V_ESP'}, 'Diode_SMD:D_SOD-123', 'C8598', rot=180)
    s.C('10u', '+5V_ESP', 'GND'); s.C('10u', '+3V3', 'GND')
    s.flag('+3V3')
    s.end_block()

    s.block('Cat5 to the cutter board', 'a',
            'Pairs: 1/2 RS-485, 3/6 arc OK, 4/5 torch start, 7/8 +5 V and ground. Terminal numbers are RJ45 pin numbers.')
    s.add('Connector:Screw_Terminal_01x08', 'J2', 'CAT5 TO CUTTER BOARD',
          {'1': 'RS485_A', '2': 'RS485_B', '3': 'AOK_A', '6': 'AOK_B', '4': 'TS_A', '5': 'TS_B', '7': '+5V_CABLE', '8': 'GND'},
          'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MPT-0,5-8-2.54_1x08_P2.54mm_Horizontal', 'C474926', hand=True,
          mpn='KF128-2.54-8P, 8-way 2.54 mm screw terminal; terminal n = RJ45 pin n (wires from the keystone jack)')
    s.add('Device:Polyfuse', 'F1', '500 mA', {'1': '+5V_MOD', '2': '+5V_CABLE'}, 'Fuse:Fuse_Bourns_MF-RHT050', 'C208476', rot=90, hand=True,
          mpn='Bourns MF-R050, radial resettable fuse, 500 mA hold')
    s.add('Connector:Screw_Terminal_01x02', 'J3', 'TORCH START IN', {'1': 'TS_A', '2': 'TS_B'},
          'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MPT-0,5-2-2.54_1x02_P2.54mm_Horizontal', 'C474920', hand=True,
          mpn='KF128-2.54-2P, 2-way 2.54 mm screw terminal (from relay module and E-stop contact)')
    s.end_block()

    s.block('RS-485 receiver', 'b', 'Receive only. R bias holds the line idle when the cable is unplugged.')
    s.add('Interface_UART:SP3485EN', 'U2', 'SP3485EN',
          {'RO': 'RS485_RX', '~{RE}': 'GND', 'DE': 'GND', 'DI': 'GND', 'A': 'RS485_A', 'B': 'RS485_B', 'VCC': '+3V3', 'GND': 'GND'},
          'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C8963', mpn='SP3485EN-L/TR')
    s.C('100n', '+3V3', 'GND')
    s.R('120R', 'RS485_A', 'RS485_B'); s.R('680R', '+3V3', 'RS485_A'); s.R('680R', 'RS485_B', 'GND')
    s.end_block()

    s.block('Arc OK input', 'b',
            'The cutter contact closes a 5 mA loop through U3. ARC_OK_N is low while the arc is on.')
    s.R('680R', '+5V_MOD', 'AOK_A')
    s.add('Isolator:EL817', 'U3', 'ICPL-356', {'1': 'AOK_B', '2': 'GND', '3': 'GND', '4': 'ARC_OK_N'},
          'Package_SO:SO-4_4.4x3.6mm_P2.54mm', 'C42432283', mpn='ICPL-356-50CEAXW')
    s.C('100n', 'AOK_B', 'GND'); s.R('10k', '+3V3', 'ARC_OK_N')
    s.end_block()

    s.block('9-wire cable to the Z interposer', 'b',
            'Series resistors protect the ESP32 if the 6-pack Vcc jumper is ever set to 5 V. SEL is on GPIO18, which stays low through reset.')
    s.add('Connector_Generic:Conn_01x09', 'J4', 'RIBBON',
          {'1': 'GND', '2': 'RB_FN_Z_STEP', '3': 'RB_FN_Z_DIR', '4': 'RB_THC_STEP', '5': 'RB_THC_DIR',
           '6': 'RB_SEL', '7': 'RB_SEL_RB', '8': 'RB_X_STEP', '9': 'RB_Y_STEP'},
          'Connector_PinHeader_2.54mm:PinHeader_1x09_P2.54mm_Vertical', lcsc=STRIP, hand=True, mpn='1x9 pin header, cut from a 40-pin strip')
    s.newrow()
    for a, b in (('RB_FN_Z_STEP', 'FN_Z_STEP'), ('RB_FN_Z_DIR', 'FN_Z_DIR'), ('RB_X_STEP', 'X_STEP'),
                 ('RB_Y_STEP', 'Y_STEP'), ('RB_SEL_RB', 'SEL_RB')):
        s.R('2k2', a, b)
    for a, b in (('THC_STEP', 'RB_THC_STEP'), ('THC_DIR', 'RB_THC_DIR'), ('SEL', 'RB_SEL')):
        s.R('100R', a, b)
    s.R('10k', 'SEL', 'GND')
    s.end_block()

    s.block('ESP32 dev board, 38-pin DevKitC', 'c',
            'Pin order as on the 6-pack own ESP32 socket (WROOM type). Two hole rows per side take 0.9, 1.0 or 1.1 in boards.')
    left = {'1': '+3V3', '2': None, '3': 'ARC_OK_N', '4': 'THC_EN', '5': 'FN_Z_STEP', '6': 'FN_Z_DIR', '7': 'X_STEP',
            '8': 'Y_STEP', '9': 'THC_STEP', '10': 'THC_DIR', '11': 'SEL_RB', '12': None, '13': None, '14': 'GND',
            '15': None, '16': None, '17': None, '18': None, '19': '+5V_ESP'}
    right = {'1': 'GND', '2': None, '3': 'SCL', '4': None, '5': None, '6': 'SDA', '7': 'GND', '8': 'FAULT', '9': 'SEL',
             '10': None, '11': 'LED_ST', '12': 'RS485_RX', '13': None, '14': None, '15': None, '16': None, '17': None,
             '18': None, '19': None}
    skt = dict(fp='Connector_PinSocket_2.54mm:PinSocket_1x19_P2.54mm_Vertical', lcsc=SOCKET19, hand=True, mpn='1x19 socket (fit one row per side)')
    s.add('Connector_Generic:Conn_01x19', 'J8', 'DEVKIT LEFT', left, **skt)
    s.add('Connector_Generic:Conn_01x19', 'J9', 'LEFT, NARROW BOARD', left, **skt)
    s.add('Connector_Generic:Conn_01x19', 'J10', 'DEVKIT RIGHT', right, **skt)
    s.newrow()
    s.R('1k', 'LED_ST', 'LED_ST_A'); s.LED('STATUS', 'LED_ST_A', 'GND')
    s.end_block()

    s.block('Display header', 'c')
    s.add('Connector_Generic:Conn_01x04', 'J6', 'I2C DISPLAY (optional)', {'1': '+3V3', '2': 'GND', '3': 'SDA', '4': 'SCL'},
          'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', lcsc=STRIP, hand=True, mpn='1x4 pin header, cut from a 40-pin strip')
    s.R('4k7', '+3V3', 'SDA'); s.R('4k7', '+3V3', 'SCL')
    s.end_block()
    return s


def z_interposer():
    s = B('z-interposer', 'Z interposer: step/dir switch under the Z driver')
    s.column('a', 15, 128); s.column('b', 149, 128)
    rowA_in = {'1': 'EN', '2': 'MS1', '3': 'MS2', '4': 'MS3_CS', '5': 'RST', '6': 'SLP', '7': 'FN_Z_STEP', '8': 'FN_Z_DIR'}
    rowA_out = dict(rowA_in, **{'7': 'DRV_STEP', '8': 'DRV_DIR'})
    rowB = {'1': 'VMOT', '2': 'GND', '3': 'M_2B', '4': 'M_2A', '5': 'M_1A', '6': 'M_1B', '7': 'VDD', '8': 'GND'}
    pin = dict(fp='Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical', lcsc=STRIP, hand=True, mpn='1x8 pin header, cut from a 40-pin strip, on the bottom side')
    skt = dict(fp='Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical', lcsc=SOCKET8, hand=True, mpn='1x8 socket, on the top side')

    s.block('Down to the 6-pack Z motor socket', 'a', 'Pin numbers follow the 6-pack schematic (J13 signal row, J14 power row).')
    s.add('Connector_Generic:Conn_01x08', 'J1', '6-PACK SIGNAL ROW', rowA_in, **pin)
    s.add('Connector_Generic:Conn_01x08', 'J2', '6-PACK POWER ROW', rowB, **pin)
    s.flag('VMOT', 'VDD', 'GND')
    s.end_block()

    s.block('Up to the Z stepper driver', 'a', 'Everything passes straight through except step and direction.')
    s.add('Connector_Generic:Conn_01x08', 'J3', 'DRIVER SIGNAL ROW', rowA_out, **skt)
    s.add('Connector_Generic:Conn_01x08', 'J4', 'DRIVER POWER ROW', rowB, **skt)
    s.end_block()

    s.block('Step and direction switch', 'b',
            'SEL low (default, pulled down) passes FluidNC. SEL high passes the THC board. Runs from the socket Vdd (3.3 V jumper).')
    s.add('74xx:74LS157', 'U1', '74HC157D',
          {'S': 'SEL', 'I0a': 'FN_Z_STEP', 'I1a': 'THC_STEP', 'Za': 'DRV_STEP', 'I0b': 'FN_Z_DIR', 'I1b': 'THC_DIR',
           'Zb': 'DRV_DIR', 'I0c': 'GND', 'I1c': 'GND', 'Zc': None, 'I0d': 'GND', 'I1d': 'GND', 'Zd': None, 'E': 'GND',
           'VCC': 'VDD', 'GND': 'GND'},
          'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm', 'C5609', mpn='74HC157D,653', hand=True)
    h = dict(fp='Resistor_SMD:R_0805_2012Metric', rot=90, hand=True)
    s.add('Device:C', 'C1', '100n', {'1': 'VDD', '2': 'GND'}, 'Capacitor_SMD:C_0805_2012Metric', 'C49678', rot=90, hand=True, mpn='100 nF 0805')
    s.newrow()
    s.add('Device:R', 'R1', '10k', {'1': 'SEL', '2': 'GND'}, lcsc='C17414', mpn='10k 0805', **h)
    s.add('Device:R', 'R2', '47k', {'1': 'THC_STEP', '2': 'GND'}, lcsc='C17713', mpn='47k 0805', **h)
    s.add('Device:R', 'R3', '47k', {'1': 'THC_DIR', '2': 'GND'}, lcsc='C17713', mpn='47k 0805', **h)
    s.add('Device:R', 'R4', '1k', {'1': 'SEL', '2': 'SEL_RB'}, lcsc='C17513', mpn='1k 0805', **h)
    s.end_block()

    s.block('9-wire cable to the THC board and X/Y step taps', 'b', 'Same pin order as J4 on the THC board. A single row keeps the board clear of the 6-pack capacitors.')
    s.add('Connector_Generic:Conn_01x09', 'J5', 'RIBBON',
          {'1': 'GND', '2': 'FN_Z_STEP', '3': 'FN_Z_DIR', '4': 'THC_STEP', '5': 'THC_DIR', '6': 'SEL',
           '7': 'SEL_RB', '8': 'X_STEP', '9': 'Y_STEP'},
          'Connector_PinHeader_2.54mm:PinHeader_1x09_P2.54mm_Vertical', lcsc=STRIP, hand=True, mpn='1x9 pin header, cut from a 40-pin strip')
    s.add('Connector_Generic:Conn_01x03', 'J6', 'X/Y STEP TAPS', {'1': 'X_STEP', '2': 'Y_STEP', '3': 'GND'},
          'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical', lcsc=STRIP, hand=True, mpn='1x3 pin header, cut from a 40-pin strip')
    # what the driver really gets, after the switch: the fake cutter counts these on the bench
    s.add('Connector_Generic:Conn_01x03', 'J7', 'DRIVER STEP/DIR TAP', {'1': 'GND', '2': 'DRV_STEP', '3': 'DRV_DIR'},
          'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical', lcsc=STRIP, hand=True, mpn='1x3 pin header, cut from a 40-pin strip')
    s.end_block()
    return s


def fake_cutter():
    """Bench fixture that stands in for the plasma cutter. Hand-soldered, in the 0805 parts the interposer already uses."""
    s = B('fake-cutter', 'Fake cutter: bench fixture that stands in for the plasma cutter', date='2026-12-26')
    s.column('a', 15, 128); s.column('b', 149, 128)
    R = {'1k': 'C17513', '10k': 'C17414', '330R': 'C17630'}

    def r(ref, val, a, b):
        s.add('Device:R', ref, val, {'1': a, '2': b}, 'Resistor_SMD:R_0805_2012Metric', R[val], rot=90, hand=True, mpn=f'{val} 0805')

    def c(ref, a, b):
        s.add('Device:C', ref, '100n', {'1': a, '2': b}, 'Capacitor_SMD:C_0805_2012Metric', 'C49678', rot=90, hand=True, mpn='100 nF 0805')

    def led(ref, name, a, k):
        s.add('Device:LED', ref, name, {'A': a, 'K': k}, 'LED_SMD:LED_0805_2012Metric', 'C84256', rot=180, hand=True, mpn='NCD0805R1, red 0805 LED')

    def opto(ref, a, k, col, em):
        s.add('Isolator:LTV-817S', ref, 'LTV-817S', {'1': a, '2': k, '3': em, '4': col},
              'Package_DIP:SMDIP-4_W9.53mm_Clearance8mm', 'C109227', hand=True, mpn='LTV-817S-TA1-C')

    hdr = lambda n: f'Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical'

    s.block('Cutter 4-pin port, faked', 'a',
            'Wire J1 terminal n to cutter board J4 terminal n. BENCH ONLY: the plasma cutter must be unplugged from the cutter board.')
    s.add('Connector:Screw_Terminal_01x04', 'J1', 'TO CUTTER BOARD J4', {'1': 'TS_A', '2': 'GND', '3': 'AOK_A', '4': 'AOK_B'},
          'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-4_1x04_P5.00mm_Horizontal', 'C2931152', hand=True,
          mpn='WJ126V-5.0-04P-14-00A, 4-way 5.0 mm screw terminal')
    s.end_block()

    s.block('Torch start: senses the loop like the cutter does', 'a',
            'A closed loop pulls TS_A low and lights D1 with no help from the firmware, so D1 shows the E-stop opening the loop.')
    r('R6', '1k', 'TS_SENSE', 'TS_A'); r('R7', '10k', '+3V3', 'TS_A'); r('R8', '330R', '+3V3', 'LED_TS_A')
    led('D1', 'TORCH', 'LED_TS_A', 'TS_A')
    s.end_block()

    s.block('Arc OK: closes the loop like a relay contact', 'a',
            'Two optocouplers back to back, so it conducts either way round. The THC board feeds the loop from 5 V.')
    r('R9', '330R', 'AOK_DRV', 'O1A'); r('R10', '330R', 'AOK_DRV', 'O2A')
    opto('U1', 'O1A', 'GND', 'AOK_A', 'AOK_B'); opto('U2', 'O2A', 'GND', 'AOK_B', 'AOK_A')
    s.newrow()
    r('R11', '330R', 'AOK_DRV', 'LED_AOK_A'); led('D2', 'ARC OK', 'LED_AOK_A', 'GND')
    s.end_block()

    s.block('Fake arc voltage', 'a',
            'Filtered PWM into cutter board TP1 (signal) and TP2 (ground). With the 8.2k there, full scale is 2.42 V: reads as 297 V.')
    r('R3', '1k', 'PWM', 'FLT1'); c('C1', 'FLT1', 'GND'); r('R4', '1k', 'FLT1', 'FLT2'); c('C2', 'FLT2', 'GND'); r('R5', '1k', 'FLT2', 'ARC_SIG')
    s.add('Connector_Generic:Conn_01x02', 'J2', 'FAKE ARC VOLTAGE OUT', {'1': 'ARC_SIG', '2': 'GND'}, hdr(2), STRIP, hand=True,
          mpn='1x2 pin header, cut from a 40-pin strip')
    s.end_block()

    s.block('Z step and direction in', 'b', 'From interposer J7, pin 1 to pin 1. Counted to know where the pretend torch is.')
    s.add('Connector_Generic:Conn_01x03', 'J3', 'Z STEP/DIR IN', {'1': 'GND', '2': 'STEP_IN', '3': 'DIR_IN'}, hdr(3), STRIP, hand=True,
          mpn='1x3 pin header, cut from a 40-pin strip')
    r('R1', '1k', 'STEP_IN', 'STEP'); r('R2', '1k', 'DIR_IN', 'DIR')
    s.end_block()

    s.block('Encoder in (optional)', 'b', 'Quadrature A and B, for checking that a motor really turned. The ESP32 pulls both up to 3.3 V.')
    s.add('Connector_Generic:Conn_01x05', 'J4', 'ENCODER (optional)',
          {'1': '+5V', '2': '+3V3', '3': 'GND', '4': 'ENC_A_IN', '5': 'ENC_B_IN'}, hdr(5), STRIP, hand=True,
          mpn='1x5 pin header, cut from a 40-pin strip')
    r('R13', '1k', 'ENC_A', 'ENC_A_IN'); r('R14', '1k', 'ENC_B', 'ENC_B_IN')
    s.end_block()

    s.block('ESP32 dev board, 38-pin DevKitC', 'b',
            'Same pin order and socket rows as the THC board. Powered from its own USB socket, which also carries the commands.')
    left = {str(i): None for i in range(1, 20)}
    left.update({'1': '+3V3', '5': 'DIR', '6': 'STEP', '9': 'PWM', '10': 'TS_SENSE', '11': 'AOK_DRV', '14': 'GND', '19': '+5V'})
    right = {str(i): None for i in range(1, 20)}
    right.update({'1': 'GND', '7': 'GND', '8': 'ENC_A', '9': 'ENC_B', '11': 'LED_ST'})
    skt = dict(fp='Connector_PinSocket_2.54mm:PinSocket_1x19_P2.54mm_Vertical', lcsc=SOCKET19, hand=True, mpn='1x19 socket (fit one row per side)')
    s.add('Connector_Generic:Conn_01x19', 'J5', 'DEVKIT LEFT', left, **skt)
    s.add('Connector_Generic:Conn_01x19', 'J6', 'LEFT, NARROW BOARD', left, **skt)
    s.add('Connector_Generic:Conn_01x19', 'J7', 'DEVKIT RIGHT', right, **skt)
    s.newrow()
    r('R12', '1k', 'LED_ST', 'LED_ST_A'); led('D3', 'STATUS', 'LED_ST_A', 'GND')
    s.flag('+3V3', '+5V', 'GND')
    s.end_block()
    return s


if __name__ == '__main__':
    out = sys.argv[1]
    for f in (cutter_board, thc_board, z_interposer, fake_cutter):
        s = f()
        print(s.name, s.write(f'{out}/{s.name}'), len([p for p in s.parts if not p.ref.startswith('#')]), 'parts', len(s.netpins), 'nets', 'rule findings:', s.erc)
