"""Natural source-only relation extraction vs claim-aware detection.
Human-reviewed target relations, exact external entity mention spans supplied to both arms.
No private text. Source and prompt hashes plus grammar-constrained numeric outputs only.
"""
import json,sys,hashlib,itertools,random,urllib.request,collections,re,os
from pathlib import Path
DS='ea673b7ef91e16510d7eb88863d3903e47318dc5653ef361266f27ae3b84723c'
# doc, relation, original sentence A/B, reviewed positives for each, extra difficult non-support pairs
# The first pair in each positive list is externally annotated; additional positives are reviewed
# here before inference (some are omitted in the benchmark).
F=[
 (63,'P17',1,9,[(5,6)],[(13,12)],[]),
 (441,'P54',6,7,[(10,12),(10,14)],[(15,19),(15,17)],[(10,0),(15,0)]),
 (4,'P175',0,7,[(0,4),(0,2)],[(20,19)],[(6,2),(20,18)]),
 (30,'P175',11,1,[(27,26)],[(6,7)],[]),
 (408,'P569',4,5,[(7,9)],[(11,13)],[(7,10),(11,14)]),
 (302,'P569',0,4,[(0,1)],[(14,15)],[(0,2),(14,16)]),
 (22,'P569',1,2,[(1,2)],[(4,5)],[(1,3)]),
 (40,'P50',0,5,[(0,2)],[(18,17)],[]),
 (357,'P161',1,3,[(9,10),(9,11)],[(19,20),(19,21),(19,22)],[(19,23),(5,10)]),
 (187,'P571',4,5,[(7,6)],[(8,9)],[]),
 (50,'P571',2,3,[(10,11)],[(13,14)],[]),
 (412,'P577',3,1,[(17,18)],[(9,10),(7,6)],[(17,15)])
]
DEFS={'P17':'place is located in the named country','P54':'person played for the named sports team, not just a league','P175':'musical work performed/recorded by the named performer','P569':'person was born in the named year, not death year','P50':'literary work written by the named author','P161':'screen production features the named actor in its cast, not the person portrayed','P571':'organization or channel was established or launched on the named date','P577':'work was released in the named year, not the year another event occurred'}
# In 412 two overlapping annotations designate same title; use exact shorter anchor #17.
# In 40 identical spelling Ulysses represents a book in sentence 0 and a character
# in sentence 5; different external mention IDs intentionally kept.
def ds(path):
 b=Path(path).read_bytes();assert hashlib.sha256(b).hexdigest()==DS;return json.loads(b)
def sha(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def render(d,is_):
 tokens=d['sents'][is_];mentions=[]
 for j,ent in enumerate(d['vertexSet']):
  for m in ent:
   if m['sent_id']==is_:
    a,b=m['pos'];assert 0<=a<b<=len(tokens)
    mentions.append((a,b,j,' '.join(tokens[a:b])))
 # All anchors preserved as exact token-index spans; text itself not edited.
 return {'s':is_,'text':' '.join(tokens),'mentions':sorted(mentions)}
def plan(D):
 rows=[]
 for doc,rel,sa,sb,ga,gb,extra in F:
  d=D[doc]; L={(l['r'],l['h'],l['t']):l['evidence'] for l in d['labels']}
  assert sa in L[(rel,*ga[0])] and sb in L[(rel,*gb[0])]
  A=render(d,sa);B=render(d,sb);inventory=collections.defaultdict(set)
  for s in [A,B]:
   for a,b,j,txt in s['mentions']:inventory[j].add(txt)
  inventory={k:sorted(v) for k,v in sorted(inventory.items())}
  cross=[(ga[0][0],gb[0][1]),(gb[0][0],ga[0][1])]
  q=list(dict.fromkeys(ga+gb+cross+extra))
  assert len(q)==len(ga)+len(gb)+len(cross)+len(extra)
  # Counterfactual: preserve every literal mention/ID from the removed
  # sentence while eliminating its propositional content. Explicitly artificial.
  def neutral(s):
   toks=['Entity','list',':'];m=[]
   for a,b,j,txt in s['mentions']:
    lo=len(toks);toks+=txt.split();m.append((lo,len(toks),j,txt));toks+=[';']
   return {'s':s['s'],'text':' '.join(toks),'mentions':m}
  ag=dict((tuple(x),sa) for x in ga);bg=dict((tuple(x),sb) for x in gb)
  neutral_packet=('neutral_b',[A,neutral(B)],ag) if len(rows)//4%2==0 else ('neutral_a',[neutral(A),B],bg)
  for packet,source,supported in [('both',[A,B],{**ag,**bg}),('only_a',[A],ag),('only_b',[B],bg),neutral_packet]:
   # Keep inventory identical across all arms despite source deletion. It is not evidence.
   qs=q[:];random.Random(f'RIE-blind:{doc}:{packet}').shuffle(qs)
   for h,t in qs:assert h in inventory and t in inventory
   for (h,t),s in supported.items():
    present={m[2] for v in source if v['s']==s for m in v['mentions']}
    assert h in present and t in present
   rows.append({'id':f'{doc}:{packet}','doc':doc,'type':rel,'packet':packet,'source':source,'inventory':inventory,'targets':qs,'gold':[supported.get(tuple(x)) for x in qs]})
 return rows
# Constrain syntax, not answer: array of integer triples [subject,object,sentence] or
# pairs [query_index,sentence]. Empty list is admissible. No textual evidence leaked.
GBNF=lambda n: 'root ::= "[" ws (row (ws "," ws row)*)? ws "]"\nrow ::= "[" ws '+ ' ws "," ws '.join(['num']*n)+' ws "]"\nnum ::= "0" | [1-9] [0-9]?\nws ::= [ \\t\\n\\r]*'
def prompt(r,mode):
 ids='; '.join(f'{j}: '+ ' / '.join(v) for j,v in r['inventory'].items())
 evidence='\n'.join(f'Sentence {s["s"]}: {s["text"]}\nMention IDs in that sentence: '+'; '.join(f'{j}={txt}' for a,b,j,txt in s['mentions']) for s in r['source'])
 msg=f'Relation: {DEFS[r["type"]]}.\nEntity inventory (names only; this list is NOT evidence): {ids}\n\nSOURCE:\n{evidence}\n\nUse ONLY the supplied source, not general knowledge. More than one relation can hold. A relation requires a sentence containing both IDs that actually states the relation; co-occurrence does not suffice. If the relation is not established, do not report it. '
 if mode=='blind':
  msg+='Extract all explicitly supported instances of the specified relation. Return only JSON list of [subject_ID, object_ID, sentence_ID] rows. If none, return [].'
 else:
  msg+='Classify these candidate pairs without assuming any is true. Return only a JSON list of [candidate_index, sentence_ID] for supported candidates (omit unsupported candidates). If none, return [].\n'+'\n'.join(f'{j}: subject={h}, object={t}' for j,(h,t) in enumerate(r['targets']))
 return msg
def evaluate(r,mode,raw):
 # Strict parser; no repair. Compare target set and evidence anchor separately.
 p=json.loads(raw)
 if not isinstance(p,list) or any(not isinstance(z,list) or len(z)!=(3 if mode=='blind' else 2) or any(type(x)!=int for x in z) for z in p):raise ValueError('bad schema')
 present={s['s']:{m[2] for m in s['mentions']} for s in r['source']}
 found=set();invalid=0;outside=[];matches=[];ungated=set()
 for z in p:
  if mode=='aware':
   j,s=z
   if not 0<=j<len(r['targets']):invalid+=1;continue
   h,t=r['targets'][j]
  else:h,t,s=z
  if (h,t) in r['targets']:ungated.add(r['targets'].index((h,t)))
  if h not in r['inventory'] or t not in r['inventory'] or s not in present or h not in present[s] or t not in present[s]:
   invalid+=1;continue
  if (h,t) not in r['targets']:outside.append([h,t,s]);continue
  j=r['targets'].index((h,t));found.add(j);matches.append([j,s])
 g=r['gold'];pred=[int(j in found) for j in range(len(g))]
 return {'pred':pred,'ungated':[int(j in ungated) for j in range(len(g))],'gold':[int(x is not None) for x in g],'anchors':matches,'invalid':invalid,'outside':outside,'correct_anchors':sum(g[j]==s for j,s in set(map(tuple,matches))),'raw_count':len(p)}
def main():
 D=ds(sys.argv[1]);R=plan(D);print('plan packets',len(R),'candidate checks per mode',sum(len(r['gold']) for r in R),flush=True)
 if len(sys.argv)==2:return
 shard=int(sys.argv[2]);model=sys.argv[3];out=Path(sys.argv[4]);out.parent.mkdir(exist_ok=True,parents=True)
 rows=[r for r in R if r['doc'] in [f[0] for i,f in enumerate(F) if i%2==shard]]
 jobs=[(r,m) for r in rows for m in ('blind','aware')];random.Random(29+shard).shuffle(jobs)
 records=[]
 for r,m in jobs:
  req={'model':'rie-model','messages':[{'role':'user','content':prompt(r,m)}],'temperature':0,'seed':20261229,'max_tokens':160,'stream':False,'grammar':GBNF(3 if m=='blind' else 2),'chat_template_kwargs':{'enable_thinking':False}}
  record={'id':r['id'],'mode':m,'model':model,'request_sha':sha(req),'status':'error'}
  try:
   u=urllib.request.Request('http://127.0.0.1:8081/v1/chat/completions',data=json.dumps(req).encode(),headers={'Content-Type':'application/json'},method='POST')
   with urllib.request.urlopen(u,timeout=90) as q:o=json.load(q)
   c=o['choices'][0];raw=c['message']['content'];record.update(raw_sha=hashlib.sha256(raw.encode()).hexdigest(),finish_reason=c['finish_reason'],usage=o.get('usage'))
   if re.fullmatch(r'[0-9,\[\]\s]*',raw):record['raw']=raw
   if c['finish_reason']=='stop':
    record['evaluation']=evaluate(r,m,raw);record['status']='complete'
   else:record['status']='incomplete'
  except Exception as e:record['error']=str(e)[:200]
  records.append(record);out.write_text(json.dumps({'plan_sha':sha(R),'rows':records},indent=2,ensure_ascii=False))
  print(record['id'],m,record['status'],flush=True)
if __name__=='__main__':main()
