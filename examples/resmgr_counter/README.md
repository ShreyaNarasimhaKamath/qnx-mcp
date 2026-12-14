# resmgr_counter

A QNX 8.0 resource manager that exposes `/dev/counter`. Each `cat /dev/counter` prints the next
number (1, 2, 3, ...). It was written, built, deployed and tested on a QNX 8.0 x86_64 VM by an AI
agent using the `qnx-mcp` tools.

Registering a path under `/dev` needs privilege on the Quick Start image, so run it with sudo:

```
qnx-mcp-cli build counter/counter.c -o bin/counter     # path relative to the workspace
qnx-mcp-cli deploy bin/counter
qnx-mcp-cli run --sudo "/tmp/counter > /tmp/counter.log 2>&1 < /dev/null &"
qnx-mcp-cli run "cat /dev/counter"     # 1
qnx-mcp-cli run "cat /dev/counter"     # 2
qnx-mcp-cli run --sudo "slay counter"
```
