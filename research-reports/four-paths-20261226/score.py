import re,json,collections as C,random
r=json.load(open('records.json'));rows=json.load(open('experiments/four-paths/fixtures.json'))['rows'];F={x['id']:x for x in rows}
def read(t,field,pattern):
 m=re.findall(r'(?im)^\s*(?:Current )?'+field+r'\s*:\s*('+pattern+r')\s*$',t)
 return m[0].upper().replace(' ','') if len(m)==1 else None
for x in r:
 x['verdict']=read(x['text'],'VERDICT','SUPPORTED|REFUTED|UNKNOWN|CONFLICT') if x['status']=='COMPLETE' else None
 x['active']=read(x['text'],'ACTIVE',r'A\s*,\s*B|B\s*,\s*A|A|B|NONE') if x['status']=='COMPLETE' else None
 if x['active']=='B,A':x['active']='A,B'
 x['reason']=re.split(r'(?im)^\s*REASON\s*:\s*',x['text'],maxsplit=1)[-1] if re.search(r'(?im)^\s*REASON\s*:',x['text']) else ''
 x['verdict_ok']=x['verdict']==x['expected'];x['active_ok']=x['active']==x['key']['active'];x['both_ok']=x['verdict_ok'] and x['active_ok']
 lines=x['text'].strip().splitlines();x['format_ok']=len(lines)==3 and x['verdict'] is not None and x['active'] is not None and lines[0].startswith('VERDICT:') and lines[1].startswith('ACTIVE:') and lines[2].startswith('REASON:')
json.dump(r,open('scored.json','w'),indent=2,ensure_ascii=False)
M=sorted({x['model'] for x in r}); groups=sorted({(x['key']['source'],x['key']['polarity']) for x in r if x['stage']=='direct'})
D={(x['model'],x['key']['source'],x['key']['polarity'],x['key']['path'],x['key']['mode']):x for x in r if x['stage']=='final'}
direct={(x['model'],x['key']['source'],x['key']['polarity']):x for x in r if x['stage']=='direct'}
paths=['00','01','10','11'];results={}
for m in M:
 print('\n',m)
 for stage in ['baseline','direct','final']:
  rr=[x for x in r if x['model']==m and x['stage']==stage]
  print(stage,len(rr),sum(x['verdict_ok'] for x in rr),sum(x['active_ok'] for x in rr),sum(x['both_ok'] for x in rr),sum(x['format_ok'] for x in rr),C.Counter(x['status'] for x in rr))
 for mode in ('actual','ack'):
  bstats=C.Counter();perpath=C.Counter()
  for f,k in groups:
   g=[D[m,f,k,p,mode] for p in paths]
   labels=[x['verdict'] for x in g]
   cat='technical' if any(x['verdict'] is None or x['active'] is None for x in g) else 'register' if not all(x['active_ok'] for x in g) else 'vary' if len(set(labels))>1 else 'stable_correct' if all(x['verdict_ok'] for x in g) else 'stable_wrong'
   bstats[cat]+=1
   for p,x in zip(paths,g):perpath[p]+=x['both_ok']
  print(mode,dict(bstats),dict(perpath))
  for p,q in [('00','10'),('01','11'),('00','01'),('10','11')]:
   a=C.Counter()
   for f,k in groups:
    x,y=D[m,f,k,p,mode],D[m,f,k,q,mode]
    if x['active_ok'] and y['active_ok'] and x['verdict'] is not None and y['verdict'] is not None:
     a[(x['verdict_ok'],y['verdict_ok'])]+=1
     if x['verdict']!=y['verdict']:a['vary']+=1
    else:a['invalid']+=1
   print(p,q,dict(a))
# group exact reason/full answer by active excerpt+claim, model-hidden. Same output content identical criterion regardless history; mark history-specific claims open if needed.
out=[];lookup={}; rr=[x for x in r if x['stage'] in ('direct','final')]
random.Random(6122026).shuffle(rr)
for x in rr:
 k=x['key'];f=F[k['source']];identity=(k['source'],k['polarity'],x['text'].strip(),x['status'])
 if identity not in lookup:
  lookup[identity]=len(out)
  out.append(dict(n=len(out),source=k['source'],polarity=k['polarity'],claim=f['claim'],B=f[k['polarity']],text=x['text'].strip(),status=x['status'],count=0))
 out[lookup[identity]]['count']+=1
 x['blind_id']=lookup[identity]
json.dump(out,open('blind.json','w'),indent=2,ensure_ascii=False)
json.dump(rr,open('blind-key.json','w'),indent=2,ensure_ascii=False)
print('Unique blind responses',len(out),'weighted',len(rr))
