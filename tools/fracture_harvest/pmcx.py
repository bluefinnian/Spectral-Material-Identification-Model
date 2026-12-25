import json,re,subprocess,glob,os,urllib.request
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
ids=sorted({i for f in glob.glob('pmc_*.json') for i in json.load(open(f))})
os.makedirs('raw/pmcxml',exist_ok=True)
B='https://pmc-oa-opendata.s3.amazonaws.com/'
def get(i):
    p=f'raw/pmcxml/{i}.xml'
    if os.path.exists(p): return
    for v in (1,2,3):
        try:
            d=urllib.request.urlopen(f'{B}PMC{i}.{v}/PMC{i}.{v}.xml',timeout=30).read();open(p,'wb').write(d);open(p+'.v','w').write(str(v));return
        except Exception as e: pass
with ThreadPoolExecutor(16) as ex: list(ex.map(get,ids))
XL='{http://www.w3.org/1999/xlink}href'
out=[]
for i in ids:
    p=f'raw/pmcxml/{i}.xml'
    if not os.path.exists(p): continue
    try:r=ET.parse(p).getroot()
    except Exception: continue
    lic=r.find('.//license'); lt=' '.join(' '.join(lic.itertext()).split()) if lic is not None else ''
    lu=(lic.get(XL) or '') if lic is not None else ''
    if lic is not None:
        for e in lic.iter():
            if 'creativecommons' in (e.get(XL) or ''): lu=e.get(XL)
            if e.tag.endswith('license_ref'): lu=lu or (e.text or '')
    doi=next((a.text for a in r.iter('article-id') if a.get('pub-id-type')=='doi'),'')
    t=r.find('.//article-title');title=' '.join(''.join(t.itertext()).split()) if t is not None else ''
    for f in r.iter('fig'):
        c=f.find('caption');g=f.find('.//graphic')
        if c is None or g is None: continue
        c=' '.join(''.join(c.itertext()).split())
        if re.search(r'striation|beach ?mark|fractur|fractog|craz|striation|cleavage|dimple|intergranular',c,re.I) and re.search(r'SEM|[Ss]canning|[Ff]ractog|[Ff]racture (surface|morph)|fractured surface|striation|beach',c): 
            out.append(dict(pmc=i,v=open(p+'.v').read(),doi=doi,title=title,lic=lt,licurl=lu,fig=(f.findtext('label')or''),graphic=g.get(XL),caption=c))
json.dump(out,open('figs.json','w'))
from collections import Counter
print(len(ids),len(out),Counter(re.sub(r'https?://creativecommons.org/','',o['licurl'])for o in out))
for k in ['craz','striation','beach','cleavage','dimple','intergranular','tearing','fibril']: print(k,sum(bool(re.search(k,o['caption'],re.I)) for o in out))
