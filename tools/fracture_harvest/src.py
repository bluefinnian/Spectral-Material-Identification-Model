import pandas as pd,json,re
R='/root/mmi/';d=pd.read_csv(R+'data/fracture/labels.csv');pan={p['pmc']:p for p in json.load(open('/root/panels.json'))}
n=lambda s:len(d[d.source==s])
L=['','## Images of fracture surfaces','','Added 2026-12-25 for the fracture classifier. The labelled crops are in `data/fracture/crops`, each with its source file, figure and licence in `data/fracture/labels.csv`. Crops are cut, scaled and turned to grey.','',
'| Set | Where | Licence as the record states it | Crops used | Note |','|---|---|---|---|---|',
f'| Steels broken in slow strain rate tests | https://zenodo.org/records/15510590 | "Licence: CC-BY 4.0" (its text file); Zenodo field cc-by-4.0 | {n("zenodo_15510590")} | It also holds the depositors\' own labels (Ductile, Brittle, Mixed), kept as `depositor_label` and not used for label 1 |',
f'| Ti-6Al-4V fatigue fracture surfaces | https://zenodo.org/records/18666995, doi:10.18126/qpb3-7246 | Zenodo field cc-by-4.0 | {n("zenodo_18666995")} | Secondary electron scans of samples 2b, 3, 6 and 7. BSE and interferometry were not used |',
f'| Polyamide 12 fracture surfaces | https://zenodo.org/records/7039989 | Zenodo field cc-by-4.0 | {n("zenodo_7039989")} | PA2200 and PA3200GF |',
f'| Figures from {d[d.source=="pmc_figures"].group.nunique()} open-access papers | PubMed Central open data bucket, `pmc-oa-opendata` | Creative Commons Attribution, quoted for each paper below | {n("pmc_figures")} | Captions that say reprinted, reproduced or with permission were left out |',
'| NFFA-EUROPE SEM set | mirror https://huggingface.co/datasets/l11p/nffa-europe-sem-dataset of doi:10.23728/b2share.e344a8afef08463a855ada08aadbf352 | "Creative Commons Attribution (CC-BY)" on the B2SHARE page; the mirror\'s own card says "other" | 0 | 1,681 images, off-topic test only, not stored in this repository |','',
'Looked at and not used: NiTi wire fatigue overviews (Zenodo 14653769, CC BY 4.0, no visible mode) and 316L hydrogen fractographs (Zenodo 19813205, CC BY 4.0, not needed). Not reached, because this machine may not open the sites: MgAl2O4 fracture set (doi:10.18126/vu60-4htj, no licence stated in DataCite), Mendeley zw2z7cpgss and jgd2f596dd (both CC BY 4.0), DoITPoMS micrographs.','',
'### Papers whose figures were used','','| PMC | DOI | Licence text in the article file | Crops |','|---|---|---|---|']
bad=[]
for g,x in d[d.source=='pmc_figures'].groupby('group'):
    q=re.sub(r'\s+',' ',pan[g[3:]]['lic']).replace('|','/').strip();u=pan[g[3:]]['licurl'];q=re.sub(r'https?://\S+','',q)
    m=re.search(r'[^.]*(Creative Commons|CC BY)[^.]*(?:\d\.\d)?[^.]*',q);t=(m[0].strip() if m else q[:160])[:230]
    t=f'"{t}"' if t else 'licence link only:'
    L.append(f'| {g} | {x.url.iloc[0].replace("https://doi.org/","")} | {t} {u} | {len(x)} |')
L+=['','### Data shown in the three demonstration cases','','| Case | What | Source | Licence |','|---|---|---|---|',
'| C1 | infrared spectrum | https://zenodo.org/records/23808798 | CC BY 4.0 |','| C1 | two SEM images | Figure 10 of doi:10.3390/polym14173693 | CC BY 4.0 |','| C2 | two SEM images | Figures 7 and 8 of doi:10.3390/ma18194487 | CC BY 4.0 |','| C3 | infrared and TGA curves | doi:10.1021/acsomega.6c00738 | CC BY 4.0 |','| C3 | SEM image | Figure 12 of doi:10.3390/polym14173466 | CC BY 4.0 |']
s=open(R+'data/SOURCES.md').read().split('\n## Images of fracture surfaces')[0].rstrip()+'\n';open(R+'data/SOURCES.md','w').write(s+'\n'.join(L)+'\n');print(len(L),bad);print('\n'.join(L[18:24]))
# cases
