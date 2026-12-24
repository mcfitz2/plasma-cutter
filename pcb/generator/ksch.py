"""Small KiCad 7 schematic writer.

Parts are placed in titled blocks and every pin gets a short wire stub that
ends in a net label (or a no-connect flag), so the netlist is fully defined by
the `pins={...}` mapping given for each part.
"""
import os, uuid, math, json, copy
from sx import Sym, parse, dump, find, first
from libq import lib

G = 1.27
CH = 1.05         # estimated label width per character, mm
STUB = 2.54
MAT = {0: (1, 0, 0, -1), 90: (0, -1, -1, 0), 180: (-1, 0, 0, 1), 270: (0, 1, 1, 0)}


def snap(v):
    return round(round(v / G) * G, 4)


def uid():
    return str(uuid.uuid4())


def flat_symbol(libname, name):
    """Library symbol with `extends` resolved, renamed to Lib:Name."""
    L = lib(libname)
    s = copy.deepcopy(L[name])
    ext = first(s, 'extends')
    if ext:
        base = copy.deepcopy(L[ext[1]])
        props = {p[1]: p for p in find(s, 'property')}
        out = [Sym('symbol'), name]
        for item in base[2:]:
            if isinstance(item, list) and item[0] == 'property':
                out.append(props.pop(item[1], item))
            elif isinstance(item, list) and item[0] == 'symbol':
                item[1] = name + item[1][len(ext[1]):]
                out.append(item)
            else:
                out.append(item)
        for p in props.values():
            out.insert(len([i for i in out if not (isinstance(i, list) and i[0] == 'symbol')]), p)
        s = out
    s[1] = f'{libname}:{name}'
    return s


class Part:
    pass


class Sch:
    def __init__(self, name, title, rev='A', date='2026-12-24', company='Fold-away plasma cutter THC'):
        self.name, self.title, self.rev, self.date, self.company = name, title, {'cutter-board': 'G', 'thc-board': 'F', 'z-interposer': 'E'}.get(name, rev), date, company
        self.root = uid()
        self.libsyms = {}
        self.items = []
        self.parts = []
        self.netpins = {}      # net -> set((ref,pin))
        self.blocks = []
        self.cols = {}
        self.refs = set()
        self.pwr_n = 0
        self.ptypes = {}

    # ---------------------------------------------------------------- layout
    def column(self, key, x, width):
        self.cols[key] = dict(x=x, w=width, y=20.0)

    def block(self, title, col, note=None):
        c = self.cols[col]
        b = dict(title=title, x=c['x'], y=c['y'], w=c['w'], cx=c['x'] + 5, cy=c['y'] + 12, rowh=0, col=col, note=note)
        self.blocks.append(b)
        self.cur = b
        return b

    def end_block(self):
        b = self.cur
        h = (b['cy'] + b['rowh'] + 4) - b['y']
        x0, y0, x1, y1 = b['x'], b['y'], b['x'] + b['w'], b['y'] + h
        self.items.append([Sym('rectangle'), [Sym('start'), x0, y0], [Sym('end'), x1, y1],
                           [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('dash')]],
                           [Sym('fill'), [Sym('type'), Sym('none')]], [Sym('uuid'), uid()]])
        self.items.append([Sym('text'), b['title'], [Sym('at'), x0 + 2, y0 + 5, 0],
                           [Sym('effects'), [Sym('font'), [Sym('size'), 2.2, 2.2], Sym('bold')],
                            [Sym('justify'), Sym('left'), Sym('bottom')]], [Sym('uuid'), uid()]])
        if b['note']:
            self.items.append([Sym('text'), b['note'], [Sym('at'), x0 + 2, y0 + 8.5, 0],
                               [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]],
                                [Sym('justify'), Sym('left'), Sym('bottom')]], [Sym('uuid'), uid()]])
        self.cols[b['col']]['y'] = y1 + 6
        self.cur = None

    def newrow(self):
        b = self.cur
        b['cy'] += b['rowh'] + 2.5
        b['cx'] = b['x'] + 5
        b['rowh'] = 0

    # ----------------------------------------------------------------- parts
    def add(self, libid, ref, value, pins, fp='', lcsc='', rot=0, mpn='', dnp=False, hand=False):
        assert ref not in self.refs, ref
        self.refs.add(ref)
        libname, name = libid.split(':')
        if libid not in self.libsyms:
            self.libsyms[libid] = flat_symbol(libname, name)
        sym = self.libsyms[libid]
        m = MAT[rot]
        tf = lambda x, y: (x * m[0] + y * m[1], x * m[2] + y * m[3])
        # collect pins (unit 1 / common only: every symbol used here is single-unit)
        plist = []
        for sub in find(sym, 'symbol'):
            for p in find(sub, 'pin'):
                at = first(p, 'at')
                plist.append(dict(num=first(p, 'number')[1], name=first(p, 'name')[1],
                                  x=float(at[1]), y=float(at[2]), a=float(at[3]),
                                  len=float(first(p, 'length')[1]), etype=str(p[1])))
        # body box from rectangles, else from pin inner ends
        xs, ys = [], []
        for sub in find(sym, 'symbol'):
            for r in find(sub, 'rectangle'):
                for k in ('start', 'end'):
                    q = first(r, k); xs.append(float(q[1])); ys.append(float(q[2]))
        if not xs:
            for p in plist:
                r = math.radians(p['a'])
                xs.append(p['x'] + math.cos(r) * p['len']); ys.append(p['y'] + math.sin(r) * p['len'])
            xs += [-1.5, 1.5]; ys += [-1.5, 1.5]
        corners = [tf(x, y) for x in (min(xs), max(xs)) for y in (min(ys), max(ys))]
        bx0, bx1 = min(c[0] for c in corners), max(c[0] for c in corners)
        by0, by1 = min(c[1] for c in corners), max(c[1] for c in corners)
        # resolve the pin map: keys may be pin numbers or names
        want = {}
        nums = {p['num'] for p in plist}
        for k, net in pins.items():
            k = str(k)
            if k in nums:
                want[k] = net
            else:
                hits = [p['num'] for p in plist if p['name'] == k]
                assert hits, f'{ref}: no pin {k} in {libid}'
                for h in hits:
                    want[h] = net
        missing = nums - set(want)
        assert not missing, f'{ref}: pins without a net: {sorted(missing)}'
        # extents incl. stubs and labels
        ex0, ex1, ey0, ey1 = bx0, bx1, by0 - 3.2, by1 + 3.2
        if libid == 'power:PWR_FLAG': ex0, ex1 = -6, 6
        if not (len(plist) == 2 and rot in (90, 270)):
            ex1 = max(ex1, bx0 + max(len(value), len(ref)) * 1.15)
        geo = []
        for p in plist:
            px, py = tf(p['x'], p['y'])
            r = math.radians(p['a'])
            dx, dy = tf(-math.cos(r), -math.sin(r))        # away from the body, sheet coords
            dx, dy = round(dx), round(dy)
            net = want[p['num']]
            ll = 0 if net is None else STUB + len(net) * CH + 1
            ex0 = min(ex0, px + dx * ll, px); ex1 = max(ex1, px + dx * ll, px)
            ey0 = min(ey0, py + dy * ll, py - 1.5); ey1 = max(ey1, py + dy * ll, py + 1.5)
            geo.append((p, px, py, dx, dy, net))
        # flow placement
        b = self.cur
        w, h = ex1 - ex0, ey1 - ey0
        if b['cx'] + w > b['x'] + b['w'] - 3 and b['cx'] > b['x'] + 5:
            self.newrow()
        ox, oy = snap(b['cx'] - ex0 + 1), snap(b['cy'] - ey0 + 1)
        b['cx'] = ox + ex1 + 2.5
        b['rowh'] = max(b['rowh'], (oy + ey1) - b['cy'])
        # symbol instance
        props = [('Reference', ref, False), ('Value', value, False), ('Footprint', fp, True),
                 ('Datasheet', '', True)]
        if lcsc: props.append(('LCSC', lcsc, True))
        if mpn: props.append(('MPN', mpn, True))
        if hand: props.append(('Assembly', 'hand-solder', True))
        horiz2 = len(plist) == 2 and rot in (90, 270)
        inst = [Sym('symbol'), [Sym('lib_id'), libid], [Sym('at'), ox, oy, rot], [Sym('unit'), 1],
                [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')], [Sym('dnp'), Sym('yes' if dnp else 'no')],
                [Sym('uuid'), uid()]]
        top_x = [px for p, px, py, dx, dy, net in geo if dy == -1]
        bot = [(px, py + (0 if net is None else STUB + len(net) * CH)) for p, px, py, dx, dy, net in geo if dy == 1]
        def clear(x0, x1, xs):
            return not any(x0 - 1 <= x <= x1 + 1 for x in xs)
        for i, (k, v, hide) in enumerate(props):
            just = None
            if k == 'Reference':
                if horiz2:
                    at = [ox, oy + by0 - 2.3, rot]
                elif clear(bx0, bx0 + len(v) * 1.1, top_x):
                    at = [ox + bx0, oy + by0 - 0.8, 0]; just = [Sym('justify'), Sym('left'), Sym('bottom')]
                else:
                    at = [ox + bx0 - 0.6, oy + by0 - 0.8, 0]; just = [Sym('justify'), Sym('right'), Sym('bottom')]
            elif k == 'Value':
                if horiz2:
                    at = [ox, oy + by1 + 2.3, rot]
                elif clear(bx0, bx0 + len(v) * 1.1, [x for x, l in bot]):
                    at = [ox + bx0, oy + by1 + 0.8, 0]; just = [Sym('justify'), Sym('left'), Sym('top')]
                else:
                    drop = max(l for x, l in bot) - by1 + 1.2
                    at = [ox + bx0, oy + by1 + drop, 0]; just = [Sym('justify'), Sym('left'), Sym('top')]
                    b['rowh'] = max(b['rowh'], (oy + by1 + drop + 2.5) - b['cy'])
            else:
                at = [ox, oy, 0]
            eff = [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]
            if just: eff.append(just)
            if hide: eff.append(Sym('hide'))
            inst.append([Sym('property'), k, v, [Sym('at')] + at, eff])
        for p in plist:
            inst.append([Sym('pin'), p['num'], [Sym('uuid'), uid()]])
        inst.append([Sym('instances'), [Sym('project'), self.name,
                     [Sym('path'), '/' + self.root, [Sym('reference'), ref], [Sym('unit'), 1]]]])
        self.items.append(inst)
        # stubs, labels, no-connects
        for p, px, py, dx, dy, net in geo:
            X, Y = round(ox + px, 4), round(oy + py, 4)
            if net is None:
                self.items.append([Sym('no_connect'), [Sym('at'), X, Y], [Sym('uuid'), uid()]])
                continue
            X2, Y2 = round(X + dx * STUB, 4), round(Y + dy * STUB, 4)
            self.items.append([Sym('wire'), [Sym('pts'), [Sym('xy'), X, Y], [Sym('xy'), X2, Y2]],
                               [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]], [Sym('uuid'), uid()]])
            ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
            just = [Sym('justify'), Sym('left' if ang in (0, 90) else 'right'), Sym('bottom')]
            self.items.append([Sym('label'), net, [Sym('at'), X2, Y2, ang],
                               [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]], just], [Sym('uuid'), uid()]])
            self.netpins.setdefault(net, set()).add((ref, p['num']))
            self.ptypes[(ref, p['num'])] = p['etype']
        pt = Part(); pt.ref, pt.value, pt.fp, pt.lcsc, pt.mpn, pt.hand, pt.dnp = ref, value, fp, lcsc, mpn, hand, dnp
        self.parts.append(pt)
        return pt

    def flag(self, *nets):
        for net in nets:
            self.pwr_n += 1
            self.add('power:PWR_FLAG', f'#FLG{self.pwr_n:02d}', 'PWR_FLAG', {'1': net})

    # ----------------------------------------------------------------- output
    def write(self, outdir):
        os.makedirs(outdir, exist_ok=True)
        maxx = max(c['x'] + c['w'] for c in self.cols.values()) + 12
        maxy = max(c['y'] for c in self.cols.values())
        paper = 'A4' if (maxx <= 297 and maxy <= 200) else 'A3' if (maxx <= 420 and maxy <= 287) else 'A2'
        print('   extents', round(maxx), {k: round(c['y']) for k, c in self.cols.items()})
        self.paper = paper
        doc = [Sym('kicad_sch'), [Sym('version'), 20230121], [Sym('generator'), Sym('eeschema')],
               [Sym('uuid'), self.root], [Sym('paper'), paper],
               [Sym('title_block'), [Sym('title'), self.title], [Sym('date'), self.date], [Sym('rev'), self.rev],
                [Sym('company'), self.company]],
               [Sym('lib_symbols')] + list(self.libsyms.values())]
        doc += self.items
        doc.append([Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]])
        open(f'{outdir}/{self.name}.kicad_sch', 'w').write(dump(doc) + '\n')
        pro = {"board": {}, "meta": {"filename": f"{self.name}.kicad_pro", "version": 1},
               "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}, "sheets": [[self.root, ""]], "text_variables": {}}
        open(f'{outdir}/{self.name}.kicad_pro', 'w').write(json.dumps(pro, indent=2))
        # intended netlist and BOM, for checking and for JLCPCB
        nl = {n: sorted(list(p)) for n, p in self.netpins.items()}
        json.dump(nl, open(f'{outdir}/{self.name}.intended-nets.json', 'w'), indent=1, sort_keys=True)
        # electrical-rule checks that mirror KiCad's main ERC tests
        self.erc = []
        for n, pp in self.netpins.items():
            t = [self.ptypes[p] for p in pp]
            outs = [p for p in pp if self.ptypes[p] in ('power_out', 'output')]
            if 'power_in' in t and 'power_out' not in t: self.erc.append(f'{n}: power input not driven')
            if len(outs) > 1: self.erc.append(f'{n}: more than one output {sorted(outs)}')
            if len([p for p in pp if not p[0].startswith('#')]) < 2: self.erc.append(f'{n}: only one pin')
            if t.count('input') and all(x == 'input' for x in t): self.erc.append(f'{n}: inputs with no driver')
        json.dump([dict(ref=p.ref, value=p.value, fp=p.fp, dnp=p.dnp) for p in self.parts if not p.ref.startswith('#')],
                  open(f'{outdir}/{self.name}.parts.json', 'w'), indent=1)
        groups = {}
        for p in self.parts:
            if p.ref.startswith('#'): continue
            groups.setdefault((p.value, p.fp, p.lcsc, p.mpn, p.hand, p.dnp), []).append(p.ref)
        import csv, re
        key = lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))
        with open(f'{outdir}/{self.name}-bom.csv', 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC', 'MPN', 'Assembly'])
            for (v, fp, lcsc, mpn, hand, dnp), refs in sorted(groups.items(), key=lambda kv: key(sorted(kv[1], key=key)[0])):
                w.writerow([v, ','.join(sorted(refs, key=key)), fp.split(':')[-1], lcsc, mpn,
                            'do not fit' if dnp else 'hand-solder' if hand else 'JLCPCB SMT'])
        return paper
