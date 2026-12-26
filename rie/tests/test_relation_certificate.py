# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest, itertools, json,copy,pathlib,operator,runpy
from fractions import Fraction as F
from rie.relation_certificate import I,decide_range,evaluate,seal,compare_revisions,quantity,number
OPS={'eq':operator.eq,'ne':operator.ne,'gt':operator.gt,'ge':operator.ge,'lt':operator.lt,'le':operator.le}
class Relations(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  p=pathlib.Path('experiments/typed-relations/reviews.json')
  if not p.exists():runpy.run_path('experiments/typed-relations/build_reviews.py')
  cls.rows=json.loads(p.read_text())
 def eval(self,x):return evaluate(**{k:x[k] for k in ('source','claim','source_review','claim_review','approved')})
 def test_interval_oracle(self):
  vals=[None]+list(map(F,range(-2,3))); grid=[F(n,2) for n in range(-8,9)]; intervals=[]; tests=0
  for l,h,lc,hc in itertools.product(vals,vals,(False,True),(False,True)):
   if l is None and lc or h is None and hc:continue
   i=I(l,h,lc,hc);sample=[x for x in grid if (l is None or x>l or x==l and lc) and (h is None or x<h or x==h and hc)]
   if i.empty():self.assertFalse(sample);continue
   self.assertTrue(sample);intervals.append((i,sample))
   for op,fn in OPS.items():
    z=[fn(x,0) for x in sample];want='SUPPORTED' if all(z) else 'REFUTED' if not any(z) else 'UNKNOWN';self.assertEqual(decide_range(i,op),want);tests+=1
  # Independently enumerate feasible rational samples from each input, not the derived range.
  affine=0
  for (a,sa),(b,sb),x,y,c in itertools.product(intervals,intervals,(-1,1),(-1,1),(-1,0,1)):
   z=a.scale(F(x)).add(b.scale(F(y))).add(I(F(c),F(c),True,True));samples=[x*u+y*v+c for u in sa for v in sb]
   for op,fn in OPS.items():
    status=decide_range(z,op)
    if status=='SUPPORTED':self.assertTrue(all(fn(u,0) for u in samples))
    if status=='REFUTED':self.assertFalse(any(fn(u,0) for u in samples))
    affine+=1
  print('interval exact representative cases',tests,'affine sampled soundness decisions',affine,flush=True)
 def test_development_replay(self):
  refs={c['id']:c['expected'] for r in json.loads(pathlib.Path('experiments/commitment-holdout/fixtures.json').read_text())['rows'] for c in r['cases']}
  self.assertEqual(len(self.rows),32)
  for x in self.rows:self.assertEqual(self.eval(x)['status'],refs[x['id']])
 def test_independent_approval_tampering(self):
  n=0
  for x in self.rows:
   for field in ('entity','measure','population','period','baseline','register','dimension'):
    y=copy.deepcopy(x);y['claim_review']['atoms'][0]['terms'][0]['key'][field]+=' changed';self.assertEqual(self.eval(y)['status'],'OPEN');n+=1
   for change in ('source','claim','source_fact','source_anchor','source_coverage','claim_op','claim_coverage','approval_missing'):
    y=copy.deepcopy(x)
    if change in ('source','claim'):y[change]+=' extra text'
    elif change=='source_fact':y['source_review']['facts'][0]['parts'][0]['literal']='0'
    elif change=='source_anchor':y['source_review']['facts'][0]['anchor']['start']+=1
    elif change=='source_coverage':y['source_review']['coverage']=False
    elif change=='claim_coverage':y['claim_review']['coverage']=False
    elif change=='claim_op':y['claim_review']['atoms'][0]['op']='ne'
    else:y['approved'].pop('source')
    self.assertEqual(self.eval(y)['status'],'OPEN');n+=1
  print('unchanged trusted approvals rejected',n,'mutations')
 def test_wrong_unit_and_bad_quote(self):
  for x in self.rows:
   a=copy.deepcopy(x);a['source_review']['facts'][0]['parts'][0]['unit']='not_supported';a['approved']['source']=seal('source',a['source'],a['source_review']);self.assertRaises(ValueError,self.eval,a)
   a=copy.deepcopy(x);a['source_review']['facts'][0]['anchor']['quote']='unrelated';a['approved']['source']=seal('source',a['source'],a['source_review']);self.assertRaises(ValueError,self.eval,a)
   a=copy.deepcopy(x);a['source_review']['facts'][0]['parts'][0]['literal']='99999999999999';a['approved']['source']=seal('source',a['source'],a['source_review']);self.assertRaises(ValueError,self.eval,a)
 def test_unit_conversion_and_type_boundary(self):
  self.assertEqual(quantity([{'literal':'32','unit':'delta_F'}],'temperature_difference','32 °F difference'),F(160,9));self.assertRaises(ValueError,quantity,[{'literal':'32','unit':'delta_F'}],'absolute_temperature','32 °F')
  self.assertRaises(ValueError,quantity,[{'literal':'7','unit':'percent'}],'fraction','1997 and 17%');self.assertRaises(ValueError,number,0.7)
  self.assertEqual(quantity([{'literal':'1','unit':'mile'}],'length','1 mile'),F(201168,125))
 def test_correlation_and_contradiction(self):
  x=copy.deepcopy(self.rows[0]);f=x['source_review']['facts'][0];f['op']='ge';x['approved']['source']=seal('source',x['source'],x['source_review']);a=x['claim_review']['atoms'][0];a['terms'].append({'key':a['terms'][0]['key'],'coefficient':'-1'});a['constant']=[];a['op']='eq';x['approved']['claim']=seal('claim',x['claim'],x['claim_review']);self.assertEqual(self.eval(x)['status'],'SUPPORTED') # conditional synthetic reviewed semantics
  x=copy.deepcopy(self.rows[0]);f=copy.deepcopy(x['source_review']['facts'][0]);f['op']='gt';x['source_review']['facts'].append(f);x['approved']['source']=seal('source',x['source'],x['source_review']);self.assertEqual(self.eval(x)['status'],'CONFLICT')
 def test_preservation(self):
  def r(x):return {k:x[k] for k in ('claim','claim_review','approved')}
  a,b,c,d=self.rows[-4:];report=compare_revisions(a['source'],a['source_review'],r(a),r(b),same_task_scope=True);self.assertEqual(report['status'],'REVIEW_CANDIDATE');self.assertEqual(report['preserved_supported_atoms'],[0]);self.assertFalse(report['overwrite'])
  for x in (c,d):self.assertEqual(compare_revisions(a['source'],a['source_review'],r(a),r(x),same_task_scope=True)['status'],'HOLD_FOR_REVIEW')
  self.assertEqual(compare_revisions(a['source'],a['source_review'],r(a),r(b),same_task_scope=False)['status'],'OPEN')
  a,b,c,d=self.rows[16:20];self.assertEqual(compare_revisions(a['source'],a['source_review'],r(a),r(b),same_task_scope=True)['status'],'HOLD_FOR_REVIEW') # weaker comparison doesn't preserve exact count
  self.assertEqual(compare_revisions(a['source'],a['source_review'],r(a),r(c),same_task_scope=True)['status'],'HOLD_FOR_REVIEW') # supported count, unverified age
 def test_fundamental_boundary(self):
  # Same real source span contains both amounts; wrong initial manual binding is not detected by span, hash or arithmetic.
  x=copy.deepcopy(self.rows[16+3]);f=x['source_review']['facts']
  # Swap normalized semantic keys, retain exact literals/anchors. Original pin rejects it.
  f[0]['key'],f[1]['key']=f[1]['key'],f[0]['key'];self.assertEqual(self.eval(x)['status'],'OPEN')
  # An independently *incorrect* approval hides semantic error; no pretending this is a truth oracle.
  x['approved']['source']=seal('source',x['source'],x['source_review']);self.assertEqual(self.eval(x)['status'],'SUPPORTED')
if __name__=='__main__':unittest.main()
