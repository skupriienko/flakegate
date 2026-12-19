"""Zero-dependency Stdio JSON-RPC 2.0 MCP Server (protocolVersion 2026-07-28) for flakegate."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from .doctester import run_markdown_doctest
from .license_guard import verify_license_token
from .popper_audit import (
    audit_popper_falsifiers,
    run_sleeper_canaries,
    synthesize_adversarial_vectors,
)
from .rust_core import (
    analyze_flake_outcomes_raw,
    benchmark_backends,
    generate_chaos_schedule_raw,
)

SERVER_NAME = "flakegate-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2026-07-28"
MAX_STDIN_LINE_BYTES = 4_194_304

TOOLS: list[dict[str, Any]] = [
    {
        "name": "flake_chaos_schedule",
        "description": "Generate deterministic SplitMix64 chaos schedule.",
        "inputSchema": {
            "type": "object",
            "required": ["test_ids"],
            "properties": {
                "test_ids": {"type": "array"},
                "rounds": {"type": "integer"},
                "seed": {"type": "integer"},
            },
        },
    },
    {
        "name": "flake_analyze_outcomes",
        "description": "Classify flaky tests with Wilson 95% CI and root-cause heuristics.",
        "inputSchema": {
            "type": "object",
            "required": ["runs"],
            "properties": {"runs": {"type": "array"}},
        },
    },
    {
        "name": "flake_doctest_markdown",
        "description": "Validate or execute fenced python/json blocks in Markdown.",
        "inputSchema": {
            "type": "object",
            "required": ["path"],
            "properties": {"path": {"type": "string"}, "execute_python": {"type": "boolean"}},
        },
    },
    {
        "name": "flake_popper_audit",
        "description": "Audit a Python test file for weak/assertion-free tests.",
        "inputSchema": {
            "type": "object",
            "required": ["path"],
            "properties": {"path": {"type": "string"}},
        },
    },
    {
        "name": "flake_adversarial_vectors",
        "description": "Synthesize adversarial boundary vectors from parameter types.",
        "inputSchema": {
            "type": "object",
            "required": ["param_types"],
            "properties": {"param_types": {"type": "object"}},
        },
    },
    {
        "name": "flake_canary_check",
        "description": "Run built-in cold-recovery Sleeper Agent canary checks.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "flake_verify_license",
        "description": "Verify Community Seed or commercial license token.",
        "inputSchema": {"type": "object", "properties": {"token": {"type": "string"}}},
    },
    {
        "name": "flake_benchmark",
        "description": "Benchmark Python fallback vs Pure Safe Rust worker.",
        "inputSchema": {"type": "object", "properties": {"iterations": {"type": "integer"}}},
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "flake_chaos_schedule":
        return generate_chaos_schedule_raw(
            args["test_ids"],
            rounds=int(args.get("rounds", 5)),
            seed=int(args.get("seed", 42)),
        )
    if name == "flake_analyze_outcomes":
        return analyze_flake_outcomes_raw(args["runs"])
    if name == "flake_doctest_markdown":
        return run_markdown_doctest(
            Path(str(args["path"])), execute_python=bool(args.get("execute_python", False))
        )
    if name == "flake_popper_audit":
        return audit_popper_falsifiers(Path(str(args["path"])))
    if name == "flake_adversarial_vectors":
        return {"vectors": synthesize_adversarial_vectors(dict(args["param_types"]))}
    if name == "flake_canary_check":
        return run_sleeper_canaries(
            [("json_roundtrip", lambda: json.loads('{"ok":true}')["ok"] is True)]
        )
    if name == "flake_verify_license":
        return verify_license_token(args.get("token"))
    if name == "flake_benchmark":
        return benchmark_backends(int(args.get("iterations", 200)))
    raise KeyError(f"Unknown tool {name!r}")


def handle_rpc_request(req: dict[str, Any]) -> dict[str, Any] | None:
    req_id = req.get("id")
    method = req.get("method")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params") or {}
        try:
            payload = _call_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload)}],
                    "isError": False,
                },
            }
        except (KeyError, TypeError, ValueError, OSError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def run_stdio_server(stdin: TextIO | None = None, stdout: TextIO | None = None) -> None:
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for line in in_stream:
        if len(line.encode("utf-8")) > MAX_STDIN_LINE_BYTES:
            resp: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Request line exceeds 4 MiB guard"},
            }
        else:
            raw = line.strip()
            if not raw:
                continue
            try:
                req = json.loads(raw)
                resp = handle_rpc_request(req)
            except json.JSONDecodeError as exc:
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": str(exc)},
                }
        if resp is not None:
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()


def main() -> None:
    run_stdio_server()


if __name__ == "__main__":
    main()
