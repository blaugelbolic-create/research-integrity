# SPDX-License-Identifier: AGPL-3.0-or-later
"""Frozen matched transfer: reference edits vs meaning-preserving rule aliases."""
import ast, collections, hashlib, itertools, json, pathlib, random, re, subprocess, sys
HERE=pathlib.Path(__file__).resolve().parent
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def dump(name,obj):
    (HERE/name).write_text(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
def oracle(prompt):
    # Independent parse of displayed rules, not generator positions.
    fact=re.search(r"^Fact: ([A-Z])\.$",prompt,re.M).group(1)
    rules_section,steps_section=prompt.split("\nRules:\n",1)[1].split("\nProposed steps:\n")
    steps_section=steps_section.split("\nWhich is the FIRST invalid step?",1)[0]
    rules={}
    for line in rules_section.splitlines():
        m=re.fullmatch(r"(R[1-4]): ([A-Z]) -> ([A-Z])",line);assert m
        r,a,b=m.groups();assert r not in rules;rules[r]=(a,b)
    seen={fact};answer=0
    for i,line in enumerate(steps_section.splitlines(),1):
        m=re.fullmatch(r"([1-3])\. Apply (R[1-4]); derive ([A-Z])\.",line);assert m and int(m[1])==i
        r,b=m.group(2,3);a,c=rules[r]
        if a not in seen or b!=c:answer=i;break
        seen.add(b)
    return answer
def changed(a,b):
    return [i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
def relabel(p,shift):
    if shift==0:return p
    suffix='0 = all valid; 1, 2, 3 = step number. Return only the digit.'
    new='; '.join(f'{(k+shift)%4} = '+('all valid' if k==0 else f'step {k}') for k in range(4))+'. Return only the digit.'
    assert p.endswith(suffix)
    return p[:-len(suffix)]+new
def main():
    subprocess.run([sys.executable,str(HERE/'original_transfer.py')],cwd=HERE,check=True)
    orig={x['id']:x['prompt'] for x in json.loads((HERE/'prompts.json').read_text())}
    key=json.loads((HERE/'key.json').read_text());contrasts=json.loads((HERE/'contrasts.json').read_text())
    subjects={name:i for i,name in enumerate(sorted(set(x['context'] for x in key.values())))}
    prompts={};groups=[]
    for group,ids in sorted(contrasts.items()):
        topic,actor,rename,pos,reverse=ast.literal_eval(group)
        a,b=[orig[x] for x in ids];assert all(sha(orig[x])==x for x in ids)
        assert oracle(a)==0 and oracle(b)==pos
        ax,bx=changed(a,b),changed(b,a);assert len(a)==len(b) and ax==bx and len(ax)==1
        # Alias control: the unused rule now has the exact meaning of the original rule at the edited step.
        valid_line=a.split('\nProposed steps:\n')[1].splitlines()[pos-1];invalid_line=b.split('\nProposed steps:\n')[1].splitlines()[pos-1]
        r=re.search(r'Apply (R[1-4]);',valid_line)[1];alt=re.search(r'Apply (R[1-4]);',invalid_line)[1]
        orig_rule=re.search(r'^'+r+r': ([A-Z] -> [A-Z])$',a,re.M)[1]
        def alias(p):
            x,n=re.subn(r'^'+alt+r': [A-Z] -> [A-Z]$',alt+': '+orig_rule,p,flags=re.M);assert n==1;return x
        c,d=alias(a),alias(b);assert oracle(c)==oracle(d)==0
        assert changed(c,d)==ax and len(c)==len(a)==len(d) and c[ax[0]]==a[ax[0]] and d[ax[0]]==b[ax[0]]
        for shift in [0,2]:
            groupids={}
            for arm,p in [('base',a),('invalid',b),('alias_base',c),('alias_edit',d)]:
                t=relabel(p,shift);j=oracle(t);qid=sha(t);row={'id':qid,'prompt':t,'topic':topic,'shard':subjects[topic],'mapping_shift':shift,'expected_step':j,'expected_digit':str((j+shift)%4)}
                if qid in prompts:assert prompts[qid]==row
                prompts[qid]=row;groupids[arm]=qid
            groups.append({'id':sha(group+'|'+str(shift)),'topic':topic,'actor':actor,'rename':rename,'reverse':reverse,'step':pos,'mapping_shift':shift,'edit_char_offset':ax[0],'from_rule':r,'to_rule':alt,'prompts':groupids})
    assert len(prompts)==480 and len(groups)==144
    assert {q for q in orig}<=set(prompts)
    # Per-topic two deterministic repeats, one per output code mapping, after randomized primary calls.
    calls=[]
    for shard in range(3):
        data=sorted((r for r in prompts.values() if r['shard']==shard),key=lambda x:x['id'])
        random.Random(26122026+shard).shuffle(data);assert len(data)==160
        for row in data:calls.append({**row,'call_id':row['id']+'-0','repeat':0})
        for shift in [0,2]:
            for n,row in enumerate([r for r in data if r['mapping_shift']==shift][:3],1):
                calls.append({**row,'call_id':row['id']+'-1','repeat':1})
    assert len(calls)==498 and len({r['call_id'] for r in calls})==498
    assert len({g['id'] for g in groups})==144
    dump('plan.json',{'calls':calls,'contrasts':groups,'subject_codes':subjects})
    print('480 distinct prompts, 144 paired four-arm contrasts, 18 repeats, 498 calls per model')
if __name__=='__main__':main()
