exec(open('/root/mkcrop.py').read().split('out=[]')[0])
exec('def sheets'+open('/root/mkcrop.py').read().split('def sheets')[1].split("sheets(M,'M')")[0])
old={p['id'] for f in ('cand1','cand2') for p in json.load(open(f'/root/{f}.json'))}
def gut(g): return ((g>238).mean(0)>.95).sum()>4 or ((g>238).mean(1)>.95).sum()>4
r1=re.compile(r'striation|beach|intergranular fract|rock.candy|\bIGF?\b|intergranular',re.I);by=collections.defaultdict(list)
for p in P:
    if p['id'] not in old and not p['poly'] and r1.search(p['caption']) and min(p['w'],p['h'])>=180: by[p['pmc']].append(p)
out=[]
for l in by.values():
    random.shuffle(l);n=0
    for p in l:
        g=crop(cv2.imread(f'/root/panels/{p["id"]}.png',0))
        if gut(g): continue
        cv2.imwrite(f'/root/crops/{p["id"]}.png',g);out.append(p);n+=1
        if n==5: break
print(len(out),len(by));json.dump(out,open('/root/cand_v.json','w'));sheets(out,'V')
