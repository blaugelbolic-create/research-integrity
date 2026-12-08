# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local read-only MCP interface. No arbitrary file, URL, shell or model execution."""
from mcp.server.fastmcp import FastMCP
from .core import analyze,regression,plan,compare_observations,review
import json
from .registry import registry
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
    return review(bounded(request))
@mcp.tool()
def research_registry() -> dict:
    """Read curated experiment and literature records with review limits."""
    return registry()
def main():
    mcp.run(transport="stdio")
if __name__=="__main__":main()
