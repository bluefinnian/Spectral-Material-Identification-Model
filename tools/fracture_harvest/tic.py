import tifffile,cv2,numpy as np,json,os
rng=np.random.default_rng(5);out=[];os.makedirs('/root/crops',exist_ok=True)
cl=cv2.createCLAHE(2.0,(4,4))
for s in ('2b','3','6','7'):
    p=f'/root/raw/z18666995/Sample{s}_SE.tif'
    if not os.path.exists(p): continue
    a=tifffile.memmap(p,mode='r');h,w=a.shape
    for i in range(21):
        f=.08+.87*i/20;sc=[320,500,800][i%3];x=int(f*w);y=int(h*rng.uniform(.25,.75))
        g=np.asarray(a[y-sc//2:y+sc//2,x-sc//2:x+sc//2]);n=f'ti64_{s}_{i:02d}';lo,hi=np.percentile(g,(1,99));g=np.clip((g.astype(float)-lo)/(hi-lo+1)*255,0,255).astype(np.uint8)
        cv2.imwrite(f'/root/crops/{n}.png',cv2.resize(g,(384,384),interpolation=cv2.INTER_AREA));out.append(dict(id=n,sample=s,x=x,y=y,size=sc,frac=round(f,3)))
json.dump(out,open('/root/cand_t.json','w'))
import re,random
exec('def sheets'+open('/root/mkcrop.py').read().split('def sheets')[1].split("sheets(M,'M')")[0]);sheets(out,'T')
import glob
for p in sorted(glob.glob('/root/raw/z14653769/x/Data/Fractography/*.tif')):
    g=cv2.imread(p,0);print(p[-20:],g.shape)
W=[cv2.resize(cv2.imread(p,0),(500,400)) for p in sorted(glob.glob('/root/raw/z14653769/x/Data/Fractography/*.tif'))]
cv2.imwrite('/root/wire.jpg',np.vstack([np.hstack(W[:3]),np.hstack(W[3:])]))
