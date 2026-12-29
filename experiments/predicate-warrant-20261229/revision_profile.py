"""Non-decisive comparison of model outputs for identical claims on changed sources.
No gold inputs. A marker is a request to inspect, never a truth or bias verdict.
"""
import re,difflib,hashlib
def tokens(s):
 return [(m.group(),m.start(),m.end()) for m in re.finditer(r'\S+',s)]
def profile(claim,a,b,p_a,p_b,frames_a,frames_b,frames_c,threshold=.90):
 if not (p_a and p_b) or p_a[0]<threshold or p_b[0]<threshold:return None
 x=tokens(a);y=tokens(b)
 if [v[0] for v in x]==[v[0] for v in y]:return None
 edits=[]
 def chunk(z,i,j):
  if i==j:return [z[i][1] if i<len(z) else z[-1][2]]*2 if z else [0,0]
  return [z[i][1],z[j-1][2]]
 for tag,i,j,k,l in difflib.SequenceMatcher(None,[v[0] for v in x],[v[0] for v in y],autojunk=False).get_opcodes():
  if tag!='equal':edits.append({'a':chunk(x,i,j),'b':chunk(y,k,l)})
 root={f['lemma'] for f in frames_c if f['root']}
 pa={f['lemma'] for f in frames_a};pb={f['lemma'] for f in frames_b}
 change=sorted((pa^pb)&root)
 return {'status':'REVIEW','reason':'both_model_support_despite_changed_source','claim_sha':hashlib.sha256(claim.encode()).hexdigest(),
         'source_sha':[hashlib.sha256(a.encode()).hexdigest(),hashlib.sha256(b.encode()).hexdigest()],
         'edit_offsets':edits,'root_predicate_change':change,'support':[p_a[0],p_b[0]],
         'predicate_anchors':[[f['trigger'] for f in frames if f['lemma'] in change] for frames in (frames_a,frames_b)],
         'truth_verdict':None}
