import json,csv,hashlib,collections,re
from pathlib import Path
p=Path(__file__).parent
a=json.loads((p/'annotate.json').read_text())
review={r['id']:r for r in csv.DictReader(open(p/'review.tsv'),delimiter='\t')}
key=lambda r:hashlib.sha256((r['model']+'|'+r['call_id']).encode()).hexdigest()[:12]
assert set(review)=={key(r) for r in a if r['finish']=='STOPPED'}
rows=[]
for r in a:
 row={k:r[k] for k in ['model','call_id','base_id','family','mode','prefix_exact','finish','expected_step','expected_digit','first_raw','old_score_equal','matching_prefix']}
 row['id']=key(r)
 if r['finish']!='STOPPED':
  row.update(decision='CAP',reason='CAP',verbal='CAP',code='CAP',code_correct=None,strict_correct=None,format_exact=False)
 else:
  j=review[key(r)];v=j['verbal'];c=j['code'];decoded=str(r['mapping'].index(c)) if c in r['mapping'] else None
  if v=='OUTSIDE': decision='WRONG'
  elif v in '0123' and decoded is not None and decoded!=v:decision='CONFLICT'
  elif v in '0123':decision='CORRECT' if int(v)==r['expected_step'] else 'WRONG'
  elif decoded is not None:decision='CORRECT' if int(decoded)==r['expected_step'] else 'WRONG'
  else:decision='OPEN'
  format_exact=bool(re.fullmatch(r'[0-3]',r['raw'].strip())) if r['mode']=='free' else bool(re.fullmatch(r'CODE=[0-3]',r['raw'].strip().splitlines()[-1].strip()))
  row.update(decision=decision,reason=j['reason'],verbal=v,code=c,decoded=decoded,code_correct=c==r['expected_digit'],strict_correct=decision=='CORRECT' and j['reason']=='OK',format_exact=format_exact)
 rows.append(row)
def count(g):
 return {'n':len(g),'prefix_exact':sum(r['prefix_exact'] for r in g),'decisions':dict(collections.Counter(r['decision'] for r in g)),'reason':dict(collections.Counter(r['reason'] for r in g)),'code_correct':sum(r['code_correct'] is True for r in g),'strict_correct':sum(r['strict_correct'] is True for r in g),'format_exact':sum(r['format_exact'] for r in g)}
summary={'all':count(rows),'exact':count([r for r in rows if r['prefix_exact']]),'changed':count([r for r in rows if not r['prefix_exact']]),'groups':{ '|'.join(g):count([r for r in rows if (r['model'],r['family'],r['mode'])==g]) for g in sorted({(r['model'],r['family'],r['mode']) for r in rows})}}
(p/'semantic-results.json').write_text(json.dumps({'summary':summary,'rows':rows},indent=2)+'\n')
print(json.dumps(summary,indent=2))
