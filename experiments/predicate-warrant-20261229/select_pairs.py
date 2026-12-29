"""Frozen natural revision selection via evidence-only edit/POS rules. No NLI predictions."""
import json,re,hashlib,itertools,collections,difflib,sys
from pathlib import Path
DS='7ad1808dbc30c62e0a1427a53022d0dfaff668a1fde3c4b612a2d266edd753ad'
MODALS={'not','never','no','without','cannot','may','might','could','would','should','must','will','can','allegedly','reportedly','possibly','probably','potentially','expected','proposed','planned','attempted','failed','denied','claimed'}
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def load(path):
 b=Path(path).read_bytes();assert hashlib.sha256(b).hexdigest()==DS
 return [json.loads(x) for x in b.splitlines()]
def eligible(D):
 G=collections.defaultdict(list)
 for r in D:
  if r['revision_type']=='real':G[(r['case_id'],r['claim'])].append(r)
 out=[]
 for k,v in G.items():
  a=[r for r in v if r['label']=='SUPPORTS'];b=[r for r in v if r['label'] in ('REFUTES','NOT ENOUGH INFO')]
  if len(a)!=1 or len(b)!=1:continue
  a,b=a[0],b[0];x,y=a['evidence'].split(),b['evidence'].split()
  if not 6<=len(x)<=90 or not 6<=len(y)<=90 or len(a['claim'].split())>45:continue
  # avoid malformed encoding or missing source entities / page titles as extra evidence
  if '�' in a['evidence']+b['evidence']+a['claim']:continue
  diff=[(i,j,k,l) for t,i,j,k,l in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes() if t!='equal']
  if len(diff)!=1:continue
  i,j,k,l=diff[0];aa=x[i:j];bb=y[k:l]
  if max(len(aa),len(bb))>4 or any(re.search(r'\d',t) for t in aa+bb):continue
  # preserve evidence text exactly; POS classify spans by char overlap in normalized whitespace copy
  out.append((a,b,i,j,k,l,aa,bb))
 return sorted(out,key=lambda r:sha('RIE-predicate29:'+r[0]['unique_id']))
def select(path,out):
 import spacy
 nlp=spacy.load('en_core_web_sm',disable=['ner'])
 D=load(path);pool=eligible(D);buckets=collections.defaultdict(list);used=set()
 def span_pos(doc,toks,a,b):
  if a==b:return set()
  lo=len(' '.join(toks[:a]))+(a>0);hi=len(' '.join(toks[:b]))
  return {t.pos_ for t in doc if t.idx<hi and t.idx+len(t)>lo and not t.is_punct}
 for i in range(0,len(pool),128):
  chunk=pool[i:i+128]
  # no claims for selection beyond pairing; no outcomes.
  docs=iter(nlp.pipe([' '.join(r[x]['evidence'].split()) for r in chunk for x in [0,1]],batch_size=64))
  for r in chunk:
   a,b,j,k,l,m,aa,bb=r;da,db=next(docs),next(docs)
   if a['page'] in used:continue # page-level disjoint test families
   pos=span_pos(da,a['evidence'].split(),j,k)|span_pos(db,b['evidence'].split(),l,m)
   lex={t.lower().strip('.,;:()') for t in aa+bb}
   if lex&MODALS and not pos&{'NOUN','PROPN','NUM'}:kind='modality'
   elif pos&{'VERB','AUX'} and not pos&{'NOUN','PROPN','NUM'}:kind='predicate'
   elif pos&{'NOUN','PROPN','ADJ'} and not pos&{'VERB','AUX'} and not lex&MODALS:kind='argument'
   else:continue
   if len(buckets[kind])>=60:continue
   used.add(a['page']);buckets[kind].append({'case_id':a['case_id'],'support_id':a['unique_id'],'other_id':b['unique_id'],'type':kind,'changed_positions':[j,k,l,m],'pos':sorted(pos),'gold':[a['label'],b['label']]})
  if all(len(buckets[k])>=60 for k in ('modality','predicate','argument')):break
 plan=sorted(sum(buckets.values(),[]),key=lambda r:sha(r['support_id']))
 print('eligible',len(pool),'selected',collections.Counter(x['type'] for x in plan),'distinct pages',len(used),'labels',collections.Counter(x['gold'][1] for x in plan))
 Path(out).write_text(json.dumps(plan,indent=2))
if __name__=='__main__':select(sys.argv[1],sys.argv[2])
