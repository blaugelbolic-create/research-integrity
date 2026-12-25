# SPDX-License-Identifier: AGPL-3.0-or-later
import contextlib, copy, json, os, subprocess, sys, threading, unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from rie.local_model import capture, sha, validate

BASE={"schema":1,"consent":"explicit-local-capture","backend":"oxinfer","port":1,"model":"rie-model",
      "provenance":{"engine_version":"fixture","engine_sha256":"a"*64,"model_sha256":"b"*64,"cache_condition":"mock","template_id":"mock"},
      "settings":{"max_tokens":24,"temperature":0,"seed":1,"stream":True,"top_logprobs":3},
      "cases":[{"id":"a","pair":"p","relation":"evidence_change","condition":"original","expected":"SUPPORTED","messages":[{"role":"user","content":"A"}]},
               {"id":"b","pair":"p","relation":"evidence_change","condition":"changed","expected":"REFUTED","messages":[{"role":"user","content":"B"}]}]}

class Server(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        q=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append((self.path,q))
        mode=self.server.mode
        if mode=="redirect":
            self.send_response(307);self.send_header("Location","http://127.0.0.1:1/private");self.end_headers();return
        word="SUPPORTED" if q["messages"][-1]["content"]=="A" else "REFUTED"
        label="" if mode=="empty_length" else (word if mode!="free" else "A longer answer.")
        model="wrong" if mode=="alias" else q["model"]
        lp={"content":[{"token":label,"logprob":-0.1,"bytes":list(label.encode()),"top_logprobs":[]}]}
        finish="length" if mode in ("length","empty_length") else "stop"
        self.send_response(200)
        if q["stream"]:
            self.send_header("Content-Type","text/event-stream");self.end_headers()
            for chunk in [{"model":model,"choices":[{"index":0,"delta":{"role":"assistant"},"finish_reason":None}]},
                          {"model":model,"choices":[{"index":0,"delta":{"content":label},"logprobs":lp,"finish_reason":None}]},
                          {"model":model,"choices":[{"index":0,"delta":{},"finish_reason":finish}]},
                          {"model":model,"choices":[],"usage":{"completion_tokens":1}}]:
                self.wfile.write(("data: "+json.dumps(chunk)+"\n\n").encode())
            if mode!="eof": self.wfile.write(b"data: [DONE]\n\n")
        else:
            self.send_header("Content-Type","application/json");self.end_headers()
            self.wfile.write(json.dumps({"model":model,"choices":[{"index":0,"message":{"content":label},"logprobs":lp,"finish_reason":finish}]}).encode())

class TestLocal(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Server);self.server.mode="ok";self.server.requests=[]
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.spec=copy.deepcopy(BASE);self.spec["port"]=self.server.server_port
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
    def test_stream_and_cli(self):
        env={**os.environ,"PYTHONPATH":str(Path(__file__).resolve().parents[1]/"src")}
        p=subprocess.run([sys.executable,"-m","rie.cli","capture-local","-","--events"],input=json.dumps(self.spec),text=True,capture_output=True,env=env,check=True)
        a=json.loads(p.stdout)
        self.assertEqual(len(p.stderr.strip().splitlines()),2)
        self.assertEqual(a["paired_review"]["individual_correct"],2)
        for r in a["responses"]:
            x=dict(r);h=x.pop("receipt_sha256");self.assertEqual(sha(x),h)
            self.assertEqual(r["token_evidence"],"REPORTED")
        self.assertEqual(len(self.server.requests),2)
        self.assertTrue(all(path=="/v1/chat/completions" for path,q in self.server.requests))
    def test_nonstream(self):
        self.spec["settings"]["stream"]=False
        self.assertEqual(capture(self.spec)["completed"],2)
    def test_eof(self):
        self.server.mode="eof";a=capture(self.spec)
        self.assertEqual(a["completed"],0);self.assertEqual(a["unscored_pairs"],["p"])
        self.assertTrue(a["responses"][0]["text"])
    def test_length(self):
        self.server.mode="length";a=capture(self.spec)
        self.assertEqual(a["responses"][0]["status"],"TRUNCATED");self.assertIsNone(a["paired_review"])
    def test_empty_truncation(self):
        self.server.mode="empty_length";a=capture(self.spec)
        self.assertEqual(a["responses"][0]["status"],"TRUNCATED");self.assertIsNone(a["paired_review"])
    def test_thinking_options(self):
        self.spec["settings"]["thinking"]=False;capture(self.spec)
        self.assertTrue(all(q["reasoning_effort"]=="none" and q["chat_template_kwargs"]=={"enable_thinking":False} for _,q in self.server.requests))
    def test_alias(self):
        self.server.mode="alias";self.assertEqual(capture(self.spec)["completed"],0)
    def test_redirect(self):
        self.server.mode="redirect";self.assertEqual(capture(self.spec)["completed"],0);self.assertEqual(len(self.server.requests),2)
    def test_free_text(self):
        self.server.mode="free";a=capture(self.spec)
        self.assertEqual(a["completed"],2);self.assertEqual(a["unscored_pairs"],["p"])
    def test_preflight_invalid(self):
        for k,v in [("consent","none"),("port","https://example.com"),("model","remote/model")]:
            x=copy.deepcopy(self.spec);x[k]=v
            with self.assertRaises(ValueError): capture(x)
        x=copy.deepcopy(self.spec);x["cases"][1]["id"]="a"
        with self.assertRaises(ValueError): capture(x)
        self.assertEqual(self.server.requests,[])
    def test_incomplete_pairs_refused_before_network(self):
        self.spec["cases"].pop()
        with self.assertRaises(ValueError): capture(self.spec)
        self.assertEqual(self.server.requests,[])
if __name__=="__main__":unittest.main()
