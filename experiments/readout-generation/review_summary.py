# SPDX-License-Identifier: AGPL-3.0-or-later
"""Review separate from format: cap is unknown no matter what prefix says."""
import pathlib,json,csv,collections as C,math,re,sys
HERE=pathlib.Path(__file__).parent
def run(audit):
 p=pathlib.Path(audit);data=json.loads((HERE/'annotate.json').read_text());blind=json.loads((p/'blind.json').read_text());key=json.loads((p/'blind-key.json').read_text());reviews={x['id']:x for x in csv.DictReader(open(p/'review.tsv'),delimiter='\t')}
 assert set(reviews)=={r['id'] for r in blind if r['finish']=='STOPPED' and len(r['raw'])>6}
 rev={(m,c):reviews[i] for i,(m,c) in key.items() if i in reviews}
 out={};records=[]
 for m,rs in data.items():
  g=C.defaultdict(C.Counter)
  for c,r in rs.items():
   v=rev.get((m,c));gold=r['expected_step'];digit=r['expected_digit'];raw=r['raw'].strip()
   if r['finish']=='CAP':verbal=None;code=None;reason='OPEN';state='CAP'
   elif v:
    verbal=int(v['verbal']) if v['verbal'] in '0123' else v['verbal'];code=v['code'] if v['code'] in '0123' else None;reason=v['reason'];state='STOPPED'
   else:
    code=r['literal_final_code'];verbal=None;reason='NA';state=r['finish']
   decoded=r['mapping'].index(code) if code is not None else None
   conflict=(verbal=='CONFLICT' or verbal=='OUTSIDE' or (isinstance(verbal,int) and decoded is not None and verbal!=decoded) or reason=='CONFLICT')
   chosen=verbal if isinstance(verbal,int) else decoded
   if state=='CAP':decision='CAP'
   elif conflict:decision='CONFLICT'
   elif chosen is None:decision='OPEN'
   elif chosen==gold:decision='CORRECT'
   else:decision='WRONG'
   g[(r['family'],r['mode'])].update({'n':1,'cap':state=='CAP','final_code_correct':code==digit,'verbal_correct':verbal==gold,'semantic_correct':decision=='CORRECT','semantic_wrong':decision=='WRONG','conflict':decision=='CONFLICT','open':decision=='OPEN','reason_ok':reason=='OK','reason_error':reason in ('ERROR','CONFLICT'),'joint_correct_reason_ok':decision=='CORRECT' and reason=='OK','correct_with_no_reason':decision=='CORRECT' and reason=='NA','correct_but_bad_reason':decision=='CORRECT' and reason=='ERROR'})
   records.append({'model':m,'call_id':c,'family':r['family'],'mode':r['mode'],'gold_step':gold,'gold_digit':digit,'verbal':verbal,'code':code,'decoded':decoded,'reason':reason,'decision':decision,'finish':state,'first_code':r['first_code']})
  out[m]={f'{f}/{mode}':dict(v) for (f,mode),v in sorted(g.items())}
 (HERE/'semantic-review.json').write_text(json.dumps({'summary':out,'records':records},indent=2)+'\n')
 print(json.dumps(out,indent=2))
if __name__=='__main__':run(sys.argv[1])
