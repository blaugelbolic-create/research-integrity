# SPDX-License-Identifier: AGPL-3.0-or-later
import copy,itertools,json,random,tempfile,unittest,hashlib
from pathlib import Path
from rie.core import analyze,plan
from rie.integrity import source_audit,guarded_review
from rie import state,ledger,evaluation,falsify
ROOT=Path(__file__).resolve().parents[1]
def fixture():return json.loads((ROOT/"examples/network.json").read_text())
def request():return json.loads((ROOT/"examples/review.json").read_text())
def example_receipt(p):
    item=p["facts"][0];s=item["source"];s["excerpt"]="A is supported."
    text="Header\nA is supported.\nFooter"
    s["sha256"]=hashlib.sha256(text.encode()).hexdigest()
    return {"item":item["id"],"retrieval_id":"test-local","uri":s["uri"],"version":s["version"],"locator":s["locator"],"text":text,"start":7,"end":22}
def op(packet,id="e1",**kw):return {"id":id,"kind":"replace_packet","packet":packet,"reason":"test controlled revision",**kw}
def approval(preview):return {"decision":"approve","preview_digest":preview["preview_digest"]}
class IntegrationTests(unittest.TestCase):
    def test_receipt_not_truth(self):
        p=fixture();r=example_receipt(p)
        a=source_audit(p)
        self.assertEqual(a["items"]["a"]["status"],"NOT_CHECKED")
        self.assertFalse(a["targets"]["P"]["truth_verified"])
        a=source_audit(p,[r]);self.assertEqual(a["items"]["a"]["status"],"TEXT_MATCH")
        self.assertFalse(a["targets"]["P"]["truth_verified"])
        r["text"]="X"+r["text"][1:]
        self.assertEqual(source_audit(p,[r])["items"]["a"]["status"],"DOCUMENT_MISMATCH")
    def test_excerpt_and_locator(self):
        p=fixture();r=example_receipt(p);r["end"]-=1
        self.assertEqual(source_audit(p,[r])["items"]["a"]["status"],"EXCERPT_MISMATCH")
        r["locator"]="different"
        self.assertEqual(source_audit(p,[r])["items"]["a"]["status"],"IDENTITY_MISMATCH")
    def test_duplicate_origin(self):
        p=fixture()
        p["facts"][1]["source"]=copy.deepcopy(p["facts"][0]["source"])
        p["facts"][1]["origin"]="rootB"
        a=source_audit(p)
        self.assertTrue(any(x["items"]==["a","a_copy"] for x in a["aliases"]))
        self.assertTrue(a["targets"]["P"]["source_aliases"])
    def test_conditional_stop(self):
        s=request()["countermodels"];s["worlds"]=s["worlds"][:1];s["exhaustive"]=False
        p=plan(s);self.assertTrue(p["conditional_stop"]);self.assertFalse(p["stop"])
        self.assertFalse(p["research_closure_certified"])
    def test_review_removed(self):
        x=guarded_review({"packet":fixture(),"removed":["b","c"]})
        self.assertEqual(x["source_audit"]["targets"]["P"]["conditional_status"],"UNKNOWN")
        self.assertEqual(x["closure"]["status"],"NOT_CERTIFIED")
    def test_preview_commit_receipt_and_tamper(self):
        p=fixture();r=example_receipt(p);s=state.initialize(p,[r])
        q=copy.deepcopy(p);q["facts"][-1]["status"]="admitted";o=op(q)
        v=state.preview(s,o)
        self.assertFalse(v["executed"]);self.assertEqual(len(s["events"]),0)
        self.assertEqual(v["regression"]["targets"]["Q"]["change"],"UNCHANGED_IN_DECLARED_MODEL")
        with self.assertRaises(ValueError):state.commit(s,o,{},s["head"])
        with self.assertRaises(ValueError):state.commit(s,o,approval(v),"stale")
        t=state.commit(s,o,approval(v),s["head"])
        self.assertEqual(state.replay(t,t["head"])["event_count"],1)
        self.assertEqual(t["receipts"],[r])
        qq=copy.deepcopy(q);qq["facts"][0]["source"]["version"]="2";oo=op(qq,"e2")
        vv=state.preview(t,oo);tt=state.commit(t,oo,approval(vv),t["head"])
        self.assertEqual(tt["receipts"],[])
        corrupt=copy.deepcopy(tt);corrupt["events"][0]["operation"]["reason"]="tampered"
        with self.assertRaises(ValueError):state.replay(corrupt)
        with self.assertRaises(ValueError):state.replay(tt,s["head"])
    def test_order_and_loop_detection(self):
        p=fixture();s=state.initialize(p);q=copy.deepcopy(p)
        q["facts"].reverse();q["rules"].reverse();q["targets"].reverse()
        v=state.preview(s,op(q));self.assertTrue(v["same_packet"])
        with self.assertRaises(ValueError):state.commit(s,op(q),approval(v),s["head"])
        q=copy.deepcopy(p);q["facts"][-1]["status"]="admitted";o=op(q);v=state.preview(s,o)
        t=state.commit(s,o,approval(v),s["head"])
        self.assertTrue(state.preview(t,op(p,"e2"))["previous_state_revisited"])
    def test_sqlite_transaction_and_stale_writer(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"state.db";p=fixture();s=ledger.create(path,p)
            q=copy.deepcopy(p);q["facts"][-1]["status"]="admitted";o=op(q);v=state.preview(s,o)
            t=ledger.apply(path,o,approval(v),s["head"])
            self.assertEqual(ledger.read(path),t)
            with self.assertRaises(ValueError):ledger.apply(path,o,approval(v),s["head"])
            self.assertEqual(ledger.read(path),t)
    def test_blind_commitment_and_separate_rubric(self):
        x=evaluation.blind([{"id":"task1","task":"Check P","rubric":"Use original source", "responses":[{"model":"m1","text":"first"},{"model":"m2","text":"second"}]}])
        self.assertNotIn("m1",json.dumps(x["public"]))
        v=[{"rater":"r1","case":"task1","preference":"A","correctness":{"A":"FAIL","B":"PASS"}},{"rater":"r2","case":"task1","preference":"TIE"}]
        out=evaluation.score(x["public"],x["commitment"],x["private"],v)
        a=x["private"]["mapping"][0]["A"];self.assertEqual(out["preferences"][a],1);self.assertEqual(out["rubric"][a]["FAIL"],1)
        self.assertEqual(out["ties"],1)
        with self.assertRaises(ValueError):evaluation.score(x["public"],x["commitment"],x["private"],v+v[:1])
        bad=copy.deepcopy(x["public"]);bad[0]["A"]="changed"
        with self.assertRaises(ValueError):evaluation.score(bad,x["commitment"],x["private"],v)
    def test_minimal_regression(self):
        p=fixture();r=falsify.minimize_regression(p,"P",["b","c","h","j"])
        self.assertEqual(set(r["removed"]),{"b","c"})
        self.assertEqual(analyze(p,r["removed"])["conclusions"]["P"]["status"],"UNKNOWN")
    def test_random_differential(self):
        # Two independently coded forward procedures, random signed cyclic networks.
        rng=random.Random(8261212)
        for i in range(300):
            p=fixture();p["facts"]=[];p["rules"]=[];p["targets"]=["A","B","C","D"]
            lits=["A","B","C","D","!A","!B","!C","!D"]
            scope=p["scope"]
            for j in range(5):
                p["facts"].append({"id":f"f{j}","literal":rng.choice(lits),"scope":scope,"status":rng.choice(["admitted","candidate"]),"source":{"uri":"urn:synthetic","version":"1","locator":f"f{j}"}})
            for j in range(6):
                p["rules"].append({"id":f"r{j}","if":rng.sample(lits,rng.randint(1,3)),"then":rng.choice(lits),"scope":scope,"status":"admitted","source":{"uri":"urn:synthetic","version":"1","locator":f"r{j}"}})
            a=falsify.differential(p);self.assertTrue(a["match"],(i,a))
            p["rules"].reverse();self.assertEqual(falsify.differential(p)["actual"],a["actual"])
    def test_regression_after_retrieval_only(self):
        p=fixture();r=example_receipt(p);s=state.initialize(p)
        v=state.preview(s,op(p,receipts=[r]))
        self.assertFalse(v["same_packet"])
        t=state.commit(s,op(p,receipts=[r]),approval(v),s["head"])
        self.assertEqual(t["receipts"],[r])
if __name__=="__main__":unittest.main()
