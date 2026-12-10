"""Robust finite tomography; synthetic sets, no asymptotic prime claim."""
import networkx as nx
from collections import Counter, defaultdict
from math import gcd,isqrt,prod
import json

def prime_table(n):
 p=bytearray(b'\x01')*(n+1);p[:2]=b'\0\0'
 for q in range(2,isqrt(n)+1):
  if p[q]:p[q*q::q]=b'\0'*((n-q*q)//q+1)
 return p

def solve(lo,hi,A,B,u,v,wheel,tol):
 L=Counter(n%u for n in B); R=Counter(n%v for n in B)
 E=defaultdict(list)
 for n in range((lo//6+1)*6,hi+1,6):
  if gcd(n+1,wheel)==1:E[n%u,n%v,int(n in A)].append(n)
 g=nx.MultiDiGraph();g.add_node('s',demand=-len(B));g.add_node('t',demand=len(B))
 def edge(a,b,low,high):
  for x in (a,b):
   if x not in g:g.add_node(x,demand=0)
  g.nodes[a]['demand']+=low;g.nodes[b]['demand']-=low
  g.add_edge(a,b,capacity=high-low,weight=0)
 for i in {i for i,j,c in E}:
  edge('s',('L',i),max(0,L[i]-tol),L[i]+tol)
 for j in {j for i,j,c in E}:
  edge(('R',j),'t',max(0,R[j]-tol),R[j]+tol)
 for (i,j,c),vals in E.items():g.add_edge(('L',i),('R',j),key=c,capacity=len(vals),weight=c)
 cost,f=nx.network_simplex(g)
 W=set()
 for (i,j,c),vals in E.items():W.update(vals[:f[('L',i)].get(('R',j),{}).get(c,0)])
 assert len(W)==len(B) and len(A&W)==cost
 l=Counter(n%u for n in W);r=Counter(n%v for n in W)
 assert all(abs(l[i]-L[i])<=tol for i in l.keys()|L.keys()) and all(abs(r[j]-R[j])<=tol for j in r.keys()|R.keys())
 dual=None
 if tol==0:
  h=nx.DiGraph();h.add_node('root')
  def arc(a,b,w):
   if not h.has_edge(a,b) or h[a][b]['weight']>w:h.add_edge(a,b,weight=w)
  for i,j,c in E:
   a,b=('L',i),('R',j);arc('root',a,0);arc('root',b,0)
   flow=f[a][b][c]
   if flow<len(E[i,j,c]):arc(a,b,c)
   if flow:arc(b,a,-c)
  d=nx.single_source_bellman_ford_path_length(h,'root')
  dual=sum(-d['L',i]*n for i,n in L.items())+sum(d['R',j]*n for j,n in R.items())-sum(len(vals)*max(0,-d['L',i]+d['R',j]-c) for (i,j,c),vals in E.items())
  assert dual==cost
 return cost,dual

def erase_budget(lo,hi,A,B,u,v,wheel):
 L=Counter(n%u for n in B); R=Counter(n%v for n in B)
 E=defaultdict(list)
 for n in range((lo//6+1)*6,hi+1,6):
  if n not in A and gcd(n+1,wheel)==1:E[n%u,n%v].append(n)
 g=nx.MultiDiGraph();g.add_node('s',demand=-len(B));g.add_node('t',demand=len(B))
 for i in {i for i,j in E}:
  g.add_edge('s',('L',i),key=0,capacity=L[i],weight=0)
  g.add_edge('s',('L',i),key=1,capacity=len(B),weight=1)
 for j in {j for i,j in E}:
  g.add_edge(('R',j),'t',key=0,capacity=R[j],weight=0)
  g.add_edge(('R',j),'t',key=1,capacity=len(B),weight=1)
 for (i,j),vals in E.items():g.add_edge(('L',i),('R',j),capacity=len(vals),weight=0)
 c,f=nx.network_simplex(g);W=set()
 for (i,j),vals in E.items():W.update(vals[:sum(f['L',i].get(('R',j),{}).values())])
 l=Counter(n%u for n in W);r=Counter(n%v for n in W)
 assert len(W)==len(B) and not A&W
 assert 2*c==sum(abs(l[i]-L[i]) for i in l.keys()|L.keys())+sum(abs(r[j]-R[j]) for j in r.keys()|R.keys())
 return 2*c

def run(x,u,v,blocks):
 p=prime_table(2*x+1);wheel=prod([2,3,5,7,11,13,17,19,23,29,31]);out=[]; budgets=[]; actual=0
 for k in range(blocks):
  lo=x+k*x//blocks;hi=x+(k+1)*x//blocks
  A={n for n in range((lo//6+1)*6,hi+1,6) if p[n-1]};B={n for n in range((lo//6+1)*6,hi+1,6) if p[n+1]}
  actual+=len(A&B)
  out.append([solve(lo,hi,A,B,u,v,wheel,t)[0] for t in (0,1,2)])
  budgets.append(erase_budget(lo,hi,A,B,u,v,wheel))
 return dict(x=x,moduli=[u,v],blocks=blocks,actual=actual,min_overlap=[sum(r[t] for r in out) for t in range(3)],min_L1_erase=sum(budgets))

if __name__=='__main__':
 rows=[run(100000,u,v,b) for u,v in [(786,822),(1806,1866)] for b in (1,4,16,64)]
 expected=[([0,0,0],0),([67,16,3],140),([768,108,11],1380),([936,39,0],3212),([27,8,2],48),([368,102,25],786),([916,73,0],2546),([936,0,0],3744)]
 assert all((r['min_overlap'],r['min_L1_erase'])==e and r['actual']==936 for r,e in zip(rows,expected))
 print(json.dumps({'scope':'finite synthetic sets, exact margins/interval tolerances, no asymptotic claim','results':rows},indent=2))
