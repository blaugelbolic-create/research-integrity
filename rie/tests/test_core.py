# SPDX-License-Identifier: AGPL-3.0-or-later
import copy,itertools,json,random,unittest,hashlib
from pathlib import Path
from rie.core import analyze,regression,plan,compare_observations,review,LimitError
ROOT=Path(__file__).resolve().parents[1]
def fixture():return json.loads((ROOT/"examples/network.json").read_text())
def req():return json.loads((ROOT/"examples/review.json").read_text())
class KernelTests(unittest.TestCase):
    def test_alternatives_and_copies(self):
        p=fixture();x=analyze(p)["conclusions"]["P"]
        self.assertEqual(x["status"],"SUPPORTED")
        self.assertEqual(len(x["support"]),3)
        self.assertIn(["c","d","r2"],x["support"])
        self.assertEqual(x["support_origins"].count("rootA"),1)
        self.assertNotIn("copyA",x["support_origins"])
        y=analyze(p,["a","a_copy"])["conclusions"]
        self.assertEqual(y["P"]["status"],"SUPPORTED")
        self.assertEqual(y["T"]["status"],"SUPPORTED")
        self.assertEqual(y["Q"]["status"],"SUPPORTED")
        z=analyze(p,["b","c"])["conclusions"]
        self.assertEqual(z["P"]["status"],"UNKNOWN")
        self.assertEqual(z["T"]["status"],"UNKNOWN")
        self.assertEqual(z["Q"]["status"],"SUPPORTED")
    def test_common_premise(self):
        y=analyze(fixture(),["h"])["conclusions"]
        self.assertEqual([y[k]["status"] for k in ("P","T","Q")],["SUPPORTED","UNKNOWN","UNKNOWN"])
    def test_contradiction_and_scope(self):
        p=req()["packet"];a=analyze(p)["conclusions"]
        self.assertEqual(a["P"]["status"],"BOTH")
        self.assertEqual(a["!P"]["status"],"BOTH")
        self.assertEqual(a["T"]["status"],"SUPPORTED")
        self.assertEqual(a["Q"]["status"],"SUPPORTED")
        self.assertEqual(a["Z"]["status"],"UNKNOWN")
        self.assertEqual(analyze(p,["n"])["conclusions"]["P"]["status"],"SUPPORTED")
        p["rules"][0]["scope"]="global"
        with self.assertRaises(ValueError):analyze(p)
    def test_regression(self):
        p=fixture();q=copy.deepcopy(p)
        q["facts"][0]["source"]["version"]="2"
        r=regression(p,q)["targets"]
        self.assertEqual(r["P"]["change"],"CHANGED")
        self.assertEqual(r["T"]["change"],"CHANGED")
        self.assertEqual(r["Q"]["change"],"UNCHANGED_IN_DECLARED_MODEL")
        self.assertIn("a",r["P"]["source_changes"])
        q=copy.deepcopy(p);q["rules"][0]["if"]=["A"]
        self.assertEqual(regression(p,q)["targets"]["P"]["change"],"CHANGED")
    def test_order_invariance(self):
        p=fixture();q=copy.deepcopy(p)
        for k in ("facts","rules","origins"):q[k].reverse()
        self.assertEqual(analyze(p)["conclusions"],analyze(q)["conclusions"])
    def test_cycle_no_self_support(self):
        p=fixture();p["facts"]=[];p["rules"]=[{**p["rules"][0],"if":["T"],"then":"P"},{**p["rules"][1],"if":["P"],"then":"T"}]
        a=analyze(p)["conclusions"]
        self.assertEqual(a["T"]["status"],"UNKNOWN")
        self.assertEqual(a["P"]["status"],"UNKNOWN")
    def test_reject_invalid(self):
        for mutate in [lambda p:p["facts"].append(copy.deepcopy(p["facts"][0])),lambda p:p["origins"][0].update(parents=["copyA"]),lambda p:p["facts"][0].update(status="verified-by-model"),lambda p:p["facts"][0]["source"].update(excerpt="abc",excerpt_sha256="0"*64)]:
            p=fixture();mutate(p)
            with self.assertRaises(ValueError):analyze(p)
    def test_exact_oracle_256_worlds(self):
        # Exhaustive independent truth-table reference and every one-bit intervention.
        p=fixture();p["facts"]=[p["facts"][i] for i in [0,2,3,4,5,6,7]]
        p["facts"][-1]["status"]="admitted"
        p["facts"].append({**p["facts"][-1],"id":"m","literal":"!Q"})
        expected=["A","B","C","D","H","J","!P","!Q"]
        self.assertEqual([f["literal"] for f in p["facts"]],expected)
        ids=[f["id"] for f in p["facts"]]
        def stat(p,n):return "BOTH" if p and n else "SUPPORTED" if p else "REFUTED" if n else "UNKNOWN"
        def oracle(bits):
            a,b,c,d,h,j,n,m=bits;P=(a and b) or (c and d)
            return [stat(P,n),stat(P and h,False),stat(h and j,m)]
        results={}
        for bits in itertools.product((0,1),repeat=8):
            x=analyze(p,[i for i,v in zip(ids,bits) if not v])["conclusions"]
            actual=[x[k]["status"] for k in ("P","T","Q")]
            self.assertEqual(actual,oracle(bits))
            results[bits]=actual
        count=0
        for bits in results:
            for i,b in enumerate(bits):
                if b:continue
                q=list(bits);q[i]=1;q=tuple(q)
                self.assertEqual([x!=y for x,y in zip(results[bits],results[q])],[x!=y for x,y in zip(oracle(bits),oracle(q))])
                count+=1
        self.assertEqual(count,1024)
    def test_cuts_against_exhaustive_removals(self):
        p=fixture()
        ids=[r["id"] for r in p["facts"]+p["rules"] if r["status"]=="admitted"]
        # A smaller network verifies rule-removal AND alternate fact support explicitly.
        p["targets"]=["P"];p["rules"]=p["rules"][:2];p["facts"]=p["facts"][:5]
        ids=[r["id"] for r in p["facts"]+p["rules"]]
        bad=[]
        for n in range(len(ids)+1):
            for subset in itertools.combinations(ids,n):
                s=set(subset)
                if any(t<=s for t in bad):continue
                if analyze(p,list(s))["conclusions"]["P"]["status"]=="UNKNOWN":bad.append(s)
        got=analyze(p)["conclusions"]["P"]["minimal_removals"]
        self.assertEqual({frozenset(s) for s in got},{frozenset(s) for s in bad})
    def test_minimax(self):
        s=req()["countermodels"];p=plan(s)
        self.assertEqual((p["worst_case_cost"],p["optimal_queries"]),(1,["inspect_N"]))
        s["known"]={"inspect_N":"absent"}
        self.assertTrue(plan(s)["stop"])
        s["known"]={"inspect_N":"invalid"}
        self.assertEqual(plan(s)["status"],"INCONSISTENT")
        s=req()["countermodels"];s["worlds"][1]["answers"]=copy.deepcopy(s["worlds"][0]["answers"])
        self.assertEqual(plan(s)["status"],"INDISTINGUISHABLE")
    def test_provenance_planning_reference(self):
        pos=[["A","B","C"],["AB","C"],["AC","B"],["BC","A"],["ABC"]]
        neg=[["D","E"],["DE"]]
        pairs=["AB","AC","BC","DE"];worlds=[]
        for i,(p,n) in enumerate(itertools.product(pos,neg)):
            worlds.append({"id":f"w{i}","decision":str((len(p)>len(n))-(len(p)<len(n))),
                "answers":{q:str(int(any(set(q)<=set(b) for b in p+n))) for q in pairs}})
        s={"exhaustive":True,"worlds":worlds,"queries":[{"id":q,"cost":1} for q in pairs]}
        counts={}
        for v in itertools.product([None,"0","1"],repeat=4):
            s["known"]={q:a for q,a in zip(pairs,v) if a is not None}
            r=plan(s)
            if r["status"]=="INCONSISTENT":continue
            k=r["worst_case_cost"];counts[k]=counts.get(k,0)+1
        self.assertEqual(counts,{0:35,1:22,2:10,3:4,4:1})
    def test_observation_audit(self):
        r=compare_observations(req()["observations"])
        self.assertEqual(r["pairs"]["invariance_invariant_wrong"],1)
        self.assertEqual(r["pairs"]["evidence_change_both_correct"],1)
    def test_registry(self):
        from rie.registry import registry
        r=registry();self.assertEqual(r["schema"],1)
        self.assertGreaterEqual(len(r["studies"]),7)
        self.assertTrue(all(x["url"] and x["limit"] for x in r["studies"]))
    def test_unified_review(self):
        x=review(req())
        self.assertEqual(x["evidence"]["conclusions"]["P"]["status"],"BOTH")
        self.assertEqual(x["query_plan"]["optimal_queries"],["inspect_N"])
        self.assertTrue(any(r["reason"]=="BOTH" for r in x["obligations"]))
        self.assertEqual(x["regression"]["targets"]["Q"]["change"],"UNCHANGED_IN_DECLARED_MODEL")
if __name__=="__main__":unittest.main()
