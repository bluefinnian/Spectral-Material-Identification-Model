exec(open('/root/mkcrop.py').read().split('out=[]')[0])
exec('def sheets'+open('/root/mkcrop.py').read().split('def sheets')[1].split("sheets(M,'M')")[0])
bad=re.compile(r'fib(er|re)|laminat|foam|scaffold|membrane|concrete|cement|asphalt|dental|wood|coating|bond|adhesive|yarn|fabric|perovskite|battery|metal|alloy|steel|hydrogel|sandwich|carbon|biochar|powder',re.I)
def gut(g):
    c=(g>238).mean(0)>.95; r=(g>238).mean(1)>.95
    return c.sum()>4 or r.sum()>4
by=collections.defaultdict(list)
for p in P:
    if p['poly'] and not bad.search(p['title']) and not excl.search(p['caption']) and min(p['w'],p['h'])>=200: by[p['pmc']].append(p)
out=[]
for k,l in by.items():
    l.sort(key=lambda p:(not strong.search(p['caption']),random.random()));n=0
    for p in l:
        g=crop(cv2.imread(f'/root/panels/{p["id"]}.png',0))
        if gut(g): continue
        cv2.imwrite(f'/root/crops/{p["id"]}.png',g);out.append(p);n+=1
        if n==4: break
print(len(by),len(out));json.dump(out,open('/root/cand_q.json','w'));sheets(out,'R')
