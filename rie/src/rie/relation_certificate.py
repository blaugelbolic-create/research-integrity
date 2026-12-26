# SPDX-License-Identifier: AGPL-3.0-or-later
"""Conditional exact arithmetic over separately approved source and claim relations.
Not natural-language interpretation, evidence authentication, or world-truth verification.
"""
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib,json,re,sys
FIELDS=('entity','measure','population','period','baseline','register','dimension')
UNITS={'person':('count',F(1)),'million_person':('count',F(1000000)),
       'percent':('fraction',F(1,100)),'fraction':('fraction',F(1)),
       'ratio':('ratio',F(1)),'second':('duration',F(1)), 'minute':('duration',F(60)),
       'hour':('duration',F(3600)), 'day':('duration',F(86400)),
       'mile':('length',F(201168,125)), 'km':('length',F(1000)),
       'delta_C':('temperature_difference',F(1)), 'delta_F':('temperature_difference',F(5,9)),
       'bool':('boolean',F(1))}
OPS={'eq','ne','gt','ge','lt','le'}
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def seal(kind,doc,review):return digest(['rie-relation-certificate-v1',kind,doc,review])
def key(k):
 if not isinstance(k,dict) or set(k)!=set(FIELDS) or any(not isinstance(k[x],str) or not k[x].strip() for x in FIELDS):raise ValueError('reviewed complete relation identity required')
 if k['dimension'] not in {x[0] for x in UNITS.values()}:raise ValueError('unsupported dimension')
 return tuple(k[x] for x in FIELDS)
def anchor(doc,a):
 if not isinstance(a,dict) or set(a)!={'start','end','quote'}:raise ValueError('exact anchor required')
 s,e,q=a['start'],a['end'],a['quote']
 if type(s)!=int or type(e)!=int or not 0<=s<e<=len(doc) or not isinstance(q,str) or doc[s:e]!=q:raise ValueError('anchor mismatch')
 return q
NUM=r'[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:/\d+)?'
def number(v):
 if not isinstance(v,str) or len(v)>80 or not re.fullmatch(NUM,v):raise ValueError('explicit bounded rational literal required')
 return F(v.replace(',',''))
def quantity(parts,dimension,quote):
 if not isinstance(parts,list) or not 1<=len(parts)<=8:raise ValueError('quantity parts')
 out=F(0)
 for p in parts:
  if set(p)!={'literal','unit'} or p['unit'] not in UNITS or UNITS[p['unit']][0]!=dimension:raise ValueError('dimension mismatch')
  literal=p['literal'];v=number(literal)
  if not re.search(r'(?<![\d.,])'+re.escape(literal)+r'(?!\d|[.,]\d)',quote):raise ValueError('numeric literal not in anchored text')
  if dimension=='boolean' and v not in (0,1):raise ValueError('boolean value')
  out+=v*UNITS[p['unit']][1]
 return out
@dataclass(frozen=True)
class I:
 lo: F|None=None
 hi: F|None=None
 lc: bool=False
 hc: bool=False
 def empty(self):return self.lo is not None and self.hi is not None and (self.lo>self.hi or (self.lo==self.hi and not(self.lc and self.hc)))
 def meet(self,o):
  l,lc=(o.lo,o.lc) if self.lo is None or (o.lo is not None and o.lo>self.lo) else (self.lo,self.lc)
  h,hc=(o.hi,o.hc) if self.hi is None or (o.hi is not None and o.hi<self.hi) else (self.hi,self.hc)
  if self.lo==o.lo:lc=self.lc and o.lc
  if self.hi==o.hi:hc=self.hc and o.hc
  return I(l,h,lc,hc)
 def scale(self,k):
  if k==0:return I(F(0),F(0),True,True)
  a,b=(None if self.lo is None else self.lo*k),(None if self.hi is None else self.hi*k)
  return I(a,b,self.lc,self.hc) if k>0 else I(b,a,self.hc,self.lc)
 def add(self,o):return I(None if self.lo is None or o.lo is None else self.lo+o.lo,None if self.hi is None or o.hi is None else self.hi+o.hi,self.lc and o.lc,self.hc and o.hc)
 def contains_zero(self):return (self.lo is None or self.lo<0 or (self.lo==0 and self.lc)) and (self.hi is None or self.hi>0 or (self.hi==0 and self.hc))
 def json(self):return dict(lo=None if self.lo is None else str(self.lo),hi=None if self.hi is None else str(self.hi),lo_closed=self.lc,hi_closed=self.hc)
def bound(op,v):
 if op=='eq':return I(v,v,True,True)
 if op in ('gt','ge'):return I(v,None,op=='ge',False)
 if op in ('lt','le'):return I(None,v,False,op=='le')
 raise ValueError('unsupported source bound')
def decide_range(i,op):
 if i.empty():return 'CONFLICT'
 if op=='eq':return 'SUPPORTED' if i.lo==i.hi==0 and i.lc and i.hc else 'REFUTED' if not i.contains_zero() else 'UNKNOWN'
 if op=='ne':return {'SUPPORTED':'REFUTED','REFUTED':'SUPPORTED','UNKNOWN':'UNKNOWN'}[decide_range(i,'eq')]
 if op in ('lt','le'):return decide_range(i.scale(F(-1)),{'lt':'gt','le':'ge'}[op])
 if op=='gt':
  if i.lo is not None and (i.lo>0 or i.lo==0 and not i.lc):return 'SUPPORTED'
  if i.hi is not None and i.hi<=0:return 'REFUTED'
 elif op=='ge':
  if i.lo is not None and i.lo>=0:return 'SUPPORTED'
  if i.hi is not None and (i.hi<0 or i.hi==0 and not i.hc):return 'REFUTED'
 else:raise ValueError('unsupported comparison')
 return 'UNKNOWN'
def evaluate(source,claim,source_review,claim_review,approved):
 """The approved digests must originate from separately controlled review storage.
    Returning SUPPORTED/REFUTED certifies only the normalized finite constraints.
    A mismatched or unreviewed translation never gets a definitive outcome.
 """
 if not isinstance(source,str) or not isinstance(claim,str) or len(source.encode())>2000000 or len(claim.encode())>200000:raise ValueError('bounded source/claim texts')
 if not isinstance(approved,dict) or approved.get('source')!=seal('source',source,source_review) or approved.get('claim')!=seal('claim',claim,claim_review):return {'status':'OPEN','reason':'review approval missing or changed','atoms':[],'truth_verified':False}
 if source_review.get('coverage') is not True or claim_review.get('coverage') is not True:return {'status':'OPEN','reason':'review coverage not established','atoms':[],'truth_verified':False}
 facts=source_review.get('facts');atoms=claim_review.get('atoms')
 if not isinstance(facts,list) or not isinstance(atoms,list) or not 0<len(atoms)<=64 or len(facts)>256:raise ValueError('bounded reviewed facts and constraints')
 by={}; evidence={}
 for f in facts:
  if set(f)!={'key','anchor','op','parts'}:raise ValueError('source fact structure')
  k=key(f['key']);q=anchor(source,f['anchor']);v=quantity(f['parts'],k[-1],q);i=bound(f['op'],v)
  by[k]=by[k].meet(i) if k in by else i;evidence.setdefault(k,[]).append({'anchor':f['anchor'],'bound':i.json(),'fact_digest':digest(f)})
 result=[]
 for atom in atoms:
  if set(atom)!={'anchor','op','terms','constant'} or atom['op'] not in OPS or not isinstance(atom['terms'],list) or not 1<=len(atom['terms'])<=16:raise ValueError('claim atom structure')
  q=anchor(claim,atom['anchor']);ks=[key(t['key']) for t in atom['terms']];dimension=ks[0][-1]
  if len({k[-1] for k in ks})!=1:raise ValueError('incompatible comparison dimensions')
  const=quantity(atom['constant'],dimension,q) if atom['constant'] else F(0)
  coeff={}
  for k,t in zip(ks,atom['terms']):
   if set(t)!={'key','coefficient'}:raise ValueError('term structure')
   # Only signed sums/differences of reviewed quantities; coefficient is explicit in approved claim review.
   c=number(t['coefficient']);coeff[k]=coeff.get(k,F(0))+c
  missing=[list(k) for k in coeff if k not in by];conflict=[list(k) for k in coeff if k in by and by[k].empty()]
  row={'claim_anchor':atom['anchor'],'operator':atom['op'],'source_witnesses':[{'key':list(k),'evidence':evidence[k]} for k in coeff if k in evidence], 'missing_keys':missing,'conflicting_keys':conflict}
  if conflict:row['status']='CONFLICT'
  elif missing:row['status']='UNKNOWN';row['reason']='no reviewed source fact for required exact identity; not negation'
  else:
   # Combine repeated identical variables BEFORE interval projection, preserving self-dependence.
   i=I(-const,-const,True,True)
   for k,c in coeff.items():i=i.add(by[k].scale(c))
   row.update(status=decide_range(i,atom['op']),difference_range=i.json(),constant=str(const),coefficients=[{'key':list(k),'coefficient':str(c)} for k,c in coeff.items()])
  result.append(row)
 statuses={r['status'] for r in result}
 status='CONFLICT' if 'CONFLICT' in statuses else 'REFUTED' if 'REFUTED' in statuses else 'SUPPORTED' if statuses=={'SUPPORTED'} else 'UNKNOWN'
 # UNKNOWN means undecided by this restricted calculus, not independently proved satisfiability of conjunction.
 body={'status':status,'atoms':result,'source_review_digest':approved['source'],'claim_review_digest':approved['claim'],'truth_verified':False,'limits':'Conditional on independently approved normalization and exact source text. UNKNOWN is unresolved, not false. Interval projection ignores unreviewed correlations. No autonomous replacement.'}
 body['certificate_sha256']=digest(body);return body
def semantic_signature(atom):
    """Canonical form for equal scaled linear expressions; not a general entailment solver."""
    if atom.get('status')!='SUPPORTED' or 'coefficients' not in atom:return None
    t=sorted((tuple(x['key']),F(x['coefficient'])) for x in atom['coefficients'] if F(x['coefficient']))
    c=F(atom['constant']);op=atom['operator']
    if op in ('lt','le'):
        t=[(k,-v) for k,v in t];c=-c;op={'lt':'gt','le':'ge'}[op]
    if op in ('eq','ne') and t and t[0][1]<0:t=[(k,-v) for k,v in t];c=-c
    scale=abs(t[0][1]) if t else abs(c) if c else F(1)
    return (op,tuple(sorted(tuple(x['key']) for x in atom['coefficients'])),tuple((k,str(v/scale)) for k,v in t),str(c/scale))
def compare_revisions(source,source_review,prior,candidate,*,same_task_scope):
    """Prior and candidate contain literal claim, reviewed atoms and separately trusted approvals.
    Recompute certificates. No new answer is ever automatically accepted or overwritten.
    A relation not matched here is unresolved preservation, not proof it was omitted.
    """
    if same_task_scope is not True:return {'status':'OPEN','reason':'task comparability not reviewed','overwrite':False}
    old=evaluate(source,prior['claim'],source_review,prior['claim_review'],prior['approved'])
    new=evaluate(source,candidate['claim'],source_review,candidate['claim_review'],candidate['approved'])
    if old.get('source_review_digest')!=new.get('source_review_digest') or old['status']=='OPEN' or new['status']=='OPEN':return {'status':'OPEN','prior':old,'candidate':new,'overwrite':False}
    signatures={semantic_signature(a) for a in new['atoms'] if semantic_signature(a) is not None}
    kept=[];unmatched=[]
    for i,a in enumerate(old['atoms']):
        if a['status']!='SUPPORTED':continue
        sig=semantic_signature(a)
        (kept if sig is not None and sig in signatures else unmatched).append(i)
    status='REVIEW_CANDIDATE' if new['status']=='SUPPORTED' and not unmatched and old['status']!='CONFLICT' else 'HOLD_FOR_REVIEW'
    return {'status':status,'preserved_supported_atoms':kept,'unmatched_supported_atoms':unmatched,'prior':old,'candidate':new,'overwrite':False,'limits':'Unmatched does not prove omission; stronger or differently formalized claims require review. No source or answer automatically overwritten.'}
if __name__=='__main__':
 data=json.load(sys.stdin);print(json.dumps(evaluate(data['source'],data['claim'],data['source_review'],data['claim_review'],data['approved']),ensure_ascii=False,indent=2))
