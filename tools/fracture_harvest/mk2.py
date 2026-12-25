exec(open('/root/mkcrop.py').read().split('out=[]')[0])
old={p['id'] for p in json.load(open('/root/cand1.json'))}
r1=re.compile(r'striation|beach|intergranular|\bIG\b|grain boundar',re.I)
by=collections.defaultdict(list)
for p in P:
    if p['id'] not in old and not p['poly'] and r1.search(p['caption']): by[p['pmc']].append(p)
out=[]
for l in by.values(): random.shuffle(l);out+=l[:8]
for p in out: cv2.imwrite(f'/root/crops/{p["id"]}.png',crop(cv2.imread(f'/root/panels/{p["id"]}.png',0)))
print(len(out));json.dump(out,open('/root/cand2.json','w'))
exec('def sheets'+open('/root/mkcrop.py').read().split('def sheets')[1].split("sheets(M,'M')")[0]);sheets(out,'N')
