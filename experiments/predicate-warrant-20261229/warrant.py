"""Claim-independent syntactic event candidates. A heuristic, not a proof engine."""
import re
# Controlled limited lexical scope: no automatic projection through arbitrary reports.
CERTIFY={'confirm','establish','verify','demonstrate','prove'}
MODAL={'can','could','may','might','must','should','will','would','shall'}
RESTRICT={'if','unless','whether','although','but','except','only','rather','before','after','until','about','approximately','at least','at most'}
ARGS={'nsubj','nsubjpass','csubj','csubjpass','dobj','obj','attr','dative','oprd','acomp'}
def norm(t):
 return t.lemma_.lower().strip() if t.lemma_ else t.lower_
def span(t):
 # Nominal local phrase, not entire potentially unrelated embedded clause.
 keep={'compound','amod','nummod','poss','quantmod','flat','fixed','name','det'}
 seen={t.i}
 def visit(u):
  for c in u.children:
   if c.dep_ in keep and c.i not in seen:seen.add(c.i);visit(c)
 visit(t)
 ids=sorted(seen)
 # Exact lexical signature after dropping only articles; modifiers/possessives remain.
 key=tuple((norm(t.doc[k]).rstrip('.') if re.fullmatch(r'[A-Za-z]\.',t.doc[k].text) else norm(t.doc[k])) for k in ids if not (t.doc[k].pos_=='DET' and t.doc[k].lower_ in {'the','a','an'}) and not t.doc[k].is_punct)
 if not key or t.pos_=='PRON':return None
 return {'k':key,'span':[t.doc[ids[0]].idx,t.doc[ids[-1]].idx+len(t.doc[ids[-1]])]}
def mode(t):
 neg=any(c.dep_=='neg' or c.lower_ in {'not','never'} for c in t.children)
 mod=tuple(sorted({norm(c) for c in t.children if c.tag_=='MD' or norm(c) in MODAL}))
 cond=any(c.dep_=='mark' and c.lower_ in {'if','unless','whether'} for c in t.children) or any(c.dep_=='advcl' and any(v.dep_=='mark' and v.lower_ in {'if','unless','whether'} for v in c.children) for c in t.children)
 return neg,mod,cond
def scope(t):
 if t.dep_=='ROOT':return 'asserted'
 if t.dep_=='conj' and t.head.dep_=='ROOT' and mode(t.head)==(False,(),False) and any(c.dep_ in {'nsubj','nsubjpass'} for c in t.children):return 'asserted'
 # Projection into a directly certified positive complement only; no automatic
 # inference through alleged, believed, attempted, negative/modal certification.
 if t.dep_=='ccomp' and t.head.dep_=='ROOT' and norm(t.head) in CERTIFY and mode(t.head)==(False,(),False):return 'certified'
 return 'embedded'
def event_frames(doc):
 frames=[]
 for t in doc:
  if t.pos_ not in ('VERB','AUX') or t.dep_ in ('aux','auxpass','cop'):continue
  neg,mod,cond=mode(t)
  ag=[];pa=[];ob=[]
  for c in t.children:
   if c.dep_=='nsubj':ag.append(span(c))
   elif c.dep_=='nsubjpass':pa.append(span(c))
   elif c.dep_ in {'dobj','obj','attr','oprd','acomp'}:pa.append(span(c))
   elif c.dep_ in {'prep','agent','dative'}:
    for q in c.children:
     if q.dep_=='pobj':
      if c.dep_=='agent' or (c.lower_=='by' and any(v.dep_=='nsubjpass' for v in t.children)):ag.append(span(q))
      else:ob.append((c.lower_,span(q)))
  # No rule guesses a missing subject or merges a different predicate's object.
  qualifiers=tuple(sorted({norm(c) for c in t.children if c.dep_ in {'advmod','npadvmod','prt'} and c.lower_ not in {'not','never'}}))
  # numeric constraints tied to this event's subtree: never match missing claim quantities.
  nums=tuple(sorted({c.text.lower() for c in t.subtree if c.like_num or re.search(r'\d',c.text)}))
  frames.append({'lemma':norm(t),'trigger':[t.idx,t.idx+len(t)],'agent':ag,'patient':pa,'oblique':ob,
     'neg':neg,'modal':mod,'conditional':cond,'scope':scope(t),'qualifiers':qualifiers,'numbers':nums,
     'root':t.dep_=='ROOT','dep':t.dep_})
 return frames
def keyset(xs):return {tuple(x['k']) for x in xs if x is not None}
def match_roles(s,c):
 # No positive matching for pronoun-only or roleless claims. All identified roles
 # must align within ONE corresponding source predicate.
 if not any(c[r] for r in ('agent','patient','oblique')):return False
 for r in ('agent','patient'):
  if any(x is None for x in c[r]):return False
  if not keyset(c[r])<=keyset(s[r]):return False
 if any(x is None for p,x in c['oblique']):return False
 co={(p,tuple(x['k'])) for p,x in c['oblique'] if x is not None}
 so={(p,tuple(x['k'])) for p,x in s['oblique'] if x is not None}
 return co<=so
def scoped(s,c):
 if c['scope'] not in {'asserted','certified'} or s['scope'] not in {'asserted','certified'}:return False
 return (s['neg'],s['modal'],s['conditional'])==(c['neg'],c['modal'],c['conditional']) and not c['conditional'] and set(c['numbers'])<=set(s['numbers']) and set(c['qualifiers'])<=set(s['qualifiers'])
def gates(S,C):
 # Need every root predicate of claim; unsupported syntax -> abstention.
 roots=[c for c in C if c['root']];same=[];roles=[];full=[]
 if not roots:return [False,False,False]
 for c in roots:
  cand=[s for s in S if s['lemma']==c['lemma']]
  same.append(bool(cand))
  rc=[s for s in cand if match_roles(s,c)]
  roles.append(bool(rc))
  full.append(any(scoped(s,c) for s in rc))
 return [all(same),all(roles),all(full)]
