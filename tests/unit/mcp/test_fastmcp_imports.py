"""Guard tests: Crackerjack's MCP servers are built on ``mcp_common.fastmcp``.

``mcp_common.fastmcp.FastMCP`` is the annotated FastMCP surface: it installs
the ``ToolAnnotationsTransform`` that puts ``readOnlyHint``,
``destructiveHint``, ``idempotentHint`` and ``openWorldHint`` on every served
tool (Fleet Memory Retrieval Quality Phase 4, REQ-FLEETMEM-004). A production
module that falls back to ``from fastmcp import FastMCP`` builds a server
without those annotations, so this file pins both construction sites and the
import scan.
"""

from __future__ import annotations

import ast
from pathlib import Path

import mcp_common.fastmcp

PROJECT_ROOT = Path(__file__).resolve().parents[3]
PACKAGE_ROOT = PROJECT_ROOT / "crackerjack"


def _upstream_fastmcp_imports() -> list[str]:
    """Return ``path:line`` for every production import from upstream fastmcp."""
    sites: list[str] = []
    for path in sorted(PACKAGE_ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                modules = [node.module] if node.module else []
            elif isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            else:
                continue
            if any(
                module == "fastmcp" or module.startswith("fastmcp.")
                for module in modules
            ):
                sites.append(f"{path.relative_to(PROJECT_ROOT)}:{node.lineno}")
    return sites


class TestServerConstructionUsesMcpCommon:
    def test_server_core_binds_the_mcp_common_fastmcp_class(self) -> None:
        from crackerjack.mcp import server_core

        assert server_core.MCP_AVAILABLE is True
        assert server_core.FastMCP is mcp_common.fastmcp.FastMCP

    def test_built_app_is_an_mcp_common_fastmcp(self) -> None:
        from crackerjack.mcp.server_core import _build_fastmcp_app

        assert isinstance(_build_fastmcp_app(), mcp_common.fastmcp.FastMCP)

    def test_git_analytics_app_is_an_mcp_common_fastmcp(self) -> None:
        from crackerjack.mahavishnu.mcp.tools import git_analytics

        assert isinstance(git_analytics.mcp, mcp_common.fastmcp.FastMCP)


class TestNoUpstreamFastMcpImports:
    def test_production_package_imports_only_mcp_common(self) -> None:
        assert _upstream_fastmcp_imports() == []
