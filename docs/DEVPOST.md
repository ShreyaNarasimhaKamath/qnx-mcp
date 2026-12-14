# Devpost submission draft

**Project name:** qnx-mcp
**Category:** Developer Tooling & Host Tools
**Also entering:** Best Codelab / Tutorial (docs/CODELAB.md)
**Tagline:** Let an AI agent build, deploy, run and debug code on QNX 8.0.

## Inspiration
Getting started with embedded work means a long loop: cross-compile, copy to the target, run,
read logs, repeat. AI coding agents are good at that loop on a desktop, but have no way to reach a
QNX target. qnx-mcp connects them.

## What it does
qnx-mcp is a Model Context Protocol server running on the developer's host. It exposes tools to an
AI agent: write sources into a sandboxed workspace, cross-compile with the SDP's `qcc`, deploy to a
QNX 8.0 target over SSH, run programs (optionally as root), and inspect the target with `pidin` and
`sloginfo`. In the demo, an agent writes a QNX resource manager that serves `/dev/counter`,
hits a permission error on the target, diagnoses it, retries with the right privileges, and verifies
the device by reading it.

## How we built it
- Python (stdlib-only core + the `mcp` SDK 1.x for the server), unit-tested without needing QNX.
- Host: Windows 11 with QNX SDP 8.0 (QNX Software Center 2.0.4); `qcc -Vgcc_ntox86_64`.
- Target: QNX 8.0 Quick Start Target Image for QEMU (x86_64), running in WSL2.
- SSH/SCP are routed through `wsl.exe` because the VM's network is only reachable from WSL.
- Safety: workspace-confined paths, validated library and remote path arguments, throwaway target.

## QNX usage (for reviewers)
- `src/qnx_mcp/core.py`: `qcc` cross-builds, `pidin`/`sloginfo`/`slay` on the target.
- `examples/ipc_demo`: `name_attach`, `MsgReceive`, `MsgReply`, `name_open`, `MsgSend`.
- `examples/resmgr_counter`: `resmgr_attach`, `iofunc_*`, `dispatch_*` resource manager.
- Demo video shows all of this running on QNX 8.0.0 x86_64.

## Challenges
Setup on a Windows host had several traps (spaces in the user-profile path breaking QSC, booting the
Quick Start image, SSH access, a breaking change in the MCP SDK). Each one is documented with its
fix in the codelab.

## Accomplishments
A real agent-driven build/deploy/debug loop on QNX 8.0, with the agent resolving a genuine QNX
permission error on its own.

## What's next
Raspberry Pi 5 / aarch64 target testing, richer trace tooling, and CI use.

## Built with
QNX SDP 8.0, qcc, QEMU, WSL2, Python, Model Context Protocol, Claude Code

## Links to fill in before submitting
- GitHub repo (public): https://github.com/ShreyaNarasimhaKamath/qnx-mcp
- YouTube demo video (< 3 min, public): <URL>
- Codelab: https://github.com/ShreyaNarasimhaKamath/qnx-mcp/blob/main/docs/CODELAB.md
