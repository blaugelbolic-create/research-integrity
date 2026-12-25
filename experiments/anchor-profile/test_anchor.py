import anchor
ps=anchor.plan()
for s in (0,1):
 rows=[]
 for p in [x for x in ps if x['shard']==s]:
  sel=p['oracle']
  val={'SUPPORTED':'E S','REFUTED':'E R','UNKNOWN':'U U'}[p['expected']]
  for a in ('direct','select','full_struct','anchored','oracle'):
   q=anchor.make(p,a,sel) if a=='anchored' else p['static'][a]
   z=p['expected'] if a=='direct' else (','.join(map(str,sel)) or 'NONE') if a=='select' else val
   assert z in q['allowed']
   rows.append(dict(id=p['id'],arm=a,expected=p['expected'],prompt_sha=q['prompt_sha'],raw=z,finish='stop',label=z))
 r=anchor.audit(ps,rows,s)
 assert r['valid']==60 and all(all(v[a]==v['expected'] for a in ('direct','full_struct','anchored','oracle')) for v in r['cases'])
 assert all(v['gold_hit'] for v in r['cases'])
 partial=[x for x in rows if x['arm']!='anchored']
 assert all(x['anchored'] is None for x in anchor.audit(ps,partial,s)['cases'])
print('PASS mock complete and missing anchors')
