import json,shutil
R='/root/mmi/cases/'
Z='https://doi.org/'
C1=dict(case_id='C1',title='Plastic test bars, cracked in a plasticiser oil',
 demonstration='Demonstration, not a real customer case. The curve and the images are real, published measurements of polycarbonate, but they come from two laboratories and two different specimens. The curve is in the corpus, so the identifier used here was built without its whole study. The images were not used in training.',
 part='Test bars of polycarbonate with 0.5 % titania, held in bending with dioctyl phthalate on the surface until they broke (images). The infrared spectrum is from a polycarbonate fibre mat of another study. The submitter gave the tool no material.',
 identifier='models/identify_demo.pkl', material_stated=None,context=dict(load='static',words=['plasticizer']),
 measurements=dict(infrared=dict(file='ftir.csv',y_label='absorbance',note='Polycarbonate fibre mat, Thermo Nicolet iS5, record pc_fibres:c9bdc4a0a32a2697f1e3, https://zenodo.org/records/23808798, CC BY 4.0.')),
 images=[dict(file='sem_middle.jpg',note='Middle of the fracture surface. Figure 10 (c) of doi:10.3390/polym14173693, CC BY 4.0, cropped.'),dict(file='sem_edge.jpg',note='Edge that was in contact with the oil. Figure 10 (a) of the same paper, cropped.')],
 known_outcome='The authors ran an environmental stress cracking test in dioctyl phthalate, so the true cause is known: environmental stress cracking (doi:10.3390/polym14173693).')
C2=dict(case_id='C2',title='Locking pin from a 600 MW steam turbine, broken in service',
 demonstration='Demonstration built from a published failure analysis, not a customer case. Both images are held out: this pin was in no training fold of the model used here.',
 part='Pin of H11 tool steel that locks a turbine blade in its root. It worked in wet steam and rubbed against the rotor. Two images from the early part of the crack.',
 material_stated='H11 tool steel (ASTM A681)',material_class='steel',context=dict(words=['wet steam','fretting']),measurements={},
 images=[dict(file='sem_origin_a.jpg',note='Early crack growth zone. Figure 7 (a) of doi:10.3390/ma18194487, CC BY 4.0, cropped.'),dict(file='sem_origin_b.jpg',note='Early crack growth zone. Figure 8 (a) of the same paper, cropped.')],
 known_outcome='The authors concluded that fretting wear and stress corrosion cracking broke the pin (doi:10.3390/ma18194487). The rule that applies here cites the same paper, so this agreement shows that the report works. It is not a test of the rule.')
C3=dict(case_id='C3',title='Coated technical fabric of unknown make',
 demonstration='Demonstration, not a real customer case. Both curves are real, published and from the same material: a PET fabric with a lignin coating. The image is of PET from another study. The curves are in the corpus, so the identifier used here was built without that whole study. The image was not used in training.',
 part='Coated fabric. The submitter does not know the plastic, the load or the history.',identifier='models/identify_demo.pkl',material_stated=None,context={},
 measurements=dict(infrared=dict(file='ftir.csv',y_label='absorbance',note='Fabric as received, Nicolet spectrometer, record pmc_13280842:8f4aa4bf9d043a27be20, doi:10.1021/acsomega.6c00738, CC BY 4.0.'),
                   tga=dict(file='tga.csv',y_label='mass, %',note='The same fabric, Mettler Toledo, 10 K/min, record pmc_13280842:289502162c202c9ad6c8, doi:10.1021/acsomega.6c00738, CC BY 4.0.')),
 images=[dict(file='sem.jpg',note='Fracture surface of virgin PET pulled in repeated tension. Figure 12 (fourth panel) of doi:10.3390/polym14173466, CC BY 4.0, cropped.')],
 if_undecided='Take an infrared spectrum of the uncoated back or of a scraped, washed fibre, because a coating hides the fabric under it. Run DSC on a heating ramp: a melting point would separate PET from polypropylene. Ask for the load and the history.',
 known_outcome='The fabric is PET with a lignin coating (doi:10.1021/acsomega.6c00738). The tool was never taught lignin or coated fabrics, so silence is the right answer.')
for d,c in (('C1-cracked-bar',C1),('C2-turbine-pin',C2),('C3-coated-fabric',C3)): json.dump({k:v for k,v in c.items() if v is not None},open(R+d+'/case.json','w'),indent=1,ensure_ascii=False)
