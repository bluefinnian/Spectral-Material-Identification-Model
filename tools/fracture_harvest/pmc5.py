import json,urllib.request,urllib.parse,time
CC='AND "cc by license"[filter]'
F='("intergranular fracture"[Body - All Words] OR "intergranular facets"[Body - All Words] OR "intergranular crack"[Body - All Words])'
q={'s5':f'{F} AND (hydrogen[Title] OR embrittlement[Title] OR "stress corrosion"[Title] OR molybdenum[Title] OR grain[Title]) {CC}',
's6':f'{F} AND (superalloy[Title] OR creep[Title] OR "tungsten"[Title] OR "high-entropy"[Title] OR iron[Title] OR corrosion[Title]) AND "fracture surface"[Body - All Words] {CC}',
's7':f'"intergranular fracture"[Body - All Words] AND (alumina[Title] OR ceramics[Title] OR zirconia[Title] OR carbide[Title]) AND "fracture surface"[Body - All Words] {CC}'}
for k,x in q.items():
    d=json.load(urllib.request.urlopen('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urllib.parse.urlencode({'db':'pmc','term':x,'retmax':400,'retmode':'json','sort':'relevance'}),timeout=60))['esearchresult'];print(k,d['count']);json.dump(d['idlist'],open(f'pmc_{k}.json','w'));time.sleep(2)
