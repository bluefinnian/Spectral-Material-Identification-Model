import json,cv2,random,os,re,collections,numpy as np
random.seed(0);os.makedirs('/root/crops',exist_ok=True)
P=json.load(open('/root/panels.json'))
strong=re.compile(r'brittle|ductile|fibril|craz|tearing|plastic|smooth|stretch|cleavage|dimple|striation',re.I)
excl=re.compile(r'cryo|liquid nitrogen|quench|phase morpholog|etched',re.I)
def crop(g):
    h,w=g.shape;m=int(.05*min(h,w));g=g[m:h-m,m:w-m];h,w=g.shape
    if h>200: g=g[:int(h*.92)];h=g.shape[0]
    s=min(h,w);y=(h-s)//2;x=(w-s)//2;return cv2.resize(g[y:y+s,x:x+s],(384,384),interpolation=cv2.INTER_AREA if s>384 else cv2.INTER_CUBIC)
out=[]
by=collections.defaultdict(list)
for p in P: by[p['pmc']].append(p)
for k,l in by.items():
    if l[0]['poly']:
        l=[p for p in l if not excl.search(p['caption'])]
        l.sort(key=lambda p:(not strong.search(p['caption']),random.random()));l=l[:3 if not any(strong.search(p['caption']) for p in l) else 5]
    else: random.shuffle(l);l=l[:8]
    out+=l
for i,p in enumerate(out): cv2.imwrite(f'/root/crops/{p["id"]}.png',crop(cv2.imread(f'/root/panels/{p["id"]}.png',0)))
json.dump(out,open('/root/cand.json','w'),indent=1)
M=[p for p in out if not p['poly']];Q=[p for p in out if p['poly']];print(len(M),len(Q))
def sheets(L,tag,n=42,w=7,s=222):
    for a in range(0,len(L),n):
        S=np.full((((min(n,len(L)-a)+w-1)//w)*(s+12),w*s),255,np.uint8)
        for j,p in enumerate(L[a:a+n]):
            y,x=j//w*(s+12),j%w*s;S[y+12:y+12+s,x:x+s-2]=cv2.resize(cv2.imread(f'/root/crops/{p["id"]}.png',0),(s-2,s),interpolation=cv2.INTER_AREA)
            cv2.putText(S,f'{tag}{a+j}',(x+2,y+10),cv2.FONT_HERSHEY_SIMPLEX,.4,0,1,cv2.LINE_AA)
        cv2.imwrite(f'/root/sheet_{tag}{a//n:02d}.jpg',S,[1,82])
sheets(M,'M');sheets(Q,'Q')
json.dump({'M':[p['id'] for p in M],'Q':[p['id'] for p in Q]},open('/root/order.json','w'))
