import pandas as pd,numpy as np,json,cv2,shutil
C='/mnt/project-files/mmi-corpus-v2/corpus/';R='/root/mmi/cases/'
def curve(src,cond,out,h):
    d=pd.read_parquet(C+src+'.parquet');r=d[cond(d)].iloc[0];x,y=np.array(r['axis'],float),np.array(r['values'],float);m=np.isfinite(x)&np.isfinite(y)
    np.savetxt(out,np.c_[x[m],y[m]],delimiter=',',header=h,fmt='%.6g',comments='');print(r.record_id,r.licence_id,r.paper,r.instrument,r.value_kind);return r
def panel(i,out,box=None):
    g=cv2.imread(f'/root/panels/{i}.png',0)
    if box: y0,y1,x0,x1=box;h,w=g.shape;g=g[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
    cv2.imwrite(out,g,[1,95]);print(out,g.shape)
r=curve('pc_fibres',lambda d:(d.measurement_type=='infrared')&(d.sample_id.str.contains('PC-_specimen2',regex=False)),R+'C1-cracked-bar/ftir.csv','wavenumber_cm-1,absorbance')
panel('PMC9460384__polymers-14-03693-g010_p3',R+'C1-cracked-bar/sem_middle.jpg');panel('PMC9460384__polymers-14-03693-g010_p0',R+'C1-cracked-bar/sem_edge.jpg',(.33,.95,0,1))
panel('PMC12525770__materials-18-04487-g007_p0',R+'C2-turbine-pin/sem_origin_a.jpg',(.1,.88,0,1));panel('PMC12525770__materials-18-04487-g008_p0',R+'C2-turbine-pin/sem_origin_b.jpg',(.1,.85,0,1))
f=lambda t:lambda d:(d.measurement_type==t)&d.material_raw.str.contains('[L1]',regex=False)
curve('pmc_13280842',f('infrared'),R+'C3-coated-fabric/ftir.csv','wavenumber_cm-1,absorbance');curve('pmc_13280842',f('tga'),R+'C3-coated-fabric/tga.csv','temperature_C,mass_percent')
