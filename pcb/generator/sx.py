# minimal s-expression parser/writer for KiCad files
import re
class Sym(str): pass
def parse(text):
    tok=re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')
    pos=0; stack=[[]]
    n=len(text)
    while pos<n:
        m=tok.match(text,pos)
        if not m: break
        pos=m.end()
        if m.group(1): stack.append([])
        elif m.group(2):
            l=stack.pop(); stack[-1].append(l)
        elif m.group(3) is not None: stack[-1].append(m.group(3).replace('\\"','"').replace('\\\\','\\'))
        else: stack[-1].append(Sym(m.group(4)))
    return stack[0][0]
def dump(x,ind=0):
    if isinstance(x,list):
        simple=all(not isinstance(i,list) for i in x)
        if simple or len(dump_flat(x))<100: return dump_flat(x)
        s='('+dump(x[0])
        for i in x[1:]:
            if isinstance(i,list): s+='\n'+'  '*(ind+1)+dump(i,ind+1)
            else: s+=' '+dump(i)
        return s+'\n'+'  '*ind+')'
    if isinstance(x,Sym): return str(x)
    if isinstance(x,str): return '"'+x.replace('\\','\\\\').replace('"','\\"')+'"'
    if isinstance(x,float): 
        r=('%.4f'%x).rstrip('0').rstrip('.'); return r if r not in('-0','') else '0'
    return str(x)
def dump_flat(x):
    if isinstance(x,list): return '('+' '.join(dump_flat(i) for i in x)+')'
    return dump(x)
def find(l,name): return [i for i in l if isinstance(i,list) and i and i[0]==name]
def first(l,name):
    f=find(l,name); return f[0] if f else None
