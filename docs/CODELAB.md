# Codelab: from zero to an AI agent building and running code on QNX 8.0 (Windows host)

**You will:** install QNX SDP 8.0 for free, boot a QNX 8.0 virtual machine, cross-compile a C program
with `qcc` on Windows, run it on the VM, and then let an AI agent do the same loop through the
`qnx-mcp` server.

**Time:** about 2 hours, most of it downloads. **Needs:** Windows 10/11 x64, WSL2 with Ubuntu,
Python 3.10+, ~25 GB free disk, a free myQNX account.

Everything below was done on Windows 11 + WSL2 (Ubuntu 22.04) + QNX SDP 8.0 + the QNX 8.0
Quick Start Target Image for QEMU. Where a step is a workaround for an error we hit, it says so.

## 1. License and QNX Software Center (QSC)

1. Create a myQNX account, then open https://www.qnx.com/getqnx while logged in and accept the
   non-commercial license.
2. Download **QNX Software Center, Windows hosts** from the QNX download page, install it, log in,
   and activate the license on its License page.

> **Gotcha: "Workspace cannot be used ... a space or '%'".** If your Windows user name contains
> spaces, QSC refuses to start because its default workspace is under your profile. Start it with a
> workspace path that has no spaces:
> `"<QSC folder>\qnxsoftwarecenter.exe" -data C:\qnx\qscdata`

## 2. Install SDP 8.0 and the QEMU image

In QSC choose **Add Installation**.

> **Gotcha: "Installation folder is not empty".** Pick a **new** folder with no spaces, e.g.
> `C:\qnx800`. Do not reuse a folder that already holds QSC files.

Untick architectures you don't need (x86_64 is enough for QEMU), finish the wizard, then in
**Available** search for `quick start` and install **QNX SDP 8.0 Quick Start Target Image for QEMU**.
The image parts appear in `C:\qnx800\images\qemu`.

## 3. Check the toolchain

Create a file `hello.c`, then:
```
C:\qnx800\host\win64\x86_64\usr\bin\qcc.exe -Vgcc_ntox86_64 -o hello hello.c
```
(`qnx-mcp-cli build` below does this for you and finds `qcc` automatically.)

## 4. Boot the QNX VM (in WSL2 Ubuntu)

The Quick Start image's documented steps use Linux tools, so run it from WSL2:
```
sudo apt install -y qemu-system-x86 qemu-utils bridge-utils libvirt-daemon-system \
     libvirt-clients libguestfs-tools net-tools
mkdir -p ~/qnxvm && cd ~/qnxvm
cat /mnt/c/qnx800/images/qemu/qnx_sdp8.0_qemu_quickstart_*.tar.gz.* | tar -xzf -
source /mnt/c/qnx800/qnxsdp-env.sh
cd ~/qnxvm/qemu
mkqnximage --run
```
The first boot takes several minutes ("Running triggers for ..."). Leave the QEMU window open.
In a second WSL terminal, `mkqnximage --getip` prints the VM's IP.

> **Gotcha: `Cannot find arp command`.** `mkqnximage --getip` needs `net-tools` (included above).
> **Gotcha: SSH "Connection refused".** The VM is still finishing first boot. Wait until the QEMU
> window shows the QNX welcome screen.

## 5. Get SSH access

The terminal that started QEMU is the VM's serial console. Log in there as `root`, then set a
password for `qnxuser`:
```
passwd qnxuser
```
In the second WSL terminal:
```
ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519
ssh-copy-id qnxuser@<vm-ip>
ssh qnxuser@<vm-ip> uname -a      # prints "QNX qnxqemu 8.0.0 ... x86_64" with no password prompt
```
The VM's network is only reachable from WSL, so `qnx-mcp` runs `ssh`/`scp` through `wsl.exe`
(`QNX_SSH_VIA_WSL=1`) while `qcc` runs natively on Windows.

## 6. Build, deploy, run

```
git clone https://github.com/ShreyaNarasimhaKamath/qnx-mcp.git && cd qnx-mcp
pip install -e . "mcp<2"
set QNX_SDP_ROOT=C:/qnx800
set QNX_MCP_WORKSPACE=%CD%\workspace
set QNX_TARGET_HOST=<vm-ip>
set QNX_TARGET_USER=qnxuser
set QNX_SSH_VIA_WSL=1
copy examples\hello\hello.c workspace\hello.c
qnx-mcp-cli check
qnx-mcp-cli build hello.c
qnx-mcp-cli deploy bin/hello-x86_64
qnx-mcp-cli run /tmp/hello-x86_64
```
Expected output: `Hello from QNX 8.0.0 (x86pc)`.

## 7. Let an AI agent do it

> **Gotcha: server crashes at startup with the `mcp` 2.x SDK.** `qnx-mcp` targets `mcp>=1.2,<2`.
> Install with `pip install "mcp<2"`.

Open the project in Claude Code (the repo ships `.mcp.json` and `CLAUDE.md`), approve the `qnx`
server, and ask:

> Write a QNX 8.0 server and client that exchange a message with MsgSend/MsgReply using
> name_attach, then build, deploy and run them on the target.

The agent writes the code with `qnx_write_file`, compiles with `qnx_build`, copies with `qnx_deploy`,
runs with `qnx_run`, and inspects the target with `qnx_diagnostics` / `qnx_logs`.

## Troubleshooting summary

| Symptom | Cause | Fix |
|---|---|---|
| QSC: "Workspace cannot be used" | space in Windows user name | start QSC with `-data C:\qnx\qscdata` |
| "Installation folder is not empty" | reused a non-empty folder | choose a new folder, e.g. `C:\qnx800` |
| `qcc` not found by tools on Windows | picked the `linux` host dir | use `host\win64\x86_64` (fixed in this repo) |
| `Cannot find arp command` | `net-tools` missing in WSL | `sudo apt install net-tools` |
| SSH "Connection refused" | VM still in first boot | wait for the QNX welcome screen |
| SSH "Permission denied" | default password rejected | log in on the serial console, run `passwd qnxuser` |
| `/tmp` shows only a symlink | `/tmp` -> `/data/var/tmp` on the image | `ls -l /tmp/` (trailing slash) |
| MCP server fails to start | `mcp` 2.x renamed `FastMCP` | `pip install "mcp<2"` |
