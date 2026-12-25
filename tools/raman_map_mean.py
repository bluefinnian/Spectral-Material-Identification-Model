"""Mean Raman spectrum of the brighter half of each PET filament map (mendeley gx9mbxvnf2), read straight from the zip. As it was run, with paths of that machine."""
import subprocess,sys,numpy as np,os
from concurrent.futures import ProcessPoolExecutor as P
W=os.path.expanduser('~/w/nt/')
def f(a):
    n,g=a; p=subprocess.Popen(['unzip','-p',W+'mgx9/d.zip',f'*Raman/{g}*'],stdout=subprocess.PIPE); on=False; ax=[]; R=[]
    for l in p.stdout:
        if on:
            v=np.fromstring(l,sep='\t',dtype=np.float32)
            if len(v)>2: ax.append(v[0]); R.append(v[1:])
        elif l.startswith(b'[Data]'): on=True
    R=np.array(R); s=1e7*(1/488.0-1/np.array(ax,float)); m=R.sum(0); hot=m>=np.percentile(m,50)
    np.savez(W+f'mgx9/x/raman_{n}.npz',x=s,y=R[:,hot].mean(1)); return n,R.shape,s[0],s[-1],hot.sum()
if __name__=='__main__':
    with P(3) as e: print(list(e.map(f,[('DR1','200714_PETFibres_DR1'),('DR2','200715_PET_Fibres_DR2'),('DR4','200715_PET_Fibres_DR4')])))
