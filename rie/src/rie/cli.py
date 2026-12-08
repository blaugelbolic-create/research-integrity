# SPDX-License-Identifier: AGPL-3.0-or-later
import argparse,json,sys,pathlib
from .core import analyze,regression,plan,compare_observations,review
from . import adapters
from .registry import registry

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
    p.add_argument("--version",action="version",version="0.1.0")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("analyze","plan","compare","review","beliefs-replay"):
        q=sub.add_parser(name);q.add_argument("input")
        if name=="analyze":q.add_argument("--remove",action="append",default=[])
    sub.add_parser("registry")
    q=sub.add_parser("regression");q.add_argument("before");q.add_argument("after")
    q=sub.add_parser("receipt");q.add_argument("input");q.add_argument("sha256")
    q=sub.add_parser("lophius");q.add_argument("input");q.add_argument("model");q.add_argument("revision");q.add_argument("--max-tokens",type=int,default=32)
    q=sub.add_parser("heretic-replay");q.add_argument("input");q.add_argument("model")
    a=p.parse_args()
    try:
        if a.command=="analyze":out=analyze(load(a.input),a.remove)
        elif a.command=="plan":out=plan(load(a.input))
        elif a.command=="compare":out=compare_observations(load(a.input))
        elif a.command=="review":out=review(load(a.input))
        elif a.command=="registry":out=registry()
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
