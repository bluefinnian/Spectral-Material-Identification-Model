import json,cv2,numpy as np,os
from concurrent.futures import ProcessPoolExecutor
S=json.load(open('/root/sel.json'));os.makedirs('/root/panels',exist_ok=True)
def cut(g,x0,y0,x1,y1,d=0):
    a=g[y0:y1,x0:x1];h,w=a.shape
    if h<140 or w<140: return []
    if d<7:
        for ax in (0,1):
            m=a.mean(1-ax);s=a.std(1-ax);n=len(m)
            u=(s<14)&((m>225)|(m<12))
            # longest interior gutter
            idx=np.where(u)[0]
            if len(idx):
                runs=np.split(idx,np.where(np.diff(idx)>1)[0]+1)
                # trim borders
                lo=runs[0][-1]+1 if runs[0][0]==0 else 0
                hi=runs[-1][0] if runs[-1][-1]==n-1 else n
                if (lo or hi<n) and hi-lo>=100:
                    return cut(g,x0,y0+lo,x1,y0+hi,d+1) if ax==0 else cut(g,x0+lo,y0,x0+hi,y1,d+1)
                R=[r for r in runs if r[0]>0.12*n and r[-1]<0.88*n and len(r)>=2]
                if R:
                    r=max(R,key=len);c=(r[0]+r[-1])//2
                    return (cut(g,x0,y0,x1,y0+c,d+1)+cut(g,x0,y0+c,x1,y1,d+1)) if ax==0 else (cut(g,x0,y0,x0+c,y1,d+1)+cut(g,x0+c,y0,x1,y1,d+1))
    return [(x0,y0,x1,y1)]
def do(o):
    im=cv2.imread(o['file'])
    if im is None: return []
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);out=[]
    for k,(x0,y0,x1,y1) in enumerate(sorted(cut(g,0,0,g.shape[1],g.shape[0]),key=lambda b:(b[1]//60,b[0]))):
        w,h=x1-x0,y1-y0
        if min(w,h)<170 or max(w,h)/min(w,h)>3: continue
        c=im[y0:y1,x0:x1].astype(int);sat=np.mean(c.max(2)-c.min(2)>40);p=g[y0:y1,x0:x1]
        if sat>.25 or np.mean(p>245)>.35 or p.std()<12: continue
        n=os.path.basename(o['file']).rsplit('.',1)[0]+f'_p{k}'
        cv2.imwrite(f'/root/panels/{n}.png',p);out.append(dict(id=n,pmc=o['pmc'],poly=o['poly'],fig=o['fig'],k=k,w=int(w),h=int(h),box=[int(v) for v in (x0,y0,x1,y1)],caption=o['caption'],title=o['title'],doi=o['doi'],lic=o['lic'],licurl=o['licurl']))
    return out
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: r=[x for l in ex.map(do,S,chunksize=20) for x in l]
    json.dump(r,open('/root/panels.json','w'),indent=1)
    print(len(r),sum(x['poly'] for x in r),len({x['pmc'] for x in r}))
