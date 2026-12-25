import glob,random,cv2,json,collections,re,numpy as np
random.seed(3);D='/root/raw/z15510590/x/SEM Image Database/'
g=collections.defaultdict(list)
for p in glob.glob(D+'*/*.png'): g['_'.join(p.split('/')[-1].split('_')[:3])].append(p)
out=[]
exec('def sheets'+open('/root/mkcrop.py').read().split('def sheets')[1].split("sheets(M,'M')")[0])
for k in sorted(g):
    p=random.choice(sorted(g[k]));n=p.split('/')[-1][:-4];a=cv2.imread(p,0)
    cv2.imwrite(f'/root/crops/ssrt_{n}.png',cv2.resize(a,(384,384),interpolation=cv2.INTER_AREA))
    out.append(dict(id='ssrt_'+n,depositor=p.split('/')[-2],base=k))
random.shuffle(out);json.dump(out,open('/root/cand_s.json','w'));sheets(out,'S');print(len(out))
