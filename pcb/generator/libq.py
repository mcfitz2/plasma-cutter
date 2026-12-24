import sys,glob,os
sys.path.insert(0,os.path.dirname(__file__))
from sx import *
LIBDIR='/usr/share/kicad/symbols'
_cache={}
def lib(name):
    if name not in _cache:
        _cache[name]={s[1]:s for s in find(parse(open(f'{LIBDIR}/{name}.kicad_sym').read()),'symbol')}
    return _cache[name]
def pins(libname,sym):
    L=lib(libname); s=L[sym]; ext=first(s,'extends')
    base=L[ext[1]] if ext else s
    out=[]
    for sub in find(base,'symbol'):
        unit=int(sub[1].rsplit('_',2)[-2])
        for p in find(sub,'pin'):
            at=first(p,'at'); out.append(dict(num=first(p,'number')[1],name=first(p,'name')[1],x=float(at[1]),y=float(at[2]),a=float(at[3]),unit=unit,etype=str(p[1]),hide=any(i=='hide' for i in p)))
    return out
if __name__=='__main__':
    for a in sys.argv[1:]:
        if ':' in a:
            l,s=a.split(':'); 
            print(a,[(p['num'],p['name'],p['unit'],p['etype'][:4]) for p in pins(l,s)])
        else:
            for f in glob.glob(f'{LIBDIR}/*.kicad_sym'):
                t=open(f).read()
                import re
                for m in re.finditer(r'\(symbol "([^"]*%s[^"]*)"'%re.escape(a),t,re.I):
                    if not re.search(r'_\d+_\d+$',m.group(1)): print(os.path.basename(f)[:-10]+':'+m.group(1))
