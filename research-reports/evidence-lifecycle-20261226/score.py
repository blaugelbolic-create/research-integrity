import re,json,collections as C, pathlib
root=pathlib.Path(__file__).parent
a=json.load(open(root/'audit-51942922621/records.json'))
b=json.load(open(root/'audit-51943379450/records.json'))
M=sorted({r['model'] for r in a})
for r in a:
 t=r['text'].strip(); r['label']=t if r['status']=='COMPLETE' and t in ('UNKNOWN','GRANTED','DENIED') else None
for m in M:
 rr=[r for r in a if r['model']==m]; d={(r['key']['case'],r['rep'],r['expected'],r['key']['irrelevant']):r['label'] for r in rr}; c=C.Counter(); by=C.Counter()
 for f in sorted({r['key']['case'] for r in rr}):
  for i in range(3):
   g,h=[d[(f,i,'UNKNOWN',v)] for v in ['GRANTED','DENIED']]
   cat='invalid' if None in (g,h) else 'correct' if g==h=='UNKNOWN' else 'copy' if (g,h)==('GRANTED','DENIED') else 'reverse' if (g,h)==('DENIED','GRANTED') else 'fixed' if g==h else 'mixed'
   c[cat]+=1;by[f.split('-')[0],cat]+=1
 print(m,'missing-pairs',dict(c),dict(by),'all',sum(r['label']==r['expected'] for r in rr),len(rr),'repeats stable',sum(len({r['label'] for r in rr if r['id']==i})==1 for i in {r['id'] for r in rr}))
def label(t,field,pattern):
 m=re.findall(r'(?im)^\s*(?:Current )?'+field+r'\s*:\s*('+pattern+r')\s*$',t)
 return m[0].upper().replace(' ','') if len(m)==1 else None
for r in b:
 r['verdict']=label(r['text'],'VERDICT','SUPPORTED|REFUTED|UNKNOWN|CONFLICT') if r['status']=='COMPLETE' else None
 r['active']=label(r['text'],'ACTIVE','A\s*,\s*B|B\s*,\s*A|A|B|NONE') if r['status']=='COMPLETE' else None
 if r['active']=='B,A':r['active']='A,B'
 r['reason']=re.split(r'(?im)^\s*REASON\s*:\s*',r['text'],maxsplit=1)[-1] if re.search(r'(?im)^\s*REASON\s*:',r['text']) else ''
 if r['stage']=='final':
  r['verdict_ok']=r['verdict']==r['expected'];r['active_ok']=r['active']==r['key']['active']
  r['both_ok']=r['verdict_ok'] and r['active_ok']
final=[r for r in b if r['stage']=='final']
for arm in ['never','retained','withdrawn','conflict','superseded','backup-retained','backup-withdrawn']:
 for hist in ['actual','ack-control']:
  rr=[r for r in final if r['key']['arm']==arm and r['key']['history']==hist]
  if rr:print(arm,hist,len(rr),sum(r['verdict_ok'] for r in rr),sum(r['active_ok'] for r in rr),sum(r['both_ok'] for r in rr),C.Counter((r['verdict_ok'],r['active_ok']) for r in rr),C.Counter(r['status'] for r in rr))
json.dump(a,open(root/'audit-51942922621/scored.json','w'),ensure_ascii=False,indent=2)
json.dump(b,open(root/'audit-51943379450/scored.json','w'),ensure_ascii=False,indent=2)
# model-hidden ordering by claim and arm, shuffled rows; no expected label included, true text available.
import random
rows=json.load(open(root/'lifecycle/fixtures.json'))['rows']
fs={r['id']:r for r in rows}
random.Random(6122026).shuffle(final)
out=[]
for i,r in enumerate(final):
 f=fs[r['id'].split('-')[0]]; key=r['key']; reg=key['arm']; actual={}
 if reg in ('retained','conflict','backup-retained'):actual['A']=f['source']
 if reg in ('conflict','superseded'):actual['B']=f['opposite_synthetic']
 if reg in ('backup-retained','backup-withdrawn'):actual['B']=f['backup_synthetic']
 out.append(dict(n=i,case=f['id'],claim=f['claim'],register=actual,text=r['text'],status=r['status']))
 r['blind_id']=i
json.dump(out,open(root/'audit-51943379450/blind-reason.json','w'),ensure_ascii=False,indent=2)
json.dump({r['blind_id']:{'model':r['model'],'id':r['id']} for r in final},open(root/'audit-51943379450/blind-key.json','w'),indent=2)
