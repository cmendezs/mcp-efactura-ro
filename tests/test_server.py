"""Tools as an MCP client sees them."""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys

from fastmcp import Client

from mcp_efactura_ro.server import LOCAL_TOOLS, REMOTE_TOOLS, mcp
from tests.conftest import ROOT, payload


async def test_tools_work_through_a_client(rules: None) -> None:
    async with Client(mcp.mcp) as client:
        tools = {t.name: t for t in await client.list_tools()}
        assert {t.__name__ for t in (*LOCAL_TOOLS, *REMOTE_TOOLS)} == set(tools)

        results = await asyncio.gather(
            *(client.call_tool("ro__build_invoice", {"invoice": payload()}) for _ in range(4))
        )
        assert all(r.structured_content["ready_to_upload"] for r in results)
        xml = results[0].structured_content["xml"]
        parsed = await client.call_tool("ro__parse_invoice", {"xml": xml})
        assert parsed.structured_content["invoice"]["invoice_number"] == "RO-2026-001"

        refused = await client.call_tool(
            "ro__build_invoice", {"invoice": payload(currancy_code="EUR")}, raise_on_error=False
        )
        assert refused.is_error
        assert "currency_code" in refused.content[0].text


async def test_remote_tools_say_that_the_document_goes_to_anaf() -> None:
    async with Client(mcp.mcp) as client:
        tools = {t.name: t for t in await client.list_tools()}
    for tool in REMOTE_TOOLS:
        described = tools[tool.__name__]
        assert "SENT TO ANAF" in described.description
        assert described.annotations.openWorldHint is True


def test_server_process_exits_cleanly(rules: None) -> None:
    """Saxon aborts the process at exit when a worker thread created it."""
    script = (
        "import asyncio\n"
        "from fastmcp import Client\n"
        "from mcp_efactura_ro.server import mcp\n"
        "from tests.conftest import payload\n"
        "async def main():\n"
        "    async with Client(mcp.mcp) as client:\n"
        "        await client.call_tool('ro__build_invoice', {'invoice': payload()})\n"
        "asyncio.run(main())\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        env=os.environ | {"PYTHONPATH": f"{ROOT / 'src'}{os.pathsep}{ROOT}"},
    )
    assert done.returncode == 0, done.stderr[-500:]
