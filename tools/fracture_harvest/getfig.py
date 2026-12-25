import json,re,os,urllib.request
from concurrent.futures import ThreadPoolExecutor
f=json.load(open('/root/figs.json'))
poly=re.compile(r'polym|polyc|polye|polyp|polya|polys|polyl|poly\(|PLA|\bABS|PMMA|PET|nylon|HDPE|PEEK|POM|thermoplas|PVC|\bPA ?6|PA12|plastic waste|epoxy',re.I)
bad=re.compile('permission|reprinted|reproduced|adapted from',re.I)
mode=re.compile(r'striation|beach|cleavage|river|intergranular|dimple|craz|tearing|fibril|ductile|brittle|facet',re.I)
fs=re.compile(r'fractur\w* (surface|section|morpholog|zone)|fractograph|fractured',re.I)
sel=[]
for o in f:
    if bad.search(o['caption']) or 'by' not in o['licurl'] and 'zero' not in o['licurl']: continue
    isp=bool(poly.search(o['title']))
    if isp and fs.search(o['caption']) and 'review' not in o['title'].lower() or (not isp and (re.search(r'striation|beach|intergranular|grain.boundar',o['caption'],re.I) or mode.search(o['caption']) and fs.search(o['caption']))):
        o['poly']=isp;sel.append(o)
os.makedirs('/root/raw/pmcfig',exist_ok=True)
def g(o):
    n=o['graphic']; p=f"/root/raw/pmcfig/PMC{o['pmc']}__{os.path.basename(n)}"
    o['file']=p
    if os.path.exists(p): return 1
    for nn in ([n] if re.search(r'\.\w{3,4}$',n) else [n+'.jpg',n+'.webp',n+'.png']):
        try:
            d=urllib.request.urlopen(f"https://pmc-oa-opendata.s3.amazonaws.com/PMC{o['pmc']}.{o['v']}/{nn}",timeout=40).read();open(p,'wb').write(d);return 1
        except Exception as e: pass
    o['file']=None;return 0
with ThreadPoolExecutor(20) as ex: r=list(ex.map(g,sel))
json.dump([o for o in sel if o['file']],open('/root/sel.json','w'),indent=1);print(len(sel),sum(r),sum(o['poly'] for o in sel))
