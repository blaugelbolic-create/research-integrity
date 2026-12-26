"""Reproduce partial source-binding and test field-coverage guard.
The full witness records are CONTROL copies of known hand-normalized relations with explicit register refinements, not independent automatic judgments.
"""
import collections,copy,itertools,json,pathlib,re,sys
from rie.field_integrity import REQUIRED,check_source_fields,guarded_certificate,witness_seal,next_source_review
from rie.relation_certificate import digest,seal
from source_binding_dev import extract
root=pathlib.Path('experiments/typed-relations/reviews.json');rows=json.loads(root.read_text());families=list({r['family']:r for r in rows}.values());log=[];C=collections.Counter();
def span(doc,start,end):return {'start':start,'end':end,'quote':doc[start:end]}
def qty_anchor(doc,at,literal):
 q=at['quote'];p=re.search(r'(?<![\d.,])'+re.escape(literal)+r'(?!\d|[.,]\d)',q)
 assert p,(q,literal);return span(doc,at['start']+p.start(),at['start']+p.end())
def partial_source(doc):
 w=[]
 for i,c in enumerate(extract(doc)):
  a=span(doc,c['start'],c['end']);q=qty_anchor(doc,a,c['literal']);w.append(dict(id=f'candidate-{i}',anchor=a,quantity_anchor=q,confirmed_binding=True,fields={'key.'+c['field']:c['label'],'op':c['op'],'parts':[dict(literal=c['literal'],unit=c['unit'])]}))
 return dict(format='rie-field-review-v1',domain='source',document_sha256=digest(doc),declared_reviewer='Oliver user-supplied development extractor; not independent validated semantic reviewer',coverage_complete=False,witnesses=w)
def check(r,sr,rev):return check_source_fields(r['source'],sr,rev,witness_seal(r['source'],rev))
# Register taxonomy is manually refined for controls, NOT automatically inferred.
modes={'sfdoc12779444':'reported_observation','sfdoc13519661':'reported_observation','sfdoc13768432':'reported_statistical_estimate','sfdoc5912283':'reported_observation','census2020':'reported_administrative_count','unhcr2025':'reported_statistical_estimate','noaa2025':'reported_statistical_estimate','apollo11':'reported_document_record'}
def refine(r):
 r=copy.deepcopy(r);m=modes[r['family']];m+='|reported_estimate' if m=='reported_statistical_estimate' else '|reported_point'
 for f in r['source_review']['facts']:f['key']['register']=m
 for a in r['claim_review']['atoms']:
  for t in a['terms']:t['key']['register']=m
 r['approved']={'source':seal('source',r['source'],r['source_review']),'claim':seal('claim',r['claim'],r['claim_review'])};return r
# A complete witness control copies the full audited normalization to model a correct second review. NOT an independent review.
def complete_control(r):
 doc=r['source'];w=[]
 for i,f in enumerate(r['source_review']['facts']):
  a=f['anchor'];q=qty_anchor(doc,a,f['parts'][0]['literal']) if len(f['parts'])==1 else a
  fs={'key.'+k:v for k,v in f['key'].items() if k!='register'};mode,certainty=f['key']['register'].split('|');fs.update({'register.mode':mode,'register.certainty':certainty},op=f['op'],parts=f['parts'])
  w.append(dict(id=f'control-{i}',anchor=a,quantity_anchor=q,confirmed_binding=True,fields=fs))
 return dict(format='rie-field-review-v1',domain='source',document_sha256=digest(doc),declared_reviewer='SYNTHETIC full known-field control; not independent semantic evidence',coverage_complete=True,witnesses=w)
for r0 in families:
 r=refine(r0);source=r['source'];sr=r['source_review'];partial=partial_source(source);rp=check(r,sr,partial);assert rp['status']=='OPEN';C['partial_original_open']+=1
 for fact in rp['facts']:
  C[('partial_field',fact['status'])]+=1
  for k,v in fact['fields'].items():C[('coverage',v['state'])]+=1
 assert 'register.mode' in next_source_review(source,rp)['fields_to_review']
 control=complete_control(r);rc=check(r,sr,control);assert rc['status']=='MATCH',rc;C['complete_control_match']+=1
 for i,j in itertools.combinations(range(len(sr['facts'])),2):
  if sr['facts'][i]['key']['dimension']!=sr['facts'][j]['key']['dimension']:continue
  mutant=copy.deepcopy(sr);mutant['facts'][i]['key'],mutant['facts'][j]['key']=mutant['facts'][j]['key'],mutant['facts'][i]['key'];status=check(r,mutant,partial)['status'];C['swap_detected' if status=='CONFLICT' else 'swap_open']+=1
 for i,f in enumerate(sr['facts']):
  # User's report has 18 recognized one-part facts; composite duration adds one additional control.
  mutant=copy.deepcopy(sr);mutant['facts'][i]['key']['register']='reported_hypothetical|conditional';p=check(r,mutant,partial);z=check(r,mutant,control)
  assert p['status']=='OPEN';assert z['status']=='CONFLICT';C['register_mutation_partial_open']+=1;C['register_mutation_full_control_conflict']+=1
  # Recompute the *first* approval deliberately, never the independent witness pin.
  cl=next(x for x in rows if x['family']==r['family']);cl=refine(cl);ap=dict(cl['approved']);ap['source']=seal('source',source,mutant)
  a=guarded_certificate(source,cl['claim'],mutant,cl['claim_review'],ap,partial,witness_seal(source,partial));b=guarded_certificate(source,cl['claim'],mutant,cl['claim_review'],ap,control,witness_seal(source,control))
  assert a['status']==b['status']=='OPEN' and not a['overwrite'] and not b['overwrite'];C['wrong_approved_not_released']+=2
  certain=copy.deepcopy(sr);mode,confidence=certain['facts'][i]['key']['register'].split('|');certain['facts'][i]['key']['register']=mode+'|uncertain';assert check(r,certain,partial)['status']=='OPEN' and check(r,certain,control)['status']=='CONFLICT';C['certainty_mutation_partial_open_full_conflict']+=1
 # Removing an expected source fact cannot produce a field-complete result; missing witnesses stay OPEN.
 if len(sr['facts'])>1:
  m=copy.deepcopy(sr);m['facts'].pop();assert check(r,m,control)['status']=='OPEN';C['missing_fact_gate']+=1
 log.append(dict(family=r['family'],partial=rp,control=rc,open_review=next_source_review(source,rp)))
# All 32 claims via typed gate in two development modes. Partial no pass; full controlled reference deterministic matches.
refs={c['id']:c['expected'] for row in json.loads(pathlib.Path('experiments/commitment-holdout/fixtures.json').read_text())['rows'] for c in row['cases']}
for r0 in rows:
 r=refine(r0);partial=partial_source(r['source']);control=complete_control(r)
 args={k:r[k] for k in ('source','claim','source_review','claim_review','approved')}
 a=guarded_certificate(**args,independent_source_review=partial,approved_witness_digest=witness_seal(r['source'],partial));b=guarded_certificate(**args,independent_source_review=control,approved_witness_digest=witness_seal(r['source'],control))
 assert a['status']=='OPEN' and b['status']==refs[r['id']] and not b['overwrite'];C['actual_partial_open']+=1;C['control_conditional_match']+=1
summary={str(k):v for k,v in C.items()};print(json.dumps(summary,indent=2));pathlib.Path('experiments/field-integrity/field-results.json').write_text(json.dumps({'summary':summary,'detail':log},indent=2,ensure_ascii=False))
