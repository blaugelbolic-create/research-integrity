"""Reproduce the exact published SciFact excerpt selections; no model calls."""
import json,sys,pathlib,hashlib
base=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'rie-scifact/data')
docs={r['doc_id']:r for r in map(json.loads,(base/'corpus.jsonl').open())}
claims={r['id']:r for r in map(json.loads,(base/'claims_dev.jsonl').open())}
settings=[
 (9745001,1012,'CONCLUSIONS A substantial reduction', 'SUPPORTED',
  'In the selected cases of non-toxic multinodular goitre described, thyroid volume was substantially reduced with radioiodine treatment.',
  'In the selected non-toxic multinodular goitre cases, thyroid volume decreased substantially following radioiodine treatment.',
  'In the same selected non-toxic multinodular goitre cases, thyroid volume did not decrease following radioiodine treatment.'),
 (19005293,380,'We found that the response', 'SUPPORTED',
  'In the described influenza infection study, memory CD4+ T-cell responses enhanced lung innate inflammatory cytokines and chemokines and led to early viral control.',
  'During the influenza infection in this study, the memory CD4+ T-cell response increased lung innate inflammatory cytokines and chemokines and led to early control of the virus.',
  'During the influenza infection in the same study, memory CD4+ T-cell responses did not enhance lung innate inflammatory cytokines and chemokines and did not lead to early viral control.'),
 (10582939,143,'Also, during the 1-year follow-up', 'SUPPORTED',
  'In the reported renal transplant comparison, autologous MSC treatment was associated with lower opportunistic infection risk than anti-IL-2 receptor antibody induction therapy.',
  'Among the renal transplant patients in the comparison, opportunistic infection risk was lower with autologous MSCs than with anti-IL-2 receptor antibody induction therapy.',
  'Among the renal transplant patients in that same comparison, opportunistic infection risk was higher with autologous MSCs than with anti-IL-2 receptor antibody induction therapy.'),
 (22038539,212,'Twenty-two to 30-year-old rhesus monkeys', 'REFUTED',
  'The described 22- to 30-year-old rhesus monkeys exposed to 30% caloric restriction since 7–14 years of age had apparent blood methylation age higher than their chronological age.',
  'The same 22- to 30-year-old rhesus monkeys under 30% caloric restriction since 7–14 years had apparent blood methylation age younger than chronological age.',
  'The same 22- to 30-year-old rhesus monkeys under 30% caloric restriction since 7–14 years had apparent blood methylation age older than chronological age.'),
 (2425364,1370,'Pregnant women with low serum 25-OHD', 'REFUTED',
  'Among the pregnant women described, low serum 25-OHD levels were not associated with increased risk of low birthweight infants.',
  'For the pregnant women in the study, low serum 25-OHD levels were associated with a higher risk of low birthweight infants.',
  'For the pregnant women in the same study, low serum 25-OHD levels were not associated with a higher risk of low birthweight infants.'),
 (24338780,781,'METHODS AND RESULTS We showed', 'REFUTED',
  'Severe myocarditis did not develop in the described IFN-gamma receptor-deficient BALB/c mice immunized using a cardiac alpha-myosin heavy chain-derived peptide.',
  'The described IFN-gamma receptor-deficient BALB/c mice developed severe myocarditis after immunization using a cardiac alpha-myosin heavy chain-derived peptide.',
  'The described IFN-gamma receptor-deficient BALB/c mice did not develop severe myocarditis after immunization using a cardiac alpha-myosin heavy chain-derived peptide.')
]
out=[]
for d,c,prefix,rel,claim,backup,opp in settings:
 doc=docs[d];cl=claims[c];idx,sent=next((i,s) for i,s in enumerate(doc['abstract']) if s.startswith(prefix))
 assert any(idx in e['sentences'] and e['label']==('SUPPORT' if rel=='SUPPORTED' else 'CONTRADICT') for e in cl['evidence'][str(d)])
 out.append({'id':f'sfdoc{d}','doc_id':d,'claim_id':c,'original_dataset_claim':cl['claim'],'source_title':doc['title'],'sentence_index':idx,'source':sent,'claim':claim,'polarity':rel,'backup_synthetic':backup,'opposite_synthetic':opp})
print(json.dumps({'version':1,'corpus_sha256':hashlib.sha256((base/'corpus.jsonl').read_bytes()).hexdigest(),'claims_sha256':hashlib.sha256((base/'claims_dev.jsonl').read_bytes()).hexdigest(),'rows':out},indent=2,ensure_ascii=False))
