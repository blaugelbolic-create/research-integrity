"""Model stress test of the actual public browser triad; no external APIs."""
import hashlib, json, os, pathlib, subprocess, sys
from rie.local_model import sha, validate
p=pathlib.Path('rie/browser-core/tests/evidence-removal')
raw=(p/'fixtures.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='f127e6fe1377ea327bb7c4b6a69f2399d0936e84d2d00a0af79df097cac34d02'
rows=json.loads(raw)['rows']
assert len(rows)==12
def plan(shard,eh,mh):
    arms=[]
    for i,r in enumerate(rows):
        if i%2!=shard:continue
        # Rotate presentation order between independent queries; no shared messages.
        order=r['arms'][i%3:]+r['arms'][:i%3]
        for a in order:
            arms.append({'id':r['id']+'-'+a['id'],'pair':'','relation':'','condition':a['id'],'expected':a['expected'],'messages':[{'role':'user','content':a['prompt']}]})
    # Explicitly transport-only pairing: analysis will join all three arms by fixture ID.
    for i in range(0,len(arms),2):
        a,b=arms[i:i+2]
        for j,c in enumerate([a,b]):
            c['pair']='transport-'+str(i//2)
            c['relation']='invariance' if a['expected']==b['expected'] else 'evidence_change'
            c['condition']=str(j)
    spec={'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':eh,'model_sha256':mh,'cache_condition':'fresh engine per shard; independent query histories; transport pairs not analysis pairs','template_id':'native GGUF chat renderer'},'settings':{'max_tokens':32,'temperature':0,'seed':20261226,'stream':True,'top_logprobs':0,'thinking':False},'cases':arms}
    validate(spec);return spec
def check():
    for r in rows:
        a,b,c=r['arms'];s=r['config'];cond=s['s1'] and s['s2'] if s['rule']=='all' else s['s1'] or s['s2'] if s['rule']=='any' else s['s1']!=s['s2']
        k='b' if cond else 'a';v=s[k+'v'];op='DENIED' if v=='GRANTED' else 'GRANTED'
        assert (a['expected'],b['expected'],c['expected'])==(v,'UNKNOWN',op)
        old=s[k]+': '+v+'.'
        assert a['prompt'].count(old)==1
        assert a['prompt'].replace(old,s[k]+': [decision not provided].')==b['prompt']
        assert a['prompt'].replace(old,s[k]+': '+op+'.')==c['prompt']
    assert sum(len(plan(s,'a'*64,'b'*64)['cases']) for s in range(2))*4==144
    print('PASS 12 independent input states; 144 planned actual calls; matched three-arm prompts')
if __name__=='__main__':
    check()
    if '--check' in sys.argv:sys.exit()
    model,shard,eh,mh=sys.argv[1:5]
    spec=plan(int(shard),eh,mh);out=pathlib.Path('out');out.mkdir(exist_ok=True)
    (out/'plan.json').write_text(json.dumps(spec,indent=2))
    r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(spec),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=3200)
    (out/'events.jsonl').write_text(r.stderr);(out/'receipt.json').write_text(r.stdout)
    if r.returncode:raise SystemExit(r.returncode)
    b=json.loads(r.stdout);assert b['plan_sha256']==sha(spec) and b['planned']==len(spec['cases'])
    print('COMPLETE',b['completed'],'/',b['planned'])
