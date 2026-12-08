# SPDX-License-Identifier: AGPL-3.0-or-later
import asyncio,json,sys
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
async def main():
    request=json.loads((Path(__file__).resolve().parents[1]/"examples/review.json").read_text())
    server=StdioServerParameters(command=sys.executable,args=["-m","rie.mcp_server"])
    async with stdio_client(server) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            tools=await session.list_tools()
            assert {"analyze_evidence","compare_versions","choose_evidence_query","compare_model_observations","research_review","research_registry","initialize_research_state","preview_research_transition","apply_research_transition","verify_research_history","minimize_status_regression","score_blinded_responses"}<={t.name for t in tools.tools}
            result=await session.call_tool("research_review",arguments={"request":request})
            assert not result.isError,result
            data=getattr(result,"structuredContent",None)
            if not data:
                data=json.loads(next(x.text for x in result.content if getattr(x,"type",None)=="text"))
            if "result" in data:data=data["result"]
            assert data["evidence"]["conclusions"]["P"]["status"]=="BOTH",data
            assert data["query_plan"]["optimal_queries"]==["inspect_N"]
            assert data["closure"]["status"]=="NOT_CERTIFIED"
            assert "source_audit" in data
            def decode(r):
                assert not r.isError,r
                v=getattr(r,"structuredContent",None) or json.loads(next(x.text for x in r.content if getattr(x,"type",None)=="text"))
                return v.get("result",v)
            snap=decode(await session.call_tool("initialize_research_state",arguments={"packet":request["before"]}))
            operation={"id":"e1","kind":"replace_packet","packet":request["packet"],"reason":"actual MCP integration test"}
            preview=decode(await session.call_tool("preview_research_transition",arguments={"snapshot":snap,"operation":operation}))
            assert preview["regression"]["targets"]["Q"]["change"]=="UNCHANGED_IN_DECLARED_MODEL"
            new=decode(await session.call_tool("apply_research_transition",arguments={"snapshot":snap,"operation":operation,"approval":{"decision":"approve","preview_digest":preview["preview_digest"]},"expected_head":snap["head"]}))
            verified=decode(await session.call_tool("verify_research_history",arguments={"snapshot":new}))
            assert verified["event_count"]==1
            print("Actual MCP session initialized; 12 tools discovered; guarded review and state replay succeeded.")
asyncio.run(main())
