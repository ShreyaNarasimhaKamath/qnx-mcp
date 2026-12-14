# Working on QNX 8.0 with the `qnx` MCP tools

You can build, deploy and run programs on a QNX 8.0 target using the `qnx_*` tools.

Workflow:
1. Call `qnx_env_check` first. It must show `qcc` found and `target_reachable: true`.
2. Write sources with `qnx_write_file` (paths are relative to the sandboxed workspace).
3. Build with `qnx_build` (default arch `x86_64` for the QEMU target). If it fails, read the
   compiler output, fix the source, and build again.
4. Deploy with `qnx_deploy`, then run with `qnx_run` (e.g. `/tmp/<binary>`).
5. For servers, start them in the background:
   `<path> > /tmp/<name>.log 2>&1 < /dev/null &`, then check `qnx_diagnostics` and `qnx_logs`.
6. If something misbehaves on the target, inspect with `qnx_diagnostics` / `qnx_logs`, fix, and retry.

Rules:
- Target is QNX 8.0; use QNX APIs (e.g. `MsgSend`/`MsgReceive`/`MsgReply`, `name_attach`, resource managers).
- Stop long-running programs you start (`slay <name>` via `qnx_run`) when you are done.
- Never run destructive commands on the target outside `/tmp`.
