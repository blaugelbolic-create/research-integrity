# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local read-only MCP interface. No arbitrary file, URL, shell or model execution."""
from mcp.server.fastmcp import FastMCP
from .core import analyze,regression,plan,compare_observations,review
import json
from .registry import registry
from .integrity import guarded_review
from . import state, evaluation, falsify
mcp=FastMCP("Research Integrity Engine")
def bounded(x):
    if len(json.dumps(x,ensure_ascii=False,allow_nan=False))>4000000:raise ValueError("input too large")
    return x
@mcp.tool()
def analyze_evidence(packet: dict, removed: list[str] | None = None) -> dict:
    """Compute signed support, contradictions, minimal alternative proofs and cuts.
    Inputs are explicit user/agent-admitted assumptions; output is conditional, not truth."""
    return analyze(bounded(packet),bounded(removed))
@mcp.tool()
def compare_versions(before: dict, after: dict) -> dict:
    """Check declared targets, alternative derivations and provenance across versions."""
    return regression(bounded(before),bounded(after))
@mcp.tool()
def choose_evidence_query(spec: dict) -> dict:
    """Find exact minimax next queries over an explicitly enumerated countermodel set."""
    return plan(bounded(spec))
@mcp.tool()
def compare_model_observations(rows: list[dict]) -> dict:
    """Score paired recorded outcomes; distinguish invariant errors from correct invariance."""
    return compare_observations(bounded(rows))
@mcp.tool()
def research_review(request: dict) -> dict:
    """Unified conditional evidence, regression, countermodel and observation review."""
    return guarded_review(bounded(request))
@mcp.tool()
def research_registry() -> dict:
    """Read curated experiment and literature records with review limits."""
    return registry()
@mcp.tool()
def initialize_research_state(packet: dict) -> dict:
    """Return a versioned state value; caller persists it locally."""
    return state.initialize(bounded(packet))
@mcp.tool()
def preview_research_transition(snapshot: dict, operation: dict) -> dict:
    """Preview a typed replacement and all target regressions without mutation."""
    return state.preview(bounded(snapshot),bounded(operation))
@mcp.tool()
def apply_research_transition(snapshot: dict, operation: dict, approval: dict, expected_head: str) -> dict:
    """Return a new state value after matching approval; no external action or persistence."""
    return state.commit(bounded(snapshot),bounded(operation),bounded(approval),expected_head)
@mcp.tool()
def verify_research_history(snapshot: dict) -> dict:
    """Replay the supplied history; integrity depends on a trusted head."""
    return state.replay(bounded(snapshot))
@mcp.tool()
def minimize_status_regression(packet: dict, target: str, removed: list[str]) -> dict:
    """Reduce a formal status-changing intervention, recomputing each trial."""
    return falsify.minimize_regression(bounded(packet),target,bounded(removed))
@mcp.tool()
def score_blinded_responses(public: list[dict], commitment: str, private: dict, votes: list[dict]) -> dict:
    """Unblind recorded ratings after collection. Do not send private key to raters."""
    return evaluation.score(bounded(public),commitment,bounded(private),bounded(votes))
def main():
    mcp.run(transport="stdio")
if __name__=="__main__":main()
