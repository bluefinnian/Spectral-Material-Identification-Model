import json,cv2,collections,os,glob,re,numpy as np
R=lambda s:[int(x) for x in s.replace('\n',' ').split(',') if x.strip()]
C1={p['id']:p for p in json.load(open('cand1.json'))};O=json.load(open('order1.json'))['M']
M=[C1[i] for i in O];N=json.load(open('cand2.json'));S=json.load(open('cand_s.json'));Q=json.load(open('cand_q.json'));T=json.load(open('cand_t.json'));U=json.load(open('cand_u.json'))
# tic.py was run again only for 2b and 3 before samples 6 and 7 arrived
L={}
def put(tag,cls,ids):
    for i in ids: L[(tag,i)]=cls
put('M','dimple',R('2,26,28,30,72,91,118,150,166,168,169,210,232,238,248,268,286,307,308,328'))
put('M','cleavage',R('65,85,86,140,143,163,189,192,218,284,351,353,355,356'))
put('M','intergranular',R('52,89,162,164,247,285,288,289,291,302,319,329,332,333'))
put('M','fatigue',R('19,20,21,24,114,214,224,227,257,258,259,261,262,315'))
put('M','cannot_tell',R('1,25,27,32,35,38,41,45,50,53,115,116,122,161,170,171,173,175,176,188,207,221,225,253,254,267,300,301,304,305,310,316,318,330,331,336,338,340,341,361,362,366,369,370,372'))
put('N','dimple',[30]);put('N','intergranular',[2,12,14,26,27,32]);put('N','fatigue',[9,16,17,34,35,53,58])
put('N','cannot_tell',[3,4,11,13,25,46,60,63,59])
put('S','dimple',R('0,3,5,7,9,10,11,14,17,19,20,23,24,28,29,30,31,33,35,42,43,44,46,47,48,49,50,51,53,55,56,57,61,62,64,66,67,70,72,73,75,77,78,79,80,81,83,84,85,89,90,91,92,93,96,97,99,100,104,106,107,109,111,113,114,117,121,122,123,124,125,126,127,130,132,136,138,139,143,145,147,149,151,153,154,157,159,165,166,168,169,171,172,174,175,176,177,178,179,181,182,185,188,189,191,192,193,195,196,199,200,201,203,204'))
put('S','cleavage',R('1,12,16,22,26,32,39,41,52,54,58,59,60,63,74,82,87,95,98,102,108,116,129,131,133,134,140,141,142,146,148,152,155,160,162,163,167,170,173,186,190,198,205'))
put('S','cannot_tell',R('2,4,6,8,13,15,18,21,25,27,34,36,37,38,40,45,65,68,69,71,76,86,88,94,101,103,105,110,112,115,118,119,120,128,135,137,144,150,156,158,161,164,180,183,184,187,194,197,202'))
put('R','intergranular',R('142,143,214,220,221,222'));put('R','dimple',[345])
put('R','polymer_brittle',R('3,24,26,31,37,38,39,43,44,45,48,49,60,69,72,73,74,79,105,106,108,113,131,132,133,144,145,160,180,181,229,230,238,240,245,248,249,258,260,263,276,277,278,299,300,301,303,304,347,349,368,370,380,382,383,384,406'))
put('R','polymer_ductile',R('20,22,30,32,42,61,90,92,99,100,101,104,137,150,184,187,200,203,208,211,265,267,308,322,324,356,358,359,363,364,365,401,419,428,429,440,441,442'))
put('R','cannot_tell',R('2,5,54,63,80,81,86,87,110,124,125,128,129,135,136,138,139,149,158,159,162,163,176,177,178,209,210,233,250,251,252,261,264,266,273,280,281,283,298,305,309,323,329,331,332,333,343,369,372,378,379,381,392,393,404,405,407,413,420,422,435,443'))
put('T','fatigue',[9,27,30,31]);put('U','fatigue',[5,20]);put('T','dimple',[2,5,35,37]);put('U','dimple',[4,8,13,53,63,64,75,76])
put('T','cannot_tell',[0,1,7,8,10,11,13,14,16,18,22,25,29,32]);put('U','cannot_tell',[0,2,12,14,19,26,30,36,42,48,50,59,65,71,78])
pa=json.load(open('pa12.json'))
A=[]
for j,p in enumerate(pa[:64]):A.append(dict(id=f'pa12_{j:02d}',path=p))
put('A','polymer_ductile',[3,11,38,41,48]);put('A','cannot_tell',[0,2,5,8,15,17,21,29,32,35,39,42,45,46,52,54,58])
V=json.load(open('cand_v.json'))
put('V','fatigue',R('5,6,7,23,34,35,36,41,45,49,57,76,77,78,79,80,90,107,113,116,120,121,128,129,130,131,132,139,140,141,142'))
put('V','intergranular',[46,82]);put('V','dimple',[24,56])
put('V','cannot_tell',R('8,9,10,15,22,26,27,42,43,61,81,83,84,87,88,97,102,119,136,137,145'))
# second pass over the class sheets
for t,ids in dict(M=[163,351,353,2,150,164,247,285,291,319,257,258,261],N=[53,58],R=[3,31,60,160,258,299,300,406,368,380,99,100,42,61]).items(): put(t,'cannot_tell',ids)
put('M','cleavage',[162])
box={('V',45):(.42,.25,.55),('V',90):(0,.3,.7),('V',113):(.1,.5,.5),('V',128):(0,0,.85),('N',9):(0,.3,.42),('N',16):(0,.42,.55),('N',17):(0,.55,.42),('M',257):(0,.36,.58),('N',53):(0,.45,.48),('N',58):(0,.12,.45),('M',72):(0,.03,.45),('M',52):(0,.0,.55),('M',332):(0,.5,.5),('M',261):(0,.45,.52),('M',114):(0,.55,.42),('M',258):(.42,.05,.32),('R',99):(.0,.0,.9),('R',101):(.3,.15,.6),('R',104):(0,.2,.8)}
seen={};src={'M':M,'N':N,'S':S,'R':Q,'T':T,'U':U,'A':A,'V':V};rows=[]
out='mmi/data/fracture/crops/'
for f in glob.glob(out+'*'): os.remove(f)
import warnings
for (t,i),c in sorted(L.items()):
    p=src[t][i];k=p['id']
    if t=='A':
        g=cv2.imread(p['path'],0);h,w=g.shape;s=int(min(h,w)*.85);g=cv2.resize(g[10:10+s,(w-s)//2:(w-s)//2+s],(384,384),interpolation=cv2.INTER_AREA)
        sp=p['path'].split('/')[-2];r=dict(source='zenodo_7039989',group='pa12_'+sp,file='/'.join(p['path'].split('/')[-3:]),licence='CC BY 4.0',url='https://doi.org/10.5281/zenodo.7039989',material='PA12')
    else:
        g=cv2.imread(f'crops/{k}.png',0)
        if t=='S':
            b=p['base'].split('_');r=dict(source='zenodo_15510590',group='ssrt_'+b[0]+'_'+b[1],file=k[5:]+'.png',licence='CC BY 4.0',url='https://doi.org/10.5281/zenodo.15510590',material='steel '+b[0],atmosphere=b[1],depositor_label=p['depositor'])
        elif t in 'TU': r=dict(source='zenodo_18666995',group='ti64_'+p['sample'],file=f"Sample{p['sample']}_SE.tif x={p['x']} y={p['y']} size={p['size']}",licence='CC BY 4.0',url='https://doi.org/10.18126/qpb3-7246',material='Ti-6Al-4V')
        else: r=dict(source='pmc_figures',group='PMC'+p['pmc'],file=k,licence=p['licurl'],url='https://doi.org/'+p['doi'],material=p['title'],caption=p['caption'][:600],figure=p['fig'])
    if (t,i) in box:
        x,y,s=[int(v*384) for v in box[(t,i)]];g=cv2.resize(g[y:y+s,x:x+s],(384,384),interpolation=cv2.INTER_CUBIC)
    r['subcrop']=str(box.get((t,i),''));r.update(sheet=f'{t}{i}',label_1=c);rows.append(r)
    r['_g']=g
import random
random.seed(11);random.shuffle(rows)
for n,r in enumerate(rows):
    r['crop']=f'c{n:04d}.png';cv2.imwrite(out+r['crop'],r.pop('_g'))
import pandas as pd
d=pd.DataFrame(rows);d.to_csv('mmi/data/fracture/labels.csv',index=False)
print(len(d));print(pd.crosstab(d.label_1,d.source));print(d.groupby('label_1').group.nunique())
