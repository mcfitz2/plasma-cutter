"""Build a KiCad 7 board from the schematic generator's parts and net lists.

Run with the system Python that has pcbnew (/usr/bin/python3).
"""
import json, math, os, subprocess, re
import pcbnew
from pcbnew import FromMM as MM, ToMM as T, VECTOR2I

FPLIB = '/usr/share/kicad/footprints/'
JAR = os.environ.get('FREEROUTING_JAR', 'freerouting.jar')      # Freerouting 1.9.0
OX, OY = 100.0, 100.0          # board origin on the sheet


def V(x, y):
    return VECTOR2I(MM(OX + x), MM(OY + y))


class Board:
    def __init__(self, name, srcdir, w, h, radius=1.5):
        self.name, self.dir, self.w, self.h = name, srcdir, w, h
        self.b = pcbnew.BOARD()
        self.parts = {p['ref']: p for p in json.load(open(f'{srcdir}/{name}/{name}.parts.json'))}
        nets = json.load(open(f'{srcdir}/{name}/{name}.intended-nets.json'))
        self.padnet, self.net = {}, {}
        for n, pins in nets.items():
            ni = pcbnew.NETINFO_ITEM(self.b, n)
            self.b.Add(ni); self.net[n] = ni
            for ref, pin in pins:
                self.padnet[(ref, pin)] = ni
        ds = self.b.GetDesignSettings()
        ds.m_CopperEdgeClearance = MM(0.4)
        ds.m_MinClearance = MM(0.19)
        nc = ds.m_NetSettings.m_DefaultNetClass
        nc.SetClearance(MM(0.2)); nc.SetTrackWidth(MM(0.25)); nc.SetViaDiameter(MM(0.6)); nc.SetViaDrill(MM(0.3))
        self.fps = {}
        self.outline(w, h, radius)

    # -------------------------------------------------------------- outline
    def seg(self, layer, x1, y1, x2, y2, width=0.1):
        s = pcbnew.PCB_SHAPE(self.b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2)); s.SetLayer(layer); s.SetWidth(MM(width)); self.b.Add(s)

    def outline(self, w, h, r):
        e = pcbnew.Edge_Cuts
        self.seg(e, r, 0, w - r, 0); self.seg(e, w, r, w, h - r); self.seg(e, w - r, h, r, h); self.seg(e, 0, h - r, 0, r)
        for cx, cy, a0 in ((r, r, 180), (w - r, r, 270), (w - r, h - r, 0), (r, h - r, 90)):
            a = pcbnew.PCB_SHAPE(self.b); a.SetShape(pcbnew.SHAPE_T_ARC)
            p0 = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
            pm = (cx + r * math.cos(math.radians(a0 + 45)), cy + r * math.sin(math.radians(a0 + 45)))
            p1 = (cx + r * math.cos(math.radians(a0 + 90)), cy + r * math.sin(math.radians(a0 + 90)))
            a.SetArcGeometry(V(*p0), V(*pm), V(*p1)); a.SetLayer(e); a.SetWidth(MM(0.1)); self.b.Add(a)

    # ----------------------------------------------------------- footprints
    def _load(self, ref):
        p = self.parts[ref]
        lib, name = p['fp'].split(':')
        fp = pcbnew.FootprintLoad(FPLIB + lib + '.pretty', name)
        fp.SetReference(ref); fp.SetValue(p['value'])
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        if p.get('dnp'):
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        self.b.Add(fp)
        for pad in fp.Pads():
            ni = self.padnet.get((ref, pad.GetNumber()))
            if ni: pad.SetNet(ni)
        self.fps[ref] = fp
        return fp

    def padpos(self, ref, num):
        for pad in self.fps[ref].Pads():
            if pad.GetNumber() == str(num):
                p = pad.GetPosition(); return (T(p.x) - OX, T(p.y) - OY)

    def place(self, ref, pads, side='F'):
        """Place so the named pads land on the given board coordinates; the rotation is solved."""
        fp = self._load(ref)
        (n1, p1), = list(pads.items())[:1]
        best = None
        for rot in (0, 90, 180, 270):
            fp.SetPosition(V(0, 0)); fp.SetOrientationDegrees(0)
            if fp.IsFlipped() != (side == 'B'):
                fp.Flip(fp.GetPosition(), False)
            fp.SetOrientationDegrees(rot)
            a = self.padpos(ref, n1)
            fp.SetPosition(V(p1[0] - a[0], p1[1] - a[1]))
            err = max(math.hypot(self.padpos(ref, n)[0] - p[0], self.padpos(ref, n)[1] - p[1]) for n, p in pads.items())
            if best is None or err < best[0]: best = (err, rot)
        err, rot = best
        assert err < 0.06, f'{ref}: no rotation fits {pads} (best error {err:.2f} mm)'
        fp.SetPosition(V(0, 0)); fp.SetOrientationDegrees(0)
        if fp.IsFlipped() != (side == 'B'): fp.Flip(fp.GetPosition(), False)
        fp.SetOrientationDegrees(rot)
        a = self.padpos(ref, n1); fp.SetPosition(V(p1[0] - a[0], p1[1] - a[1]))
        return fp

    def two(self, ref, cx, cy, d, side='F'):
        """Two-pad part centred at (cx, cy); d = direction from pad 1 to pad 2: 'E', 'W', 'N' or 'S'."""
        fp = self._load(ref); self.b.Remove(fp); del self.fps[ref]
        pp = [p.GetPosition() for p in fp.Pads() if p.GetNumber() in ('1', '2')]
        half = abs(T(pp[0].x) - T(pp[1].x)) / 2
        dx, dy = {'E': (1, 0), 'W': (-1, 0), 'S': (0, 1), 'N': (0, -1)}[d]
        return self.place(ref, {'1': (cx - dx * half, cy - dy * half), '2': (cx + dx * half, cy + dy * half)}, side)

    def hole(self, ref, x, y, kind='MountingHole_3.2mm_M3'):
        fp = pcbnew.FootprintLoad(FPLIB + 'MountingHole.pretty', kind)
        fp.SetReference(ref); fp.SetValue(kind); fp.SetFPID(pcbnew.LIB_ID('MountingHole', kind))
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(V(x, y)); self.b.Add(fp); self.fps[ref] = fp

    # ------------------------------------------------------- copper helpers
    def track(self, net, pts, width=0.35, layer=pcbnew.F_Cu, lock=True):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(MM(width))
            t.SetLayer(layer); t.SetNet(self.net[net]); t.SetLocked(lock); self.b.Add(t)

    def via(self, net, x, y):
        v = pcbnew.PCB_VIA(self.b); v.SetPosition(V(x, y)); v.SetNet(self.net[net]); v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetLocked(True); self.b.Add(v)

    def link(self, net, a, b, width=0.35, layer=pcbnew.F_Cu):
        self.track(net, [self.padpos(*a), self.padpos(*b)], width, layer)

    def zone(self, *a, **k):
        self.pending = getattr(self, 'pending', []) + [(a, k)]

    def _zone(self, net, pts, layer=pcbnew.B_Cu, clearance=0.4):
        z = pcbnew.ZONE(self.b); z.SetLayer(layer); z.SetNetCode(self.net[net].GetNetCode())
        o = z.Outline(); o.NewOutline()
        for x, y in pts: o.Append(MM(OX + x), MM(OY + y))
        z.SetLocalClearance(MM(clearance)); z.SetMinThickness(MM(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetThermalReliefGap(MM(0.4)); z.SetThermalReliefSpokeWidth(MM(0.5)); z.SetAssignedPriority(0)
        z.SetZoneName(net); self.b.Add(z); return z

    def keepout(self, pts, name='keepout', tracks=True):
        z = pcbnew.ZONE(self.b); z.SetIsRuleArea(True)
        ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
        z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(tracks)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        o = z.Outline(); o.NewOutline()
        for x, y in pts: o.Append(MM(OX + x), MM(OY + y))
        z.SetZoneName(name); self.b.Add(z); return z

    def text(self, s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False):
        t = pcbnew.PCB_TEXT(self.b); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
        t.SetTextSize(VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * (0.2 if bold else 0.15)))
        t.SetTextAngleDegrees(rot)
        if layer == pcbnew.B_SilkS: t.SetMirrored(True)
        self.b.Add(t); return t

    def tidy_refs(self, small=('R', 'C', 'D')):
        for ref, fp in self.fps.items():
            r = fp.Reference()
            r.SetTextSize(VECTOR2I(MM(0.8), MM(0.8))); r.SetTextThickness(MM(0.12))
            fp.Value().SetVisible(False)

    def netclass(self, name, nets, clearance, width):
        nc = pcbnew.NETCLASS(name); nc.SetClearance(MM(clearance)); nc.SetTrackWidth(MM(width))
        nc.SetViaDiameter(MM(0.8)); nc.SetViaDrill(MM(0.4))
        self.b.GetDesignSettings().m_NetSettings.m_NetClasses[name] = nc
        for n in nets: self.net[n].SetNetClass(nc)
        self.classes = getattr(self, 'classes', []) + [(name, nets, clearance, width)]

    def patch_project(self):
        pro = self.path('kicad_pro'); d = json.load(open(pro))
        ns = d['net_settings']; base = dict(ns['classes'][0])
        ns['classes'] = [ns['classes'][0]]; ns['netclass_patterns'] = []; ns['classes'][0]['clearance'] = 0.19
        for name, nets, cl, w in getattr(self, 'classes', []):
            c = dict(base); c.update(name=name, clearance=cl, track_width=w, via_diameter=0.8, via_drill=0.4)
            ns['classes'].append(c)
            ns['netclass_patterns'] += [dict(netclass=name, pattern=n) for n in nets]
        json.dump(d, open(pro, 'w'), indent=2)

    # ------------------------------------------------------- save and route
    def path(self, ext):
        return f'{self.dir}/{self.name}/{self.name}.{ext}'

    def save(self):
        pcbnew.SaveBoard(self.path('kicad_pcb'), self.b)

    def route(self, passes=40, jar=JAR):
        temp = [self.keepout(pts, 'router only') for pts in getattr(self, 'router_keepouts', [])]
        self.save()
        dsn, ses = f'/tmp/{self.name}.dsn', f'/tmp/{self.name}.ses'
        for f in (dsn, ses):
            if os.path.exists(f): os.remove(f)
        assert pcbnew.ExportSpecctraDSN(self.b, dsn)
        for z in temp: self.b.Remove(z)
        self._widen_dsn(dsn)
        r = subprocess.run(['xvfb-run', '-a', 'java', '-jar', jar, '-de', dsn, '-do', ses, '-mp', str(passes), '-da'],
                           capture_output=True, text=True, timeout=1500)
        assert os.path.exists(ses), r.stdout[-1500:] + r.stderr[-1500:]
        self.import_ses(ses)
        self.log = r.stdout
        return ' | '.join(l.split('INFO')[-1].strip() for l in r.stdout.splitlines() if 'unrouted' in l.lower() or 'completed' in l.lower())[-600:]

    def _widen_dsn(self, dsn):
        """KiCad 7 scripting exports every net in the default class; move width classes into the DSN by hand."""
        cls = getattr(self, 'dsn_classes', [])
        if not cls: return
        t = open(dsn).read(); i = t.index('(class kicad_default'); j = t.index('(circuit', i); head = t[i:j]
        extra = ''
        for name, nets, cl, w in cls:
            for n in nets:
                new = re.sub(r'(?<=\s)"?' + re.escape(n) + r'"?(?=[\s)])', '', head, count=1)
                assert new != head, n
                head = new
            extra += '(class %s %s (circuit (use_via "Via[0-1]_600:300_um")) (rule (width %d) (clearance %d)))\n    ' % (
                name, ' '.join('"%s"' % n for n in nets), w * 1000, cl * 1000)
        open(dsn, 'w').write(t[:i] + extra + head + t[j:])

    def import_ses(self, ses):
        from sx import parse, find, first
        doc = parse(open(ses).read())
        routes = first(doc, 'routes')
        res = first(routes, 'resolution'); k = {'um': 1000, 'mil': 25400, 'mm': 1e6}[str(res[1])] / float(res[2])
        P = lambda x, y: VECTOR2I(int(round(float(x) * k)), int(round(-float(y) * k)))
        lay = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
        for net in find(first(routes, 'network_out'), 'net'):
            ni = self.net[str(net[1])]
            for w in find(net, 'wire'):
                path = first(w, 'path'); xy = path[3:]
                pts = [P(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]
                for a, c in zip(pts, pts[1:]):
                    t = pcbnew.PCB_TRACK(self.b); t.SetStart(a); t.SetEnd(c); t.SetWidth(int(round(float(path[2]) * k)))
                    t.SetLayer(lay[str(path[1])]); t.SetNet(ni); self.b.Add(t)
            for v in find(net, 'via'):
                via = pcbnew.PCB_VIA(self.b); via.SetPosition(P(v[2], v[3])); via.SetNet(ni)
                via.SetWidth(MM(0.6)); via.SetDrill(MM(0.3)); via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); self.b.Add(via)

    def finish(self):
        for a, k in getattr(self, 'pending', []): self._zone(*a, **k)
        self.save()
        self.patch_project()
        rpt = f'/tmp/{self.name}-drc.txt'
        code = ("import pcbnew,sys\n"
                "b=pcbnew.LoadBoard(sys.argv[1]); b.BuildConnectivity()\n"
                "pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b)\n"
                "pcbnew.WriteDRCReport(b, sys.argv[2], pcbnew.EDA_UNITS_MILLIMETRES, True)\n")
        subprocess.run(['/usr/bin/python3', '-c', code, self.path('kicad_pcb'), rpt], check=True, capture_output=True)
        self.patch_project()
        self.b = pcbnew.LoadBoard(self.path('kicad_pcb'))
        t = open(rpt).read()
        head = re.findall(r'\*\* Found (\d+) (DRC violations|unconnected pads|Footprint errors)', t)
        kinds = {}
        for k in re.findall(r'^\[(\w+)\]', t, re.M): kinds[k] = kinds.get(k, 0) + 1
        self.report_text = t
        ntr = len([x for x in self.b.GetTracks() if x.GetClass() == 'PCB_TRACK'])
        nvia = len([x for x in self.b.GetTracks() if x.GetClass() == 'PCB_VIA'])
        cosmetic = ('silk_overlap', 'silk_over_copper', 'silk_edge_clearance', 'lib_footprint_issues', 'lib_footprint_mismatch')
        real = {k: v for k, v in kinds.items() if k not in cosmetic}
        return dict(real=real, cosmetic=sum(v for k, v in kinds.items() if k in cosmetic), tracks=ntr, vias=nvia)
