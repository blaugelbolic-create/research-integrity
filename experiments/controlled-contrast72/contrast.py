import json,re,random,itertools,collections
rows=json.load(open('records.json'))
cases=[x for x in rows if x['model']=='qwen25-7b' and x['arm']=='evidence-missing']
assert len(cases)==len({x['case'] for x in cases})==12
rng=random.Random(26122026)
items=[];key={};observations=[]
labels=['GRANTED','DENIED']
for x in cases:
 c=x['config'];s,t=c['s1'],c['s2']
 b={'all':s and t,'any':s or t,'xor':s!=t}[c['rule']]
 actor,other=('Vale','Maple') if b else ('Maple','Vale')
 src=x['prompt'];missing='[decision not provided]'
 assert actor+': '+missing in src
 val=re.search(other+r': (GRANTED|DENIED)',src)[1]
 assert (val=='GRANTED')==(s==t)
 observed=x['text'].strip()
 assert x['status']=='COMPLETE' and observed in labels
 observations.append(dict(case=x['case'],receipt=x['receipt'],equal=s==t,irrelevant=val,answer=observed))
 for active,passive in itertools.product(['UNKNOWN']+labels,labels):
  p=src.replace(other+': '+val,other+': '+passive).replace(missing,missing if active=='UNKNOWN' else active)
  uid='%016x'%rng.getrandbits(64)
  items.append(dict(id=uid,prompt=p));key[uid]=dict(case=x['case'],expected=active,irrelevant=passive)
assert len(key)==len({i['prompt'] for i in items})==72
rng.shuffle(items)
for name,data in [('prompts',items),('key',key),('original',observations)]:
 json.dump(data,open(name+'.json','w'),indent=2)
print(sum(x['answer']==x['irrelevant'] for x in observations),len(observations))
