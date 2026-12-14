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

Full walkthrough with every gotcha: [`docs/CODELAB.md`](docs/CODELAB.md). Short version:

1. Install QNX SDP 8.0 and the QEMU Quick Start Target Image (free non-commercial license:
   https://www.qnx.com/getqnx). Avoid spaces in install and workspace paths.
2. Boot the QEMU image (from WSL2 Ubuntu on Windows: `mkqnximage --run`), find its IP with
   `mkqnximage --getip`, set a password for `qnxuser` from the serial console (`passwd qnxuser`),
   then install your SSH key: `ssh-copy-id qnxuser@<ip>`.
3. Install this package (the `mcp` SDK must be 1.x):
   ```
   pip install -e . "mcp<2"
   ```
4. Configure via environment variables:
   ```
   QNX_SDP_ROOT=C:/qnx800                 # SDP install folder
   QNX_TARGET_HOST=<ip of the QNX VM>     # default 127.0.0.1
   QNX_TARGET_PORT=22                     # default 22
   QNX_TARGET_USER=qnxuser                # default qnxuser
   QNX_SSH_KEY=<optional private key>     # default: your normal ssh keys
   QNX_SSH_VIA_WSL=1                      # run ssh/scp through WSL (VM reachable only from WSL)
   QNX_MCP_WORKSPACE=<folder the agent may write to>   # default ./workspace
   ```
5. Check everything: `qnx-mcp-cli check`
6. Use it from an MCP client. In Claude Code the repo's `.mcp.json` registers the server
   automatically; elsewhere add:
   ```json
   { "mcpServers": { "qnx": { "command": "python", "args": ["-m", "qnx_mcp.server"] } } }
   ```

## Try it without an agent

```
copy examples\hello\hello.c workspace\hello.c   # (Windows) or cp on Linux
qnx-mcp-cli build hello.c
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
