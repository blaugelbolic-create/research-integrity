# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bounded ProofWriter controlled-English parser. Fail closed on unsupported syntax.
No gold label input to compile_theory or inference. No natural-language completeness claim.
Retrospective compiler developed on 36 recorded benchmark cases; prospective holdout required.
"""
import re, json, zipfile, hashlib, collections
from rie.core import analyze
ATTR='big|blue|cold|furry|green|kind|nice|quiet|red|rough|round|smart|white|young'
VERBS={'chases':'chase','eats':'eat','likes':'like','needs':'need','sees':'see','visits':'visit'}
SUB=r'(?:the [a-z]+(?: [a-z]+)?|[A-Z][a-z]+|someone|something|it|they)'
OBJ=r'(?:the [a-z]+(?: [a-z]+)?|[A-Z][a-z]+)'
VAR={'someone','something','it','they'}
class Unsupported(ValueError): pass

def atom(text, previous=None):
    text=text.strip()
    m=re.fullmatch(rf'({SUB}) (?:is|are) (not )?({ATTR})',text,re.I)
    if m:
        a,negative,p=m.groups();return (bool(negative),p.lower(),(entity(a),))
    m=re.fullmatch(rf'({SUB}) (does not |do not )?({"|".join(list(VERBS)+list(VERBS.values()))}) ({OBJ})',text,re.I)
    if m:
        a,negative,p,b=m.groups();return (bool(negative),VERBS.get(p.lower(),p.lower()),(entity(a),entity(b)))
    m=re.fullmatch(rf'(not )?({ATTR})',text,re.I)
    if m and previous is not None:
        return (bool(m[1]),m[2].lower(),(previous[2][0],))
    raise Unsupported(text)

def entity(text):
    t=text.lower();return '$' if t in VAR else t.removeprefix('the ').replace(' ','_')

def parse_sentence(s):
    if s.startswith('If '):
        parts=s[3:].split(' then ')
        if len(parts)!=2:raise Unsupported(s)
        ants=[]
        for a in parts[0].split(' and '):ants.append(atom(a,ants[-1] if ants else None))
        return ants,atom(parts[1])
    m=re.fullmatch(rf'(?:All )?((?:not )?(?:{ATTR})(?:, (?:not )?(?:{ATTR}))*) (?:people|things) are ((?:not )?(?:{ATTR}))',s,re.I)
    if m:
        return [atom('something is '+a) for a in m[1].split(', ')],atom('something is '+m[2])
    return [],atom(s)

def compile_theory(theory,question):
    if not theory.endswith('.') or not question.endswith('.'):raise Unsupported('sentence punctuation')
    statements=theory[:-1].split('. ')
    rules=[parse_sentence(s) for s in statements]
    query=atom(question[:-1]);all_atoms=[query]+[a for ants,head in rules for a in ants+[head]]
    entities=sorted({x for _,_,args in all_atoms for x in args if x!='$'})
    if '$' in query[2] or not entities:raise Unsupported('nonground query or no constants')
    def ground(a,e):
        n,p,args=a;return ('!' if n else '')+p+':'+':'.join(e if x=='$' else x for x in args)
    scope='proofwriter:controlled_english'
    facts=[];ground_rules=[]
    for i,(ants,head) in enumerate(rules):
        variables=any('$' in a[2] for a in ants+[head])
        if variables and not ants:raise Unsupported('nonground fact')
        if '$' in head[2] and not any('$' in a[2] for a in ants):raise Unsupported('unbound consequent variable')
        for e in entities if variables else ['']:
            row={'id':f's{i}'+(':'+e if variables else ''),'scope':scope,'status':'admitted','source':{'uri':'urn:proofwriter:theory:'+hashlib.sha256(theory.encode()).hexdigest(),'version':'recorded','locator':str(i),'excerpt':statements[i]+'.'}}
            if ants:ground_rules.append({**row,'if':[ground(a,e) for a in ants],'then':ground(head,e)})
            else:facts.append({**row,'literal':ground(head,e)})
    return {'schema':1,'scope':scope,'origins':[],'facts':facts,'rules':ground_rules,'targets':[ground(query,'')]}

def reference(packet):
    # Separate forward-set oracle; shares parser, not RIE's support enumeration.
    s={r['literal'] for r in packet['facts']}
    while True:
        nxt=s|{r['then'] for r in packet['rules'] if set(r['if'])<=s}
        if nxt==s:break
        s=nxt
    q=packet['targets'][0];neg=q[1:] if q.startswith('!') else '!'+q
    return 'BOTH' if q in s and neg in s else 'SUPPORTED' if q in s else 'REFUTED' if neg in s else 'UNKNOWN'

def audit(report):
    out=[]
    for c in report['cases']:
        try:
            if 'NatLang' in c['dataset_id']:raise Unsupported('unrestricted natural-language paraphrase')
            p=compile_theory(c['theory'],c['question'])
            result=analyze(p)['conclusions'][p['targets'][0]]
            assert result['status']==reference(p)
            pred={'SUPPORTED':'True','REFUTED':'False','UNKNOWN':'Unknown','BOTH':'Both'}[result['status']]
            out.append({'id':c['id'],'prediction':pred,'gold':c['gold'],'match':pred==c['gold'],'support':result['support'],'counter_support':result['counter_support'],'sources':{r['id']:r['source']['excerpt'] for r in p['facts']+p['rules']},'packet':p})
        except Unsupported as exc:out.append({'id':c['id'],'status':'UNSUPPORTED_GRAMMAR','reason':str(exc)})
    return out

def regression_checks(out):
    import copy
    counts=collections.Counter()
    for x in out:
        if 'packet' not in x:continue
        p=x['packet'];target=p['targets'][0];base=analyze(p)['conclusions'][target]
        q=copy.deepcopy(p);q['targets']=[target[1:] if target.startswith('!') else '!'+target]
        expected={'SUPPORTED':'REFUTED','REFUTED':'SUPPORTED','UNKNOWN':'UNKNOWN','BOTH':'BOTH'}[base['status']]
        assert reference(q)==analyze(q)['conclusions'][q['targets'][0]]['status']==expected
        counts['negation']+=1
        q=copy.deepcopy(p);q['facts'].reverse();q['rules'].reverse()
        assert analyze(q)['conclusions']==analyze(p)['conclusions']
        counts['reorder']+=1
        for row in p['facts']+p['rules']:
            q=copy.deepcopy(p)
            for k in ('facts','rules'):q[k]=[r for r in q[k] if r['id']!=row['id']]
            got=analyze(p,[row['id']])['conclusions'][target]['status']
            assert got==reference(q)
            counts['single_removal']+=1
            counts['status_changes']+=got!=base['status']
        for cut_key,field in [('minimal_removals','support'),('minimal_counter_removals','counter_support')]:
            for cut in base[cut_key]:
                assert not analyze(p,cut)['conclusions'][target][field]
                counts['cuts']+=1
                for k in cut:
                    assert analyze(p,[v for v in cut if v!=k])['conclusions'][target][field]
                    counts['cut_minimality']+=1
    return dict(counts)

if __name__=='__main__':
    import sys
    raw=open(sys.argv[1],'rb').read()
    assert hashlib.sha256(raw).hexdigest()=='568a6c0ff95a5caa3a53fe9407099af6410e2b6f46ff103cdb4c1f976ae85f59'
    with zipfile.ZipFile(sys.argv[1]) as z:report=json.loads(z.read('benchmark-output/report.json'))
    out=audit(report);json.dump(out,open(sys.argv[2],'w'),indent=2)
    print('covered',sum('match' in x for x in out),'correct',sum(x.get('match',False) for x in out))
    print(json.dumps(regression_checks(out)))
