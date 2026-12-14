"""MCP server exposing the QNX build / deploy / run / debug loop to an AI agent."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import core

mcp = FastMCP("qnx-mcp")


@mcp.tool()
def qnx_env_check() -> dict:
    """Check the QNX SDP 8.0 install, qcc, and whether the QNX target answers over SSH."""
    return core.check_env()


@mcp.tool()
def qnx_write_file(path: str, content: str) -> dict:
    """Write a source file (e.g. 'app/main.c') into the sandboxed workspace."""
    try:
        return core.write_file(path, content)
    except ValueError as e:
        return {"ok": False, "error": str(e)}


@mcp.tool()
def qnx_list_workspace() -> dict:
    """List files in the workspace."""
    return core.list_workspace()


@mcp.tool()
def qnx_build(sources: list[str], output: str | None = None,
              arch: str = "x86_64", libs: list[str] | None = None) -> dict:
    """Cross-compile C/C++ sources for QNX 8.0 with qcc. arch: x86_64 (QEMU) or aarch64 (Raspberry Pi 5).
    Returns compiler output; on errors, fix the source and call again."""
    try:
        return core.build(sources, output, arch, libs or [])
    except ValueError as e:
        return {"ok": False, "error": str(e)}


@mcp.tool()
def qnx_deploy(local: str, remote_dir: str = "/tmp") -> dict:
    """Copy a built binary from the workspace to the QNX target and mark it executable."""
    try:
        return core.deploy(local, remote_dir)
    except ValueError as e:
        return {"ok": False, "error": str(e)}


@mcp.tool()
def qnx_run(command: str, timeout: int = 30, sudo: bool = False) -> dict:
    """Run a command on the QNX target (e.g. '/tmp/hello'). Use for short-lived programs;
    start servers with '... &' and inspect them with qnx_diagnostics.
    Set sudo=true for commands that need root, e.g. registering a path under /dev."""
    return core.run_on_target(command, timeout, sudo)


@mcp.tool()
def qnx_diagnostics() -> dict:
    """Snapshot of target state: pidin info, process list, memory."""
    return core.diagnostics()


@mcp.tool()
def qnx_logs(lines: int = 50) -> dict:
    """Last N lines of the QNX system log (sloginfo)."""
    return core.logs(lines)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
