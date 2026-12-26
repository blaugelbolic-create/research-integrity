# SPDX-License-Identifier: AGPL-3.0-or-later
import unittest,json,pathlib,copy
from rie.field_integrity import check_source_fields,guarded_certificate,witness_seal,next_source_review
from rie.relation_certificate import FIELDS,digest,seal
class FieldIntegrity(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.doc=json.loads(pathlib.Path('experiments/field-integrity/register-witness.json').read_text())['source']
 def sample(self):
  s=self.doc;part=[{'literal':'1.6','unit':'percent'}]
  def A(q):assert s.count(q)==1;return dict(start=s.index(q),end=s.index(q)+len(q),quote=q)
  # Two distinct occurrences of same number: one confidence interval endpoint and one projected point estimate.
  a=A('3.0% (95% CI 1.6%-5.9%)');b=A('type 2 diabetes incidence by 1.6% (95% CI 1.2%-1.9%)')
  def K(measure):return dict(zip(FIELDS,('20% SSB tax',measure,'Indian subpopulations','2014-2023','linear SSB consumption trend','reported_model_projection|conditional','fraction')))
  akey=K('overweight and obesity prevalence reduction lower 95% CI endpoint');bkey=K('type 2 diabetes incidence reduction point estimate')
  sr={'coverage':True,'facts':[dict(key=akey,anchor=a,op='eq',parts=part),dict(key=bkey,anchor=b,op='eq',parts=part)]};w=[]
  for i,f in enumerate(sr['facts']):
   t=f['anchor']['quote'];n=f['anchor']['start']+t.index('1.6');q=dict(start=n,end=n+3,quote='1.6');fs={'key.'+k:v for k,v in f['key'].items() if k!='register'};fs.update({'register.mode':'reported_model_projection','register.certainty':'conditional','op':'eq','parts':part});w.append(dict(id=f'q{i}',anchor=f['anchor'],quantity_anchor=q,confirmed_binding=True,fields=fs))
  rev=dict(format='rie-field-review-v1',domain='source',document_sha256=digest(s),declared_reviewer='manual development control, not an independent evaluator',coverage_complete=True,witnesses=w)
  return sr,rev,bkey
 def ask(self,sr,rev,k,c):
  a=dict(start=0,end=len(c),quote=c);cr={'coverage':True,'atoms':[dict(anchor=a,op='eq',terms=[dict(key=k,coefficient='1')],constant=[dict(literal='1.6',unit='percent')])]};p={'source':seal('source',self.doc,sr),'claim':seal('claim',c,cr)}
  return guarded_certificate(self.doc,c,sr,cr,p,rev,witness_seal(self.doc,rev))
 def test_repeated_numeric_occurrences_and_register(self):
  sr,rev,k=self.sample();z=check_source_fields(self.doc,sr,rev,witness_seal(self.doc,rev));self.assertEqual(z['status'],'MATCH')
  self.assertEqual(self.ask(sr,rev,k,'The simulation projected a 1.6% reduction in diabetes incidence.')['status'],'SUPPORTED')
  other=copy.deepcopy(k);other['register']='reported_observation|reported_point'
  self.assertEqual(self.ask(sr,rev,other,'The observed reduction in diabetes incidence was 1.6%.')['status'],'UNKNOWN')
  # Broad source anchor containing both identical numeric occurrences cannot be linked uniquely.
  wide=copy.deepcopy(sr);wide['facts'][1]['anchor']=dict(start=0,end=len(self.doc),quote=self.doc)
  self.assertEqual(check_source_fields(self.doc,wide,rev,witness_seal(self.doc,rev))['status'],'OPEN')
  # The first review might genuinely misinterpret the source; second precise mode/quantity binding blocks it.
  wrong=copy.deepcopy(sr);wrong['facts'][1]['key']['register']='reported_observation|reported_point'
  self.assertEqual(check_source_fields(self.doc,wrong,rev,witness_seal(self.doc,rev))['status'],'CONFLICT')
  swapped=copy.deepcopy(sr);swapped['facts'][1]['key'],swapped['facts'][0]['key']=swapped['facts'][0]['key'],swapped['facts'][1]['key']
  self.assertEqual(check_source_fields(self.doc,swapped,rev,witness_seal(self.doc,rev))['status'],'CONFLICT')
 def test_partial_and_tamper(self):
  sr,rev,k=self.sample();pin=witness_seal(self.doc,rev)
  for w in rev['witnesses']:
   for field in list(w['fields']):
    p=copy.deepcopy(rev);p['witnesses'][rev['witnesses'].index(w)]['fields'].pop(field)
    self.assertEqual(check_source_fields(self.doc,sr,p,pin)['status'],'OPEN') # original independent approval no longer matches
    self.assertEqual(check_source_fields(self.doc,sr,p,witness_seal(self.doc,p))['status'],'OPEN') # even if separately approved partial record
  p=copy.deepcopy(rev);p['coverage_complete']=False;self.assertEqual(check_source_fields(self.doc,sr,p,witness_seal(self.doc,p))['status'],'OPEN')
  p=copy.deepcopy(rev);p['domain']='claim';self.assertEqual(check_source_fields(self.doc,sr,p,witness_seal(self.doc,p))['status'],'OPEN')
  p=copy.deepcopy(rev);p['witnesses'][1]['quantity_anchor']['quote']='made up';self.assertRaises(ValueError,check_source_fields,self.doc,sr,p,witness_seal(self.doc,p))
  z=check_source_fields(self.doc,sr,rev,pin);packet=next_source_review(self.doc,z);self.assertEqual(packet['packet']['text'],self.doc);self.assertNotIn('source_review',packet);self.assertNotIn('claim',packet)
 def test_boundary_both_wrong(self):
  sr,rev,k=self.sample();# a deliberately incorrect second reviewed mode demonstrates independence does not guarantee correctness
  sr['facts'][1]['key']['register']='reported_observation|reported_point';rev['witnesses'][1]['fields']['register.mode']='reported_observation';rev['witnesses'][1]['fields']['register.certainty']='reported_point'
  k=sr['facts'][1]['key'];self.assertEqual(self.ask(sr,rev,k,'The observed reduction in diabetes incidence was 1.6%.')['status'],'SUPPORTED') # false initial semantics remain possible; not truth certification.
if __name__=='__main__':unittest.main()
