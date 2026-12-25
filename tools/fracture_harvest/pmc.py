import json,urllib.request,urllib.parse,time
qs={'craze':'(craze[Body - All Words] OR crazing[Body - All Words]) AND "fracture surface"[Body - All Words] AND polymer[Body - All Words] AND "cc by license"[filter]',
'pc_esc':'"environmental stress cracking"[Body - All Words] AND fracture[Body - All Words] AND "cc by license"[filter]',
'ductile_tearing':'"ductile tearing"[Body - All Words] AND "fracture surface"[Body - All Words] AND polymer[Body - All Words] AND "cc by license"[filter]',
'intergranular':'"intergranular fracture"[Body - All Words] AND "fracture surface"[Body - All Words] AND SEM[Body - All Words] AND "cc by license"[filter]',
'striations':'"fatigue striations"[Body - All Words] AND SEM[Body - All Words] AND "cc by license"[filter]',
'cleavage':'"cleavage fracture"[Body - All Words] AND steel[Body - All Words] AND "river patterns"[Body - All Words] AND "cc by license"[filter]'}
for k,q in qs.items():
    u='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urllib.parse.urlencode({'db':'pmc','term':q,'retmax':300,'retmode':'json','sort':'relevance'})
    d=json.load(urllib.request.urlopen(u,timeout=60))['esearchresult'];print(k,d['count'],d['idlist'][:3]);json.dump(d['idlist'],open(f'pmc_{k}.json','w'));time.sleep(.5)
