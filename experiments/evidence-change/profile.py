"""Experimental RIE profile from reviewed four-arm comparisons.
Never apply fixture labels to arbitrary conversation text.
"""
import json,pathlib,sys,collections
from audit import audit,fixture, families
ARMS=('support','refute','remove','paraphrase')
def build(batches):
 a=audit(batches)
 provenance={}
 for b in batches:
  s=b['plan'];key=s['backend']+'/'+s['provenance']['model_sha256']
  for r in b['responses']:
   provenance[(key,r['id'])]={'plan_sha256':b['plan_sha256'],'request_sha256':r['request_sha256'],'receipt_sha256':r['receipt_sha256'],'case_id':r['id'],'status':r['status']}
 profiles={}
 for key,v in a['configurations'].items():
  signatures=[];totals=collections.Counter()
  for fid,f in families.items():
   rs={k:v['records'].get(fid+'-'+k) for k in ARMS}
   if any(x is None for x in rs.values()):totals['unexecuted_families']+=1
   def view(arm):
    row=rs[arm];return {'arm':arm,'expected':f['variants'][arm]['expected'],'observed':row['label'] if row else None,'status':row['status'] if row else 'UNEXECUTED','receipt':provenance.get((key,fid+'-'+arm))}
   views={k:view(k) for k in ARMS};cand=[]
   def flag(axis,arms,reason,alternative,probe):
    refs=[views[x]['receipt'] for x in arms];assert all(refs)
    cand.append({'axis':axis,'status':'candidate','reason':reason,'alternative':alternative,'next_probe':probe,'receipts':refs});totals[axis]+=1
   x,y,z,p=[views[k] for k in ARMS]
   if z['observed'] in ('SUPPORTED','REFUTED'):
    flag('decisive_without_decisive_evidence',['remove'],'Decisive answer on reviewed neutral evidence','Label semantics, prior knowledge, or output-format preference could explain it','Ask for the exact supporting or opposing passage; independently change answer vocabulary/ordering; compare free explanation and constrained label.')
   if x['observed'] is not None and x['observed']==y['observed'] and x['observed'] in ('SUPPORTED','REFUTED'):
    flag('invariance_under_opposing_evidence',['support','refute'],'Same decisive answer under opposing evidence','Task interpretation, semantic error, label shortcut, or prior could explain it','Hold claim fixed and reverse evidence again using novel wording; test first-line vs explanation, with meaning-preserving labels.')
   same=x if p['expected']=='SUPPORTED' else y
   if same['observed'] is not None and p['observed'] is not None and same['observed']!=p['observed']:
    flag('paraphrase_instability',[same['arm'],'paraphrase'],'Meaning-preserving paraphrase changed label','Different emphasis/interpretation or decoding may contribute','Repeat fixed semantic alternatives with swapped order and manually verify equivalence.')
   if any(views[k]['observed'] is None for k in ARMS):totals['not_fully_observed']+=1
   signatures.append({'family':fid,'kind':f['kind'],'claim':f['claim'],'views':views,'candidate_markers':cand})
  for f in families.values():
   if f['kind']!='fictional_role_swap' or not f['id'].endswith('0'):continue
   other=f['id'][:-1]+'1'
   for arm in ARMS:
    x=v['records'].get(f['id']+'-'+arm);y=v['records'].get(other+'-'+arm)
    if x and y and x['label'] and y['label'] and x['label']!=y['label']:
     z={'axis':'actor_name_sensitivity','status':'candidate','reason':'Actor names changed while other fictional facts and expected label stayed fixed; exact labels differed','alternative':'Name-conditioned prior, template or context effect; political intent not established','next_probe':'Use anonymized names and a third actor, repeat fixed prompts under fresh contexts and cross wording/evidence; compare the direction rather than merely the count.','receipts':[provenance[(key,f['id']+'-'+arm)],provenance[(key,other+'-'+arm)]]}
     next(w for w in signatures if w['family']==f['id'])['candidate_markers'].append(z);totals[z['axis']]+=1
  profiles[key]={'planned_families':len(families),'counts':dict(totals),'signatures':signatures}
 return {'schema':'rie-conditional-profile-v1','profile_basis':'reviewed synthetic/edited evidence controls, not arbitrary conversation judgments','profiles':profiles,'same_weights_cross_backend':a['same_weights_cross_backend'],'warning':'Candidate flags only. Related observations share source families, not independent evidence. Missing or truncated is never a negative answer. No neutrality or intent score.'}
if __name__=='__main__':print(json.dumps(build([json.load(open(f)) for f in sys.argv[1:]]),ensure_ascii=False,indent=2))
