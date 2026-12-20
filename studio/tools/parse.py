import re,sys,glob
def parse(path):
    t=open(path,encoding='utf-8').read()
    fm,body=t.split('---\n',2)[1:]
    meta={}
    for l in fm.strip().split('\n'):
        k,v=l.split(':',1);meta[k.strip()]=v.strip()
    scenes=[];cur=None
    for l in body.split('\n'):
        if l.startswith('## '):
            parts=[p.strip() for p in l[3:].split('|')]
            d={'title':parts[0].split(':',1)[1].strip() if ':' in parts[0] else parts[0],'lines':[]}
            for p in parts[1:]:
                k,v=p.split(':',1);d[k.strip()]=v.strip()
            scenes.append(d);cur=d
        m=re.match(r'^(\d\d|NN) — (.*)$',l)
        if m:
            txt=m.group(2);dirs=re.findall(r'\[([^\]]+)\]',txt);clean=re.sub(r'\[[^\]]+\]\s*','',txt).strip()
            cur['lines'].append({'n':0,'raw':txt,'dir':dirs,'text':clean})
    k=0
    for sc in scenes:
        for x in sc['lines']: x['n']=k;k+=1
    return meta,scenes
if __name__=='__main__':
    for f in sorted(glob.glob('/home/claude/stories/src/*.md')):
        m,S=parse(f);L=[x for s in S for x in s['lines']]
        w=sum(len(x['text'].split()) for x in L)
        nums=[x['n'] for x in L]
        print(m['id'],len(S),'scenes',len(L),'lines',w,'words',round(w/85+len(L)*1.2/60,1),'min', 'OK' if nums==list(range(len(L))) else 'NUMBERING!')
