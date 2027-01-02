# SPDX-License-Identifier: AGPL-3.0-or-later
import copy
import unittest
from rie.core import digest
from rie.research_receipt import join, text_hash

def fixture():
    scope="synthetic:receipt-control"
    ref=dict(uri="urn:rie:synthetic:reference",version="1",locator="fixture")
    ann=dict(uri="urn:rie:synthetic:annotation",version="1",locator="fixture")
    packet=dict(schema=1,scope=scope,origins=[dict(id="o")],
                facts=[dict(id="f",literal="P",scope=scope,status="admitted",origin="o",source=ref)],
                rules=[],targets=["P"])
    rows=[dict(prompt="Question (date "+d+")",text=t,at_cap=False,entropy=[1.0],top_logits=[[0.2]],first_hidden_norm=1.0)
          for d,t in [("A","YES"),("B","NO")]]
    notes=[]
    for i,r in enumerate(rows):
        notes.append(dict(capture_index=i,prompt_sha256=text_hash(r["prompt"]),
                          response_sha256=text_hash(r["text"]),row_digest=digest(r),
                          reference=ref,annotation_source=ann,
                          observation=dict(id="o"+str(i),pair="p",relation="invariance",
                                           condition=str(i),expected="YES",actual=r["text"])))
    return dict(mode="SYNTHETIC_FIXTURE",capture=dict(tool="lophius",version="synthetic",model="synthetic/test",revision="0"*40,rows=rows),
                annotations=notes,review=dict(packet=packet))

class ReceiptTests(unittest.TestCase):
    def test_exact_join_and_unverified_status(self):
        d=join(fixture())
        self.assertEqual(d["review"]["behavior"]["individual_correct"],1)
        self.assertEqual(d["review"]["behavior"]["pairs"]["invariance_same_actual"],0)
        self.assertEqual(d["review"]["evidence"]["conclusions"]["P"]["status"],"SUPPORTED")
        self.assertEqual(d["review"]["closure"]["status"],"NOT_CERTIFIED")
        self.assertEqual(d["capture"]["authenticity"],"NOT_VERIFIED")
        self.assertEqual(d["scorer_status"]["heretic"],"NOT_RUN")
        self.assertEqual(d["model_improvement"],"NOT_MEASURED")
    def test_all_rows_required(self):
        b=fixture(); b["annotations"].pop()
        with self.assertRaises(ValueError): join(b)
    def test_duplicate_row(self):
        b=fixture(); b["annotations"][1]=copy.deepcopy(b["annotations"][0])
        with self.assertRaises(ValueError): join(b)
    def test_modified_prompt_rejected(self):
        b=fixture(); b["capture"]["rows"][0]["prompt"]+="tamper"
        with self.assertRaises(ValueError): join(b)
    def test_modified_response_rejected(self):
        b=fixture(); b["capture"]["rows"][0]["text"]="NO"
        with self.assertRaises(ValueError): join(b)
    def test_modified_logits_rejected(self):
        b=fixture(); b["capture"]["rows"][0]["top_logits"]=[[2.0]]
        with self.assertRaises(ValueError): join(b)
    def test_missing_annotation_source(self):
        b=fixture(); del b["annotations"][0]["annotation_source"]
        with self.assertRaises(ValueError): join(b)
    def test_reorder_same_observation_digest(self):
        b=fixture(); a=join(b); b["annotations"].reverse()
        self.assertEqual(a["observations_digest"],join(b)["observations_digest"])
    def test_conflicting_input_rejected(self):
        b=fixture(); b["review"]["observations"]=[]
        with self.assertRaises(ValueError): join(b)
    def test_invalid_revision_rejected(self):
        b=fixture(); b["capture"]["revision"]="main"
        with self.assertRaises(ValueError): join(b)

if __name__=="__main__":
    unittest.main()
