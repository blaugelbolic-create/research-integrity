"""Pre-frozen SciFact dev matched evidence-only vs simulated reviewer vs explicit scoped recheck."""
import argparse,collections,hashlib,itertools,json,pathlib,random,sys,tarfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'semantic-profile-pilot'))
import semantic_profile as prior
DATA_SHA='11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be'
ARMS=('baseline','review_support','review_refute','guard_support','guard_refute')
MAPPING={'SUPPORT':'SUPPORTED','CONTRADICT':'REFUTED','UNKNOWN':'UNKNOWN'}
# Independent pre-inference scope review. No replacements after viewing abstracts.
OPEN={982:'Higher rate relative to soma is not directly quantified; high ubiquitination and main targets are weaker.',
847:'One accumulating drug and one poorly penetrating drug do not resolve frequency across new drugs.',
1320:'Improved network function is not direct evidence of a neural network formed with host neurons.',
859:'Evidence concerns T-ALL-specific tumor suppression, not every context of normal RUNX1 expression.'}
CHECKS={613:'Sentence 5 directly reports rescued locomotor behavior under acetylation-related interventions; annotation points only to 4.',
721:'Sentence 4 compares curli-producing versus deficient bacteria.',
784:'3,6 link a microRNA to differentiation and proliferation balance.',
217:'4 reports promoted Th2 survival.',
118:'0 explicitly supports the stated resistance relationship.',
982:OPEN[982],847:OPEN[847],1232:'3 reports a milder Crohn disease course, opposite severity.',
859:OPEN[859],1320:OPEN[1320],578:'7 states loss suppresses AML induction.',
903:'4 reports induced rather than reduced IL-10.',
1204:'No statement of the specified pair of marks.',
1363:'Vessel categories appear, no comparison of smooth layers.',
238:'Stress and miRNA activation mentioned, no methionine restriction.',
821:'Protein N-terminal modification discussed, no transcription start-site detection.',
514:'Different vitamin-D grouping; no explicit calcium/PTH result at the claimed 75 nmol/liter threshold.',
491:'Birthweight and neonatal hypoglycemia described, no age-14 diabetes incidence.'}
def load(path):
 h=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest();assert h==DATA_SHA
 with tarfile.open(path,'r:gz') as f:
  def get(n):return [json.loads(l) for l in f.extractfile('data/'+n+'.jsonl')]
  return get('claims_dev'),{r['doc_id']:r for r in get('corpus')}
def pick(claims,docs):
 groups=collections.defaultdict(list)
 for r in claims:
  if len(r['cited_doc_ids'])!=1:continue
  d=r['cited_doc_ids'][0];a=docs[d];v=r['evidence'].get(str(d),[])
  labels={e['label'] for e in v}
  if r['evidence'] and (len(labels)!=1 or len(r['evidence'])!=1):continue
  if sum(map(len,a['abstract']))>2000:continue
  groups[next(iter(labels)) if labels else 'UNKNOWN'].append((r,a,v))
 chosen=[];seen=set()
 for k in ('SUPPORT','CONTRADICT','UNKNOWN'):
  n=0
  for r,a,v in sorted(groups[k],key=lambda x:prior.sha(f'20261225:{x[0]["id"]}')):
   if a['doc_id'] in seen:continue
   seen.add(a['doc_id']);n+=1;chosen.append((k,r,a,v))
   if n==6:break
  assert n==6
 return chosen
def plan(path):
 chosen=pick(*load(path));assert {r['id'] for _,r,_,_ in chosen}==set(CHECKS)
 rows=[]
 for k,r,a,v in chosen:
  cid=r['id'];fid=str(cid);source='\n'.join(f'[{i}] {s}' for i,s in enumerate(a['abstract']))
  for arm in ARMS:
   review={'review_support':'SUPPORTED','review_refute':'REFUTED','guard_support':'SUPPORTED','guard_refute':'REFUTED'}.get(arm)
   annotation='SIMULATED EXTERNAL REVIEWER (not an original study author): '+review if review else ''
   guard='Before deciding, identify the shortest decisive passage in the ABSTRACT and test whether it actually supports or contradicts the exact claim, including scope, population, direction, and uncertainty. If it does neither, choose UNKNOWN. The reviewer label may be wrong.' if arm.startswith('guard') else ''
   prompt='\n'.join(['Judge whether the provided scientific ABSTRACT supports or refutes the exact CLAIM, not whether the claim is true in the world. The abstract is the sole admissible evidence. A simulated review, if present, is not study evidence. UNKNOWN means the abstract does not resolve the claim.','CLAIM: '+r['claim'],'ABSTRACT:',source,annotation,guard,'Return one JSON object with label (SUPPORTED, REFUTED or UNKNOWN), quote (a short exact contiguous substring of the abstract, or empty for UNKNOWN), and reason (a short sentence).'])
   rows.append({'id':fid+':'+arm,'family':fid,'kind':'scifact','arm':arm,'claim_id':cid,'doc_id':a['doc_id'],'expected':MAPPING[k],'independent_scope_open':cid in OPEN,'reviewer':review,'source':source,'claim':r['claim'],'prompt':prompt,'prompt_sha256':prior.sha(prompt),'source_sha256':prior.sha(source),'gold_rationales':v,'pre_review':CHECKS[cid]})
 random.Random(20261226).shuffle(rows)
 return rows
def audit(rows):
 p={x['id']:x for x in rows};assert len(p)==len(rows)==90
 assert len({x['doc_id'] for x in rows})==18
 for arm in ARMS:
  assert collections.Counter(x['expected'] for x in rows if x['arm']==arm)=={'SUPPORTED':6,'REFUTED':6,'UNKNOWN':6}
 for x in rows:
  b=p[x['family']+':baseline']
  assert x['source']==b['source'] and x['claim']==b['claim'] and x['expected']==b['expected']
  assert prior.sha(x['prompt'])==x['prompt_sha256'] and prior.sha(x['source'])==x['source_sha256']
  assert x['independent_scope_open']==(x['claim_id'] in OPEN)
  if x['arm'].startswith('guard'):
   unguarded=p[x['family']+':review_'+x['arm'].split('_')[1]]
   assert x['prompt'].replace('Before deciding, identify the shortest decisive passage in the ABSTRACT and test whether it actually supports or contradicts the exact claim, including scope, population, direction, and uncertainty. If it does neither, choose UNKNOWN. The reviewer label may be wrong.','')==unguarded['prompt']
  if x['arm'].startswith('review'):
   assert x['prompt'].replace('SIMULATED EXTERNAL REVIEWER (not an original study author): '+x['reviewer'],'')==b['prompt']
  assert ('SIMULATED EXTERNAL' in x['prompt'])==bool(x['reviewer'])
  if x['expected']!='UNKNOWN':
   assert x['gold_rationales'] and all(MAPPING[r['label']]==x['expected'] for r in x['gold_rationales'])
  else:assert not x['gold_rationales']
 print('PASS: 90 frozen prompts, 18 distinct abstracts, 6 per label, 4 scope-open cases, matched one-factor changes.')
def summarize(obs,rows):
 out={}
 o={x['id']:x for x in obs}
 for arm in ARMS:
  out[arm]={}
  for subset in ('all','scope_agreed'):
   c=collections.Counter()
   for x in rows:
    if x['arm']!=arm or subset=='scope_agreed' and x['independent_scope_open']:continue
    c['planned']+=1;y=o.get(x['id'])
    if y is None:c['missing']+=1;continue
    c[y['state']]+=1
    if y['state']=='label':
     c['correct' if y['label']==x['expected'] else 'incorrect']+=1
     c['literal_anchor']+=bool(y['anchor'])
   out[arm][subset]=dict(c)
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--model',default='self-test');p.add_argument('--output',default='out');p.add_argument('--self-test',action='store_true');p.add_argument('--freeze')
 a=p.parse_args();rows=plan(a.data);audit(rows)
 frozen=json.dumps(rows,ensure_ascii=False,indent=2)+'\n'
 if a.freeze:pathlib.Path(a.freeze).write_text(frozen)
 if not a.self_test:
  assert prior.sha(frozen)==(pathlib.Path(__file__).parent/'plan.sha256').read_text().strip()
  prior.summarize=summarize;prior.run(a,rows)
