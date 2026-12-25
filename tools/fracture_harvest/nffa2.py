exec(open('/root/nffa.py').read().split("def sh(k)")[0])
import requests
want={'Biological','Fibres','Porous_Sponge','Powder'}
def sh(k):
    q=pq.ParquetFile(RF(f'https://huggingface.co/datasets/l11p/nffa-europe-sem-dataset/resolve/main/data/train-{k:05d}-of-00010.parquet'));out=[];seen=collections.Counter()
    for g in range(q.num_row_groups):
        l=q.read_row_group(g,columns=['label']).column(0).to_pylist()
        m=[c for c in set(l) if c in want and seen[c]<2 and l.count(c)>10]
        if m:
            for c in m: seen[c]+=1
            t=[x for x in q.read_row_group(g).to_pylist() if x['label'] in want];r=random.Random(g)
            for i,x in enumerate(r.sample(t,min(45,len(t)))):
                open(f"/root/raw/nffa/{k}_{g}_{i}__{x['label']}.jpg",'wb').write(x['image']['bytes']);out.append(x['label'])
    return out
with ThreadPoolExecutor(5) as ex: print(collections.Counter(l for o in ex.map(sh,range(10)) for l in o))
