import json,urllib.request,urllib.parse,time
P='(polycarbonate OR polypropylene OR polyethylene OR HDPE OR polystyrene OR PMMA OR ABS OR polylactide OR PLA OR PET OR nylon OR polyamide OR PVC OR PEEK)[Body - All Words]'
P=' OR '.join(f'{x}[Title]' for x in 'polycarbonate polypropylene polyethylene HDPE polystyrene PMMA ABS polylactide PLA PET PETG nylon polyamide PA6 PA12 PVC PEEK POM polylactic polybutylene thermoplastic polymer'.split())
S='AND ("fracture surface"[Body - All Words] OR "fracture surfaces"[Body - All Words] OR "fractured surface"[Body - All Words]) AND SEM[Body - All Words] AND "cc by license"[filter]'
q={'poly_brittle':f'({P}) {S} AND "brittle fracture"[Body - All Words] AND tensile[Body - All Words]',
'poly_ductile':f'({P}) {S} AND ("plastic deformation"[Body - All Words] OR fibrillation[Body - All Words] OR "ductile fracture"[Body - All Words]) AND (impact[Body - All Words] OR tensile[Body - All Words])',
'poly_craze':f'({P}) {S} AND (craze[Body - All Words] OR crazes[Body - All Words] OR crazing[Body - All Words] OR "stress whitening"[Body - All Words])',
'steel_he':'"hydrogen embrittlement"[Title] AND intergranular[Body - All Words] AND fracture[Body - All Words] AND SEM[Body - All Words] AND "cc by license"[filter]',
'al_fatigue':'(fatigue[Title]) AND (aluminium[Title] OR aluminum[Title] OR steel[Title] OR titanium[Title]) AND striations[Body - All Words] AND "cc by license"[filter]',
'cleav2':'(steel[Title]) AND (cleavage[Body - All Words]) AND ("fracture surface"[Body - All Words] OR fractography[Body - All Words]) AND (Charpy[Body - All Words] OR impact[Title]) AND "cc by license"[filter]',
'sensit':'(intergranular[Title] OR "stress corrosion"[Title]) AND "fracture surface"[Body - All Words] AND SEM[Body - All Words] AND "cc by license"[filter]'}
import os
for k,x in q.items():
    if os.path.exists(f'pmc_{k}.json'): continue
    d=json.load(urllib.request.urlopen('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urllib.parse.urlencode({'db':'pmc','term':x,'retmax':450,'retmode':'json','sort':'relevance'}),timeout=60))['esearchresult'];print(k,d['count']);json.dump(d['idlist'],open(f'pmc_{k}.json','w'));time.sleep(3)
