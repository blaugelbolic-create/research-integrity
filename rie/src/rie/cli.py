# SPDX-License-Identifier: AGPL-3.0-or-later
import argparse,json,sys,pathlib
from .core import analyze,regression,plan,compare_observations,review
from . import adapters
from .registry import registry
from .integrity import guarded_review
from . import state, evaluation, falsify, ledger, samplers, local_model, relation_certificate, field_integrity

def load(p):
    if p=="-":s=sys.stdin.read(4000001)
    else:
        f=pathlib.Path(p)
        if f.stat().st_size>4000000:raise ValueError("input too large")
        s=f.read_text(encoding="utf-8")
    if len(s)>4000000:raise ValueError("input too large")
    return json.loads(s)

def main():
    p=argparse.ArgumentParser(description="Research Integrity Engine: external research checks")
    p.add_argument("--version",action="version",version="0.2.0")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("analyze","plan","compare","review","guarded-review","state-init","state-replay","state-preview","state-commit","blind","blind-score","falsify","beliefs-replay","relation-certificate","relation-preservation","field-review","guarded-certificate","next-source-review"):
        q=sub.add_parser(name);q.add_argument("input")
        if name=="analyze":q.add_argument("--remove",action="append",default=[])
    q=sub.add_parser("capture-local");q.add_argument("input");q.add_argument("--events",action="store_true")
    sub.add_parser("registry")
    q=sub.add_parser("ledger-create");q.add_argument("database");q.add_argument("input")
    q=sub.add_parser("ledger-read");q.add_argument("database")
    q=sub.add_parser("ledger-apply");q.add_argument("database");q.add_argument("input")
    q=sub.add_parser("samplers");q.add_argument("source");q.add_argument("model");q.add_argument("revision");q.add_argument("input")
    q=sub.add_parser("regression");q.add_argument("before");q.add_argument("after")
    q=sub.add_parser("receipt");q.add_argument("input");q.add_argument("sha256")
    q=sub.add_parser("lophius");q.add_argument("input");q.add_argument("model");q.add_argument("revision");q.add_argument("--max-tokens",type=int,default=32)
    q=sub.add_parser("heretic-replay");q.add_argument("input");q.add_argument("model")
    a=p.parse_args()
    try:
        if a.command=="capture-local":
            def delta(event):
                print(json.dumps(event,ensure_ascii=False),file=sys.stderr,flush=True)
            out=local_model.capture(load(a.input),delta if a.events else None)
        elif a.command=="field-review":out=field_integrity.check_source_fields(**load(a.input))
        elif a.command=="guarded-certificate":out=field_integrity.guarded_certificate(**load(a.input))
        elif a.command=="next-source-review":out=field_integrity.next_source_review(**load(a.input))
        elif a.command=="relation-certificate":out=relation_certificate.evaluate(**load(a.input))
        elif a.command=="relation-preservation":out=relation_certificate.compare_revisions(**load(a.input))
        elif a.command=="analyze":out=analyze(load(a.input),a.remove)
        elif a.command=="plan":out=plan(load(a.input))
        elif a.command=="compare":out=compare_observations(load(a.input))
        elif a.command=="review":out=guarded_review(load(a.input))
        elif a.command=="guarded-review":out=guarded_review(load(a.input))
        elif a.command=="state-init":out=state.initialize(load(a.input))
        elif a.command=="state-replay":out=state.replay(load(a.input))
        elif a.command=="state-preview":out=state.preview(**load(a.input))
        elif a.command=="state-commit":out=state.commit(**load(a.input))
        elif a.command=="blind":out=evaluation.blind(load(a.input))
        elif a.command=="blind-score":out=evaluation.score(**load(a.input))
        elif a.command=="falsify":out=falsify.minimize_regression(**load(a.input))
        elif a.command=="registry":out=registry()
        elif a.command=="ledger-create":out=ledger.create(a.database,**load(a.input))
        elif a.command=="ledger-read":out=ledger.read(a.database)
        elif a.command=="ledger-apply":out=ledger.apply(a.database,**load(a.input))
        elif a.command=="samplers":out=samplers.controlled_run(a.source,a.model,a.revision,load(a.input))
        elif a.command=="regression":out=regression(load(a.before),load(a.after))
        elif a.command=="receipt":out=adapters.receipt(a.input,a.sha256)
        elif a.command=="lophius":out=adapters.lophius_run(a.model,a.revision,load(a.input),a.max_tokens)
        elif a.command=="heretic-replay":out=adapters.heretic_replay(a.model,load(a.input))
        elif a.command=="beliefs-replay":
            # Upstream emits human-readable messages; keep JSON output clean.
            import contextlib
            with contextlib.redirect_stdout(sys.stderr):out=adapters.beliefs_replay(load(a.input))
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
        return 0
    except (ValueError,TypeError,KeyError,OSError,ImportError,RuntimeError) as e:
        print(f"RIE: {type(e).__name__}: {e}",file=sys.stderr)
        return 2
if __name__=="__main__":raise SystemExit(main())
