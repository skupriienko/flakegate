"""Integration tests for flakegate CLI, MCP server, and 0-Cyrillic purity."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

from flakegate.cli import main as cli_main
from flakegate.mcp_server import PROTOCOL_VERSION, TOOLS, run_stdio_server


def test_cli_and_mcp_roundtrip(tmp_path: Path) -> None:
    assert cli_main(["chaos-plan", "t1", "t2", "--rounds", "2"]) == 0
    assert cli_main(["blackbox-demo"]) == 0
    assert cli_main(["verify-license"]) == 0
    assert cli_main(["benchmark", "--iterations", "10"]) == 0

    md = tmp_path / "sample.md"
    md.write_text("```python\nassert 2 + 2 == 4\n```\n", encoding="utf-8")
    assert cli_main(["doc-test", str(md), "--execute"]) == 0

    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "flake_canary_check", "arguments": {}},
        },
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in reqs) + "\n")
    stdout = io.StringIO()
    run_stdio_server(stdin, stdout)
    resps = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
    assert len(resps) == 3
    assert resps[0]["result"]["protocolVersion"] == PROTOCOL_VERSION
    assert len(resps[1]["result"]["tools"]) == len(TOOLS) == 8
    assert resps[2]["result"]["isError"] is False


def test_zero_cyrillic_in_repo() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    cyrillic = re.compile(r"[\u0400-\u04FF]")
    for p in repo_root.rglob("*"):
        if not p.is_file() or ".git" in p.parts or "target" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix in {".py", ".rs", ".md", ".toml"}:
            assert not cyrillic.search(p.read_text(encoding="utf-8")), f"Cyrillic found in {p}"
