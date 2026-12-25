exec(open('/root/tic.py').read().split("rng=")[0])
rng=np.random.default_rng(9);out=[]
for s in ('2b','3','6','7'):
    a=tifffile.memmap(f'/root/raw/z18666995/Sample{s}_SE.tif',mode='r');h,w=a.shape;k=0
    n=11 if s in('2b','3') else 31
    while k<n:
        sc=280 if k%4 else 600;x=int(rng.uniform(.1,.95)*w);y=int(h*rng.uniform(.2,.8));g=np.asarray(a[y-sc//2:y+sc//2,x-sc//2:x+sc//2]).astype(float)
        if g.std()<6: continue
        lo,hi=np.percentile(g,(1,99));i=f'ti64b_{s}_{k:02d}';cv2.imwrite(f'/root/crops/{i}.png',cv2.resize(np.clip((g-lo)/(hi-lo+1)*255,0,255).astype(np.uint8),(384,384),interpolation=cv2.INTER_AREA));out.append(dict(id=i,sample=s,x=x,y=y,size=sc,frac=round(x/w,3)));k+=1
json.dump(out,open('/root/cand_u.json','w'))
exec('def sheets'+open('/root/mkcrop.py').read().split('def sheets')[1].split("sheets(M,'M')")[0]);sheets(out,'U')
