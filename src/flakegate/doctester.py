"""Sandboxed Markdown fenced code-block doctester (python & json)."""

from __future__ import annotations

import ast
import json
import re
import subprocess  # nosec B404
import sys
import tempfile
from pathlib import Path
from typing import Any

_FENCE_RE = re.compile(r"^```([a-zA-Z0-9_-]*)\s*$")


def extract_fenced_blocks(markdown_text: str) -> list[dict[str, Any]]:
    """Extract fenced code blocks with exact 1-based start line numbers."""
    blocks: list[dict[str, Any]] = []
    in_block = False
    lang = ""
    start_line = 0
    buf: list[str] = []

    for lineno, line in enumerate(markdown_text.splitlines(), start=1):
        m = _FENCE_RE.match(line.strip())
        if not in_block and m:
            in_block = True
            lang = m.group(1).lower()
            start_line = lineno
            buf = []
        elif in_block and line.strip() == "```":
            blocks.append({"lang": lang, "start_line": start_line, "code": "\n".join(buf)})
            in_block = False
        elif in_block:
            buf.append(line)
    return blocks


def run_markdown_doctest(path: Path, *, execute_python: bool = False) -> dict[str, Any]:
    """Validate syntax/JSON and optionally execute python blocks in an isolated temp dir."""
    text = path.read_text(encoding="utf-8")
    blocks = extract_fenced_blocks(text)
    results: list[dict[str, Any]] = []
    failures = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, blk in enumerate(blocks, start=1):
            lang = blk["lang"]
            code = blk["code"]
            if lang == "json":
                try:
                    json.loads(code)
                    results.append(
                        {"block": idx, "lang": lang, "line": blk["start_line"], "ok": True}
                    )
                except json.JSONDecodeError as exc:
                    failures += 1
                    results.append(
                        {
                            "block": idx,
                            "lang": lang,
                            "line": blk["start_line"],
                            "ok": False,
                            "error": str(exc),
                        }
                    )
            elif lang in {"python", "py"}:
                try:
                    ast.parse(code)
                except SyntaxError as exc:
                    failures += 1
                    results.append(
                        {
                            "block": idx,
                            "lang": lang,
                            "line": blk["start_line"],
                            "ok": False,
                            "error": str(exc),
                        }
                    )
                    continue
                if execute_python:
                    script = Path(tmpdir) / f"block_{idx}.py"
                    script.write_text(code, encoding="utf-8")
                    proc = subprocess.run(  # nosec B603
                        [sys.executable, str(script)],
                        cwd=tmpdir,
                        capture_output=True,
                        text=True,
                        timeout=30,
                        check=False,
                    )
                    ok = proc.returncode == 0
                    if not ok:
                        failures += 1
                    results.append(
                        {
                            "block": idx,
                            "lang": lang,
                            "line": blk["start_line"],
                            "ok": ok,
                            "error": proc.stderr.strip() if not ok else "",
                        }
                    )
                else:
                    results.append(
                        {"block": idx, "lang": lang, "line": blk["start_line"], "ok": True}
                    )

    return {
        "file": str(path),
        "total_blocks": len(blocks),
        "checked_blocks": len(results),
        "failures": failures,
        "ok": failures == 0,
        "results": results,
    }
