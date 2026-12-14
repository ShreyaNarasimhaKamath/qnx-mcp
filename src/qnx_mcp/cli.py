"""Tiny CLI over the same core, handy for testing without an MCP client."""
import argparse
import json

from . import core


def main() -> None:
    ap = argparse.ArgumentParser(prog="qnx-mcp-cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    b = sub.add_parser("build"); b.add_argument("sources", nargs="+"); b.add_argument("-o"); b.add_argument("--arch", default="x86_64")
    d = sub.add_parser("deploy"); d.add_argument("local"); d.add_argument("--remote-dir", default="/tmp")
    r = sub.add_parser("run"); r.add_argument("command"); r.add_argument("--sudo", action="store_true")
    sub.add_parser("diag")
    lg = sub.add_parser("logs"); lg.add_argument("-n", type=int, default=50)
    a = ap.parse_args()
    out = {
        "check": lambda: core.check_env(),
        "build": lambda: core.build(a.sources, a.o, a.arch),
        "deploy": lambda: core.deploy(a.local, a.remote_dir),
        "run": lambda: core.run_on_target(a.command, sudo=a.sudo),
        "diag": lambda: core.diagnostics(),
        "logs": lambda: core.logs(a.n),
    }[a.cmd]()
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
