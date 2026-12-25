"""Aggregate verified per-shard audits; no inference. Explicit missing cases."""
import argparse,collections,json,pathlib
def metrics(cases):
 out={}
 for a in ('direct','joint','atomic','swapped'):
  co=collections.Counter((p['gold'],p[a] or 'MISSING') for p in cases)
  out[a]={'valid':sum(p[a] is not None for p in cases),'correct':sum(p[a]==p['gold'] for p in cases),'tp':co['FLAG','FLAG'],'false_flag':sum(n for (g,y),n in co.items() if y=='FLAG' and g!='FLAG'),'planned_positive':sum(p['gold']=='FLAG' for p in cases),'confusion':{g+'→'+y:n for (g,y),n in co.items()}}
 for a,b in [('direct','joint'),('joint','atomic'),('direct','atomic'),('direct','swapped')]:
  c=collections.Counter()
  for p in cases:
   if p[a] is None or p[b] is None:c['missing']+=1;continue
   c[('right' if p[a]==p['gold'] else 'wrong')+'→'+('right' if p[b]==p['gold'] else 'wrong')]+=1
   c['same' if p[a]==p[b] else 'different']+=1
  out[a+'→'+b]=dict(c)
 triple=[p for p in cases if all(p[a] is not None for a in ('direct','joint','atomic'))]
 out['three_arm_matched']={'n':len(triple),**{a:sum(p[a]==p['gold'] for p in triple) for a in ('direct','joint','atomic')}}
 return out
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('plan');a.add_argument('audits',nargs='*');args=a.parse_args()
 P=json.loads(pathlib.Path(args.plan).read_text());direct={p['case_id']:p for p in P if p['arm']=='direct'}
 blank={i:dict(gold=p['expected'],origin=p['origin'],direct=None,joint=None,atomic=None,swapped=None) for i,p in direct.items()}
 actual={}
 for f in args.audits:
  x=json.loads(pathlib.Path(f).read_text())
  for i,p in x['cases'].items():
   assert i in blank and i not in actual and p['gold']==blank[i]['gold'];actual[i]=p
 rows=list((blank|actual).values())
 print(json.dumps({'all':metrics(rows),'regression':metrics([p for p in rows if p['origin']=='regression']),'new':metrics([p for p in rows if p['origin']=='new_designer_fixture'])},ensure_ascii=False,indent=2))
