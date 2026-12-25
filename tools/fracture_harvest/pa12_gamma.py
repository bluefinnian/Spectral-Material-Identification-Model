# Nylon 12 specimens of doi:10.17632/zbj6f2bwbm.1: g.json/gsel.json hold the picked scans, gc/ their crops. Appends to labels.csv, so older crop names stay.
import json,cv2,os,pandas as pd
R=lambda s:[int(x) for x in s.split(',')]
L={i:'polymer_ductile' for i in R('2,8,19,24,26,44,53,60,80,98')}|{i:'polymer_brittle' for i in R('31,97,101,104,111,114,125,129,135,154')}|{i:'cannot_tell' for i in R('5,20,30,40,48,57,65,73,83,102,110,117,126,137,141,146')}
S={x['i']:x for x in json.load(open('/root/w/gsel.json'))};D='/root/mmi/data/fracture/'
d=pd.read_csv(D+'labels.csv',dtype=str);assert len(d)==625;rows=[]
for n,(i,c) in enumerate(sorted(L.items()),len(d)):
    x=S[i];name=f'c{n:04d}.jpg';assert not os.path.exists(D+'crops/'+name)
    cv2.imwrite(D+'crops/'+name,cv2.imread(f'/root/w/gc/{i}.png',0),[1,93])
    rows.append(dict(source='mendeley_zbj6f2bwbm',group='gamma_'+x['d'].replace(' ','_'),file=x['f'].split('/SEM/')[1],licence='CC BY 4.0',url='https://doi.org/10.17632/zbj6f2bwbm.1',material='PA12' if x['d'].startswith('35') else 'PA12 with carbon fibre' if 'CF' in x['d'] else 'PA12 with glass',sheet=f'G{i}',label_1=c,crop=name))
pd.concat([d,pd.DataFrame(rows)]).to_csv(D+'labels.csv',index=False)
