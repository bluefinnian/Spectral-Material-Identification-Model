import json,urllib.request,urllib.parse,time
CC='AND "cc by license"[filter]'
q={'s1':f'("fatigue striations"[Body - All Words] OR "fatigue striation"[Body - All Words]) {CC}','s2':f'("beach marks"[Body - All Words] OR "beach mark"[Body - All Words] OR beachmarks[Body - All Words]) AND fatigue[Body - All Words] {CC}',
's3':f'("rock candy"[Body - All Words] OR "rock-candy"[Body - All Words] OR "intergranular facets"[Body - All Words] OR "intergranular fracture surface"[Body - All Words] OR "sugar-like"[Body - All Words]) AND fracture[Body - All Words] {CC}',
's4':f'("intergranular fracture"[Body - All Words]) AND (alloy[Title] OR steel[Title] OR tungsten[Title] OR nickel[Title] OR aluminum[Title] OR aluminium[Title]) AND ("fracture surface"[Body - All Words] OR fractography[Body - All Words]) {CC}'}
for k,x in q.items():
    d=json.load(urllib.request.urlopen('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urllib.parse.urlencode({'db':'pmc','term':x,'retmax':900,'retmode':'json','sort':'relevance'}),timeout=60))['esearchresult'];print(k,d['count']);json.dump(d['idlist'],open(f'pmc_{k}.json','w'));time.sleep(2)
