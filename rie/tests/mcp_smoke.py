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
            assert {"analyze_evidence","compare_versions","choose_evidence_query","compare_model_observations","research_review","research_registry"}<={t.name for t in tools.tools}
            result=await session.call_tool("research_review",arguments={"request":request})
            assert not result.isError,result
            data=getattr(result,"structuredContent",None)
            if not data:
                data=json.loads(next(x.text for x in result.content if getattr(x,"type",None)=="text"))
            if "result" in data:data=data["result"]
            assert data["evidence"]["conclusions"]["P"]["status"]=="BOTH",data
            assert data["query_plan"]["optimal_queries"]==["inspect_N"]
            print("Actual MCP session initialized; 6 tools discovered; unified review returned expected structured results.")
asyncio.run(main())
