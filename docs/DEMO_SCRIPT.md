# Demo video script (target: 2:30, hard limit 3:00, no music, shot on the real target)

Record the screen at 1080p. Show the QEMU window with the QNX welcome screen (IP visible) at the start.
Voice-over in plain language; no background music (the rules forbid unlicensed music).

| Time | On screen | Say |
|---|---|---|
| 0:00 | QNX welcome screen in QEMU ("Quick Start QNX 8.0 Target is now running") | "This is QNX 8.0 running in QEMU. Today an AI agent will write, build and debug code on it." |
| 0:15 | Terminal: `qnx-mcp-cli check` or the agent running `qnx_env_check` | "qnx-mcp is an MCP server. It gives an AI agent the QNX loop: build with qcc, deploy, run, inspect." |
| 0:30 | Claude Code session: paste the resource-manager prompt | "I ask for a resource manager that exposes /dev/counter." |
| 0:45 | Agent writing `counter.c`, calling `qnx_write_file`, `qnx_build` | "It writes QNX code and cross-compiles with qcc on Windows." |
| 1:15 | Agent deploys, starts it, gets `Operation not permitted` | "On the target, registering a path under /dev fails with a permission error." |
| 1:30 | Agent diagnoses (privilege, not code) and retries with `sudo` | "The agent works out it needs root, and retries." |
| 1:45 | `cat /dev/counter` prints 1, then 2 | "A real QNX resource manager, serving reads." |
| 2:00 | `qnx_diagnostics`: `counter` in RECEIVE state | "pidin shows it blocked in MsgReceive, waiting for clients." |
| 2:15 | Agent stops it; `/dev/counter` is gone | "Cleaned up." |
| 2:25 | Repo page / codelab | "Open source, MIT, with a codelab for setting this up on Windows." |

Tips: keep Windows awake while recording; start with the VM already booted; do one rehearsal first;
if the agent takes long, speed up the waiting parts in the edit but do not fake output.
