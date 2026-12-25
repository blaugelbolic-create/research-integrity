"""Repair transport metadata only; unrelated scope controls are NOT analytical pairs."""
from copy import deepcopy
from rie.local_model import validate
def cases_for(rows):
    cases=deepcopy([r['case'] for r in rows])
    scope=sorted([c for c in cases if c['condition']=='scope' and c['id'].startswith('sf')],key=lambda c:c['id'])
    assert len(scope) in (0,6)
    for i in range(0,len(scope),2):
        for j,c in enumerate(scope[i:i+2]):
            c['pair']='scope-storage-only-'+scope[i]['id']
            c['condition']='scope-control-'+str(j)
    return cases
def check(rows):
    for cohort in ('replication','natural'):
        for mode in ('direct','free'):
            rs=[r for r in rows if r['cohort']==cohort and r['mode']==mode]
            cs=cases_for(rs)
            assert all(c['messages']==r['case']['messages'] and c['expected']==r['expected'] and c['id']==r['case']['id'] for c,r in zip(cs,rs))
            validate({'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':'a'*64,'model_sha256':'b'*64,'cache_condition':'fresh engine','template_id':'native'},'settings':{'max_tokens':128,'temperature':0,'seed':20261225,'stream':True,'top_logprobs':0,'thinking':False},'cases':cs})
