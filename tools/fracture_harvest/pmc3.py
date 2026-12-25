import json,urllib.request,urllib.parse,time,os
CC='AND "cc by license"[filter]'
q={'ig2':f'("intergranular fracture"[Abstract] OR "intergranular cracking"[Abstract] OR "intergranular embrittlement"[Abstract] OR "grain boundary embrittlement"[Abstract] OR "grain boundary decohesion"[Abstract]) {CC}',
'ig3':f'(tungsten[Title] OR molybdenum[Title] OR "liquid metal embrittlement"[Title] OR "temper embrittlement"[Body - All Words] OR sensitization[Title]) AND intergranular[Body - All Words] AND fracture[Body - All Words] {CC}',
'fs2':f'("fatigue crack"[Title] OR "fatigue behavior"[Title] OR "fatigue behaviour"[Title] OR "fatigue life"[Title] OR "fatigue fracture"[Title] OR "fatigue failure"[Title]) AND (striations[Body - All Words] OR striation[Body - All Words] OR "beach marks"[Body - All Words]) AND SEM[Body - All Words] {CC}',
'fail':f'"failure analysis"[Title] AND ("beach marks"[Body - All Words] OR striations[Body - All Words] OR intergranular[Body - All Words]) {CC}'}
for k,x in q.items():
    d=json.load(urllib.request.urlopen('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urllib.parse.urlencode({'db':'pmc','term':x,'retmax':600,'retmode':'json','sort':'relevance'}),timeout=60))['esearchresult'];print(k,d['count']);json.dump(d['idlist'],open(f'pmc_{k}.json','w'));time.sleep(2)
