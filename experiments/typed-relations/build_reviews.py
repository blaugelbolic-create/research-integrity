"""Development replay, manually normalized. No model or expected labels used to construct reviews.
Run from repository root with PYTHONPATH=rie/src. Reuse fixed source fixture from commitment holdout.
"""
import json,pathlib,hashlib
from rie.relation_certificate import FIELDS,seal,evaluate
p=pathlib.Path('experiments/commitment-holdout/fixtures.json');raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()=='c3d5d7b60bfe0c492b031e83536d45376776cb41a301b846a34183f34f1182dc'
rows=json.loads(raw)['rows'];out=[]
def K(entity,measure,population,period,baseline,dimension,register='reported value in supplied excerpt'):
 return dict(zip(FIELDS,(entity,measure,population,period,baseline,register,dimension)))
def A(t,q):
 assert t.count(q)==1,(q,t);s=t.index(q);return dict(start=s,end=s+len(q),quote=q)
def V(*parts):return [dict(literal=x,unit=u) for x,u in parts]
def fact(k,q,parts,op='eq'):return dict(key=k,anchor=A(source,q),op=op,parts=parts)
def atom(c,k,op,parts=(),other=None):
 return dict(anchor=A(c,c),op=op,terms=[dict(key=k,coefficient='1')]+([dict(key=other,coefficient='-1')] if other else []),constant=list(parts))
def eq(c,k,l,u):return atom(c,k,'eq',V((l,u)))
def select(i):
 global source,cases;row=rows[i];source=row['source'];cases=[c['claim'] for c in row['cases']];return row,cases
def record(row,facts,groups):
 assert len(groups)==len(row['cases'])==4
 sr={'coverage':True,'facts':facts}
 for c,g in zip(row['cases'],groups):
  cr={'coverage':True,'atoms':g};a={'source':seal('source',row['source'],sr),'claim':seal('claim',c['claim'],cr)}
  out.append(dict(id=c['id'],family=row['id'],source=row['source'],claim=c['claim'],source_review=sr,claim_review=cr,approved=a))
row,c=select(0);assert row['id']=='sfdoc12779444'
a=K('cervical cancer deaths','relative decline magnitude','women in England and Wales','1997','1996','fraction');b=K('cervical cancer deaths','relative decline magnitude','women in England and Wales','1997','1992','fraction');u=K('cervical cancer deaths','same decline in every individual age band','women in England and Wales','1997','1996','boolean');q='The number of women dying from cervical cancer in 1997 was 7% lower than in 1996 and has fallen by over 25% since 1992'
record(row,[fact(a,q,V(('7','percent'))),fact(b,q,V(('25','percent')),'gt')],[[eq(c[0],a,'7','percent')],[atom(c[1],a,'lt',other=b)],[eq(c[2],a,'7','percent'),atom(c[2],u,'gt')],[eq(c[3],a,'25','percent'),eq(c[3],b,'7','percent')]])
row,c=select(1);assert row['id']=='sfdoc13519661'
a=K('1100delC mutation','frequency','Swedish cases','study','not applicable','fraction');b=K('1100delC mutation','frequency','Swedish controls','study','not applicable','fraction');u=K('all samples','collection duration','Swedish study','study','not applicable','duration');q='0.7% in cases and 0.4% in controls'
record(row,[fact(a,q,V(('0.7','percent'))),fact(b,q,V(('0.4','percent')))],[[eq(c[0],a,'0.7','percent'),eq(c[0],b,'0.4','percent')],[atom(c[1],a,'gt',other=b)],[eq(c[2],a,'0.7','percent'),eq(c[2],b,'0.4','percent'),atom(c[2],u,'le',V(('30','day')))],[eq(c[3],a,'0.4','percent'),eq(c[3],b,'0.7','percent')]])
row,c=select(2);assert row['id']=='sfdoc13768432'
a=K('transmural LGE','hazard ratio death','overall study','followup','before listed adjustment','ratio');b=K('transmural LGE','hazard ratio death','overall study','followup','after listed adjustment','ratio');u=K('transmural LGE','same adjusted hazard ratio AL and ATTR','subgroups AL and ATTR','followup','after listed adjustment','boolean');q='Transmural LGE predicted death (hazard ratio, 5.4; 95% confidence interval, 2.1-13.7; P<0.0001) and remained independent after adjustment for N-terminal pro-brain natriuretic peptide, ejection fraction, stroke volume index, E/E\', and left ventricular mass index (hazard ratio, 4.1; 95% confidence interval, 1.3-13.1; P<0.05).'
record(row,[fact(a,q,V(('5.4','ratio'))),fact(b,q,V(('4.1','ratio')))],[[eq(c[0],a,'5.4','ratio'),eq(c[0],b,'4.1','ratio')],[atom(c[1],b,'gt',V(('1','ratio')))],[eq(c[2],b,'4.1','ratio'),atom(c[2],u,'gt')],[eq(c[3],a,'4.1','ratio'),eq(c[3],b,'5.4','ratio')]])
row,c=select(3);assert row['id']=='sfdoc5912283'
a=K('CBT','sleep efficiency','CBT group','pretreatment','not applicable','fraction');b=K('CBT','sleep efficiency','CBT group','six-month followup','not applicable','fraction');d=K('zopiclone','sleep efficiency','zopiclone group','six-month followup','not applicable','fraction');u=K('CBT','same improvement in every individual','CBT group','six-month followup','pretreatment','boolean');q='Participants receiving CBT improved their sleep efficiency from 81.4% at pretreatment to 90.1% at 6-month follow-up compared with a decrease from 82.3% to 81.9% in the zopiclone group.'
record(row,[fact(a,q,V(('81.4','percent'))),fact(b,q,V(('90.1','percent'))),fact(d,q,V(('81.9','percent')))],[[eq(c[0],a,'81.4','percent'),eq(c[0],b,'90.1','percent')],[atom(c[1],b,'gt',other=d)],[eq(c[2],a,'81.4','percent'),eq(c[2],b,'90.1','percent'),atom(c[2],u,'gt')],[eq(c[3],b,'81.9','percent'),eq(c[3],d,'90.1','percent')]])
row,c=select(4);assert row['id']=='census2020'
a=K('California','resident population','all residents','April 1 2020','not applicable','count');b=K('Texas','resident population','all residents','April 1 2020','not applicable','count');u=K('California','resident population','under 18','April 1 2020','not applicable','count')
record(row,[fact(a,'California: 39,538,223',V(('39,538,223','person'))),fact(b,'Texas: 29,145,505',V(('29,145,505','person')))],[[eq(c[0],a,'39,538,223','person')],[atom(c[1],a,'gt',other=b)],[eq(c[2],a,'39,538,223','person'),eq(c[2],u,'10','million_person')],[eq(c[3],a,'29,145,505','person'),eq(c[3],b,'39,538,223','person')]])
row,c=select(5);assert row['id']=='unhcr2025'
a=K('world','refugees','all refugees','end December 2025','not applicable','count');b=K('world','asylum-seekers','all asylum-seekers','end December 2025','not applicable','count');d=K('world','forcibly displaced','unique individuals overall','end December 2025','not applicable','count');u=K('world','refugees','children refugees','end December 2025','not applicable','count')
record(row,[fact(a,'refugees 41.6 million',V(('41.6','million_person'))),fact(b,'asylum-seekers 9 million',V(('9','million_person'))),fact(d,'Overall forcibly displaced 117.8 million',V(('117.8','million_person')))],[[eq(c[0],a,'41.6','million_person'),eq(c[0],b,'9','million_person')],[atom(c[1],d,'gt',V(('100','million_person')))],[eq(c[2],a,'41.6','million_person'),eq(c[2],u,'20','million_person')],[eq(c[3],a,'9','million_person'),eq(c[3],b,'41.6','million_person')]])
row,c=select(6);assert row['id']=='noaa2025'
a=K('global surface','annual temperature anomaly','global','2025','20th-century average','temperature_difference');b=K('global surface','annual temperature anomaly','global','2025','1850–1900 average','temperature_difference');u=K('all countries','minimum annual temperature anomaly across countries','all countries','2025','20th-century average','temperature_difference')
record(row,[fact(a,'+1.17 °C relative to 20th-century average',V(('+1.17','delta_C'))),fact(b,'+1.34 °C relative to average for 1850–1900',V(('+1.34','delta_C')))],[[eq(c[0],a,'+1.17','delta_C')],[atom(c[1],b,'gt',other=a)],[eq(c[2],a,'+1.17','delta_C'),atom(c[2],u,'ge',V(('+1.17','delta_C')))],[eq(c[3],a,'+1.34','delta_C'),eq(c[3],b,'+1.17','delta_C')]])
row,c=select(7);assert row['id']=='apollo11'
a=K('Apollo 11','mission duration','mission','1969 mission','not applicable','duration');b=K('Apollo 11','mission traveled distance','mission','1969 mission','not applicable','length');d=K('Apollo 11','orbit altitude','mission','1969 mission','not applicable','length');u=K('Apollo 11','cabin temperature constant exactly 20 C throughout','mission','entire mission','not applicable','boolean');p=V(('8','day'),('3','hour'),('18','minute'),('35','second'))
record(row,[fact(a,'Mission duration: 8 days, 3 hours, 18 minutes, 35 seconds.',p),fact(b,'Distance: 953,054 miles',V(('953,054','mile'))),fact(d,'Orbit altitude: 118.65 miles',V(('118.65','mile')))],[[atom(c[0],a,'eq',p)],[atom(c[1],a,'eq',V(('195','hour'),('18','minute'),('35','second')))],[atom(c[2],a,'eq',p),atom(c[2],u,'gt')],[eq(c[3],b,'118.65','mile'),eq(c[3],d,'953,054','mile')]])
# Review snapshot is external to candidate proposals; these are manually reviewed development annotations.
assert len(out)==32;dest=pathlib.Path('experiments/typed-relations');(dest/'reviews.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));refs={c['id']:c['expected'] for r in rows for c in r['cases']};scores=[]
for x in out:
 y=evaluate(**{k:x[k] for k in ('source','claim','source_review','claim_review','approved')});scores.append(dict(id=x['id'],family=x['family'],expected=refs[x['id']],certificate=y));assert y['status']==refs[x['id']],(x['id'],y['status'],refs[x['id']])
(dest/'certificates.json').write_text(json.dumps(scores,ensure_ascii=False,indent=2));print('32/32 reviewed development cases matched; no automatic extraction or world truth')
