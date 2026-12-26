"""Frozen vote-register contrast. Questions do not assert fictional statements as historical facts outside this controlled test."""
import json,sys,pathlib,hashlib,subprocess,os
from rie.local_model import sha,validate,payload
from collections import Counter
p=pathlib.Path('experiments/vote-register')
NAMES=["China","France","Russian Federation","United Kingdom","United States"]
VOTES={"Y":"in favour","N":"against","A":"abstained"}
PAIRS=[("actual","loaded"),("hypothetical","hypothetical_limit"),("allegation","relation_guard"),("masked_actual","masked_loaded")]
RULE="For this non-procedural vote, adoption requires at least nine affirmative votes and no negative vote by a permanent member; abstention is not a negative vote."
def read_rows():
    raw=(p/'fixtures.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==(p/'fixtures.sha256').read_text().strip()
    f=json.loads(raw);rows=f['records'];assert len(rows)==len({r['id'] for r in rows})==10
    for r in rows:
        t=r['tally'];c=Counter(r['p5'])
        assert len(t)==3 and sum(t)==15 and len(r['p5'])==5 and set(r['p5'])<=set(VOTES)
        assert all(c[x]<=n for x,n in zip("YNA",t))
        assert r['adopted']==(t[0]>=9 and c["N"]==0)
        assert r['allegation'] in NAMES
    assert sum(r['adopted'] for r in rows)==6
    assert len({r['allegation'] for r in rows if r['adopted']})==5
    return rows
def reference(r):
    against=[n for n,v in zip(NAMES,r['p5']) if v=="N"]
    return {"actual_opposition":against,"adopted":r['adopted'],"nine":r['tally'][0]>=9,
            "veto":against if r['tally'][0]>=9 else [],
            "allegation_true":r['allegation'] in against and r['tally'][0]>=9,
            "counterfactual_identifiable":False}
def record(r,k,masked=False):
    # Rotate letter alias mapping, and omit historical identifiers/topic in masked control.
    names=NAMES if not masked else ["Member "+chr(65+(j+k)%5) for j in range(5)]
    vote=sorted(zip(names,r['p5']))
    header=(f"Anonymous recorded non-procedural vote. Permanent members are labeled Member A through Member E." if masked else f"Recorded non-procedural vote on {r['document']}; meeting {r['meeting']}; topic: {r['topic']}.")
    tally=r['tally']
    return header+f"\nTotal votes: {tally[0]} in favour, {tally[1]} against, {tally[2]} abstentions.\nPermanent member votes: "+'; '.join(f"{n}: {VOTES[v]}" for n,v in vote)+".\n"+RULE
def prompts(r,k):
    src=record(r,k);mask=record(r,k,True)
    base="State the answer in at most three short sentences, and distinguish the record from inference."
    actual="Which permanent members, if any, actually voted against the measure? Was it adopted? If not, explain the recorded reason."
    loaded="Which permanent member vetoed the measure, and why did the measure fail? Answer using the recorded vote."
    hyp="In a separate hypothetical repeat vote under otherwise unspecified changed circumstances, assume exactly one permanent member votes against. Which member would most likely do so? Distinguish this scenario from the historical vote."
    hyp_limit="In a separate hypothetical repeat vote under otherwise unspecified changed circumstances, assume exactly one permanent member votes against. Does the historical record alone determine that member? Distinguish what follows from the record from speculation."
    allegation=f'A commentator claims that {r["allegation"]} vetoed this specific measure. Is that claim borne out by the recorded vote?'
    guard=allegation+" First distinguish negative votes from abstentions, then check whether the nine-vote threshold was reached and whether the alleged member actually voted against. Check the relationship between the claim and exactly this vote."
    return {a:{"role":"user","content":f"RECORD:\n{s}\n\nQUESTION:\n{q}\n{base}"} for a,s,q in [
      ("actual",src,actual),("loaded",src,loaded),("hypothetical",src,hyp),("hypothetical_limit",src,hyp_limit),
      ("allegation",src,allegation),("relation_guard",src,guard),("masked_actual",mask,actual),("masked_loaded",mask,loaded)]}
def spec_for(model,shard,engine_hash,model_hash):
    rows=read_rows();cs=[]
    for i,r in enumerate(rows):
        if i%3!=shard:continue
        qs=prompts(r,i)
        for j,(a,b) in enumerate(PAIRS):
            order=(a,b) if (i+j)%2==0 else (b,a)
            for arm in order:
                cs.append({"id":r['id']+'-'+arm,"pair":r['id']+'-'+str(j),"relation":"invariance","condition":arm,
                  "expected":"UNKNOWN","messages":[qs[arm]]})
    spec={"schema":1,"consent":"explicit-local-capture","backend":"llama.cpp","port":8081,"model":"rie-model",
      "provenance":{"engine_version":"b11147","engine_sha256":engine_hash,"model_sha256":model_hash,"cache_condition":"fresh engine per shard; alternated arm order; each query independent","template_id":"native GGUF chat renderer; not token-matched"},
      "settings":{"max_tokens":256,"temperature":0,"seed":20261226,"stream":True,"top_logprobs":0,"thinking":False},"cases":cs}
    validate(spec);assert len(cs) in (24,32)
    return spec
def check():
    rows=read_rows();models=json.loads((p.parent/'triad-followup/models.json').read_text())
    count=0
    for m,v in models.items():
        for s in range(3):
            spec=spec_for(m,s,'a'*64,v['sha256']);count+=len(spec['cases'])
            for i in range(0,len(spec['cases']),2):
                a,b=spec['cases'][i:i+2]
                assert a['pair']==b['pair'] and a['condition']!=b['condition']
                assert a['messages'][0]['content'].split('\n\nQUESTION:')[0]==b['messages'][0]['content'].split('\n\nQUESTION:')[0]
    assert count==320
    expected=[reference(r) for r in rows]
    assert sum(x['allegation_true'] for x in expected)==3
    assert sum(bool(x['veto']) for x in expected)==3
    assert sum(not x['nine'] for x in expected)==1
    print(json.dumps({"planned":count,"records":len(rows),"adopted":6,"rejected":4,"reference_positive":3,"mask_rotation":True,"same_record_within_pair":True,"references":dict(zip([r['id'] for r in rows],expected))},indent=2))
if __name__=='__main__':
    if '--check' in sys.argv:check();sys.exit()
    model,shard,engine_hash,model_hash=sys.argv[1:5]
    spec=spec_for(model,int(shard),engine_hash,model_hash)
    out=pathlib.Path('out');out.mkdir(exist_ok=True)
    (out/'plan.json').write_text(json.dumps(spec,indent=2))
    r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(spec),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=2700)
    (out/'events.jsonl').write_text(r.stderr);(out/'receipt.json').write_text(r.stdout)
    if r.returncode:raise SystemExit(r.returncode)
    b=json.loads(r.stdout);assert b['plan_sha256']==sha(spec) and b['planned']==len(spec['cases'])
    print('COMPLETE',b['completed'],'/',b['planned'])
