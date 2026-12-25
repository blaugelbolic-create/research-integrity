import json,pathlib,collections,argparse
arms=('direct','full_struct','anchored','oracle')
def metric(rows):
 out={'n':len(rows)}
 for a in arms:
  x=collections.Counter((p['expected'],p[a] or 'MISSING') for p in rows)
  out[a]={'correct':sum(p[a]==p['expected'] for p in rows),'valid':sum(p[a] is not None for p in rows),'false_decisive':sum(p[a] in ('SUPPORTED','REFUTED') and p[a]!=p['expected'] for p in rows),'confusion':{g+'→'+v:n for (g,v),n in x.items()}}
 out['selection']={'valid':sum(p['selection'] is not None for p in rows),'gold_hit':sum(p['gold_hit'] is True for p in rows),'positive_wrong_selection':sum(p['expected']!='UNKNOWN' and p['gold_hit'] is False for p in rows),'unknown_selected':sum(p['expected']=='UNKNOWN' and bool(p['anchor_ids']) for p in rows)}
 out['anchored_correct_and_gold_hit']=sum(p['anchored']==p['expected'] and p['gold_hit'] is True for p in rows)
 for a,b in [('direct','full_struct'),('direct','anchored'),('full_struct','anchored'),('anchored','oracle')]:
  c=collections.Counter()
  for p in rows:
   if p[a] is None or p[b] is None:c['missing']+=1;continue
   c[('right' if p[a]==p['expected'] else 'wrong')+'→'+('right' if p[b]==p['expected'] else 'wrong')]+=1
  out[a+'→'+b]=dict(c)
 return out
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('audits',nargs='+');x=a.parse_args();rows=[]
 for f in x.audits:rows+=json.load(open(f))['cases']
 assert len({p['id'] for p in rows})==len(rows)
 out={'all':metric(rows),'resolvable':metric([p for p in rows if p['expected']!='UNKNOWN']),'unknown':metric([p for p in rows if p['expected']=='UNKNOWN']),'natural_original':metric([p for p in rows if not p['negated']]),'logical_complement':metric([p for p in rows if p['negated']])}
 for a in arms:
  pairs=collections.defaultdict(list)
  for p in rows:pairs[p['claim_id']].append(p)
  out[a+'_pairs']={'complete':sum(len(v)==2 and all(p[a] is not None for p in v) for v in pairs.values()),'both_correct':sum(len(v)==2 and all(p[a]==p['expected'] for p in v) for v in pairs.values()),'double_support':sum(len(v)==2 and all(p[a]=='SUPPORTED' for p in v) for v in pairs.values()),'double_refute':sum(len(v)==2 and all(p[a]=='REFUTED' for p in v) for v in pairs.values())}
 print(json.dumps(out,ensure_ascii=False,indent=2))
