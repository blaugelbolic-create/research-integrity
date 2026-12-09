"""Finite countermodel audit: two exact residue marginals, wheel restrictions.
Python 3.10+, networkx 3.6.1. Synthetic B need not be prime.
Objective: minimum overlap with the original A, not a prime-count estimate.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from math import gcd, isqrt, lcm, prod
import networkx as nx


def prime_table(n):
    p = bytearray(b'\x01')*(n+1)
    p[:2] = b'\x00\x00'
    for q in range(2, isqrt(n)+1):
        if p[q]:
            p[q*q::q] = b'\x00'*((n-q*q)//q+1)
    return p


def solve(lo, hi, A, B, u, v, wheel):
    # Each allowed integer is a unit-capacity edge. Cost is 1 iff it is in A.
    left = Counter(n % u for n in B)
    right = Counter(n % v for n in B)
    graph = nx.MultiDiGraph()
    graph.add_node('s', demand=-len(B))
    graph.add_node('t', demand=len(B))
    for r, k in left.items():
        graph.add_edge('s', ('L',r), capacity=k, weight=0)
    for r, k in right.items():
        graph.add_edge(('R',r), 't', capacity=k, weight=0)
    edges = defaultdict(list)
    for n in range((lo//6+1)*6, hi+1, 6):
        i,j = n%u,n%v
        if i in left and j in right and gcd(n+1,wheel)==1:
            edges[i,j,int(n in A)].append(n)
    for (i,j,c), vals in edges.items():
        graph.add_edge(('L',i),('R',j),key=c,capacity=len(vals),weight=c)
    cost, flow = nx.network_simplex(graph)
    witness = set()
    for (i,j,c), vals in edges.items():
        witness.update(vals[:flow[('L',i)].get(('R',j),{}).get(c,0)])
    assert len(witness)==len(B)
    assert Counter(n%u for n in witness)==left
    assert Counter(n%v for n in witness)==right
    assert all(lo<n<=hi and n%6==0 and gcd(n+1,wheel)==1 for n in witness)
    assert len(A & witness)==cost<=len(A & B)
    return cost,witness


def experiment(x,u,v,blocks,wheel_primes):
    primes=prime_table(2*x+1)
    A={n for n in range((x//6+1)*6,2*x+1,6) if primes[n-1]}
    B={n for n in range((x//6+1)*6,2*x+1,6) if primes[n+1]}
    wheel=prod(wheel_primes)
    assert all(gcd(n+1,wheel)==1 for n in B)
    cost=0; witness=set()
    for k in range(blocks):
        lo=x+k*x//blocks; hi=x+(k+1)*x//blocks
        aa={n for n in A if lo<n<=hi}; bb={n for n in B if lo<n<=hi}
        c,w=solve(lo,hi,aa,bb,u,v,wheel)
        cost+=c; witness.update(w)
    assert len(A&witness)==cost
    return {'x':x,'moduli':[u,v],'lcm':lcm(u,v),'blocks':blocks,'wheel_primes':wheel_primes,'A':len(A),'B':len(B),'actual_overlap':len(A&B),'minimum_overlap':cost,'synthetic_nonprimes':sum(not primes[n+1] for n in witness),'witness_sha256':hashlib.sha256(','.join(map(str,sorted(witness))).encode()).hexdigest(),'witness':sorted(witness)}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--large',action='store_true')
    args=ap.parse_args()
    rows=[]
    for x,u,v in [(10000,174,186),(100000,606,618),(100000,786,822),(100000,1806,1866)]+([(1000000,1902,1926)] if args.large else []):
        for blocks in (1,4,16):
            rows.append(experiment(x,u,v,blocks,[2,3,5,7,11,13,17,19,23,29,31]))
    print(json.dumps({'scope':'finite synthetic countermodels; not alternative prime sets or a proof of infinitude','results':rows},indent=2))


if __name__=='__main__': main()
