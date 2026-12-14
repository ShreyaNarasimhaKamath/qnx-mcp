# qnx-mcp

An [MCP](https://modelcontextprotocol.io) server that lets an AI agent drive the whole
**QNX SDP 8.0** development loop: write code, cross-compile with `qcc`, deploy to a QNX
target, run it, and read back `pidin` / `sloginfo` output to fix what broke.

Built for the QNX Global Hackathon, category **Developer Tooling & Host Tools**.

> Verified on: QNX SDP 8.0 on a Windows 11 host, target QNX 8.0.0 x86_64 in QEMU (via WSL2).
> The `aarch64` (Raspberry Pi 5) build option exists but has not been tested on hardware.

## Tools exposed to the agent

| Tool | What it does |
|---|---|
| `qnx_env_check` | Finds the SDP, `qcc`, and checks that the QNX target answers over SSH |
| `qnx_write_file` / `qnx_list_workspace` | Write sources into a sandboxed workspace |
| `qnx_build` | `qcc -V<variant>` cross-compile for x86_64 (QEMU) or aarch64 (Raspberry Pi 5) |
| `qnx_deploy` | `scp` a binary to the target and make it executable |
| `qnx_run` | Run a command on the target over SSH (`sudo=true` for root, e.g. registering a path under `/dev`) |
| `qnx_diagnostics` | `pidin info`, process list and memory (tries `sudo` so root-owned processes are visible) |
| `qnx_logs` | Tail of `sloginfo` |

## Tested environment

- QNX SDP **8.0** (QNX Software Center 2.0.4), Windows 11 x64 host
- Target: QNX 8.0 Quick Start Target Image for **QEMU** (x86_64)
- Toolchain: `qcc` from the SDP host tools (`-Vgcc_ntox86_64`)
- Python 3.10+, `mcp` Python SDK **1.x** (`mcp>=1.2,<2`; the 2.x SDK renamed `FastMCP`)

## Setup

1. Install QNX SDP 8.0 and the QEMU Quick Start Target Image (free non-commercial license:
   https://www.qnx.com/getqnx). Avoid spaces in install and workspace paths.
2. Boot the QEMU image and make sure you can `ssh` into it (TODO: document port/user).
3. Install this package:
   ```
   pip install -e .
   ```
4. Configure via environment variables:
   ```
   QNX_SDP_ROOT=C:/qnx800
   QNX_TARGET_HOST=127.0.0.1
   QNX_TARGET_PORT=2222
   QNX_TARGET_USER=<user on the QNX target>
   QNX_SSH_KEY=<optional path to private key>
   QNX_MCP_WORKSPACE=<folder the agent may write to>
   ```
5. Check everything: `qnx-mcp-cli check`
6. Register the server with your MCP client, e.g. Claude Desktop / Claude Code:
   ```json
   { "mcpServers": { "qnx": { "command": "qnx-mcp" } } }
   ```

## Try it without an agent

```
qnx-mcp-cli build examples/hello/hello.c      # copy examples into the workspace first
qnx-mcp-cli deploy bin/hello-x86_64
qnx-mcp-cli run /tmp/hello-x86_64
```

## Examples

- `examples/hello` – minimal program
- `examples/ipc_demo` – QNX message passing (`name_attach`, `MsgReceive`/`MsgReply`, `name_open`, `MsgSend`)
- `examples/resmgr_counter` – a resource manager exposing `/dev/counter`, written, built, deployed and
  tested on QNX 8.0 by an AI agent through these tools

## QNX evidence in this repo

- Cross-compilation with the SDP toolchain: `qnx_build` / `core.build` invoke `qcc -Vgcc_ntox86_64`.
- QNX-only APIs in `examples/`: `name_attach`, `MsgReceive`, `MsgReply`, `MsgSend`, `resmgr_attach`,
  `iofunc_*`, `dispatch_*`.
- Target operations use QNX utilities: `pidin`, `sloginfo`, `slay`.
- Docs: `docs/CODELAB.md` walks through the whole setup on a Windows host.

## Safety model

- File access is limited to the workspace directory; paths that escape it are refused.
- Library names and remote paths are validated before being passed to a command.
- `qnx_run` executes arbitrary commands **on the QNX target**, which is intended to be a
  throwaway VM or dev board. Do not point it at a machine you care about.

## Tests

```
PYTHONPATH=src python -m unittest discover -s tests
```
(The unit tests need neither QNX nor an MCP client.)

## License

MIT, see `LICENSE`.
